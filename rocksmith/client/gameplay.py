"""Completion policy, durable AP check ledger and integrated read-only telemetry consumer."""

import asyncio
import json
import logging
import math
from pathlib import Path
import sqlite3

from NetUtils import ClientStatus
from websockets.exceptions import ConnectionClosed
from ..items import ITEM_NAME_TO_ID
from ..accuracy import final_accuracy, star_checks, percent_text
from ..progression import goal_checks
from .assignments import storage_key
from .catalog import normalize_id
from .telemetry import ATTEMPT_STATUS_CAPABILITY, PROTOCOL, EventStore, run as receive_telemetry
from .catalog_storage import default_gameplay_path

logger = logging.getLogger("Client")
DEATHLINK_ACCURACY_FAILURE = 'Accuracy below DeathLink minimum'

HUD_INACTIVE_REASONS = {"unassigned", "no_objectives"}
HUD_CLAIM_REASONS = {
    "Arrangement changed during attempt": "arrangement_changed",
    "AP room changed": "room_changed",
    "Assigned song was re-rolled": "rerolled",
    "Native result journal gap": "journal_gap",
    "DeathLink received": "deathlink",
}
HUD_NATIVE_REASONS = {
    "riff_repeater_opened": "riff_repeater",
    "unobserved_start": "unobserved_start",
    "sampling_gap": "sampling_gap",
}


def positive(value, zero=False):
    return type(value) is int and (0 if zero else 1) <= value <= 2**63 - 1


def _completion_decision(claim, data):
    """Return (reason, location) without changing receipts, claims or AP progress."""
    if not claim:
        return "Attempt was not observed while assigned and unlocked", None
    if claim["invalid"]:
        return claim["invalid"], None
    if data.get("completion_candidate") is not True or data.get("invalid_reason") != "none":
        return "Native attempt was not eligible (RR, abandonment, or telemetry fault)", None
    if (not positive(data.get("active_ms")) or not positive(data.get("captured_elapsed_ms"), True)
            or data["captured_elapsed_ms"] < claim["started_ms"]):
        return "Invalid completion timing", None
    if (not claim["arrangement"]
            or normalize_id(data.get("arrangement_id_candidate")) != claim["arrangement"]):
        return "Completion arrangement did not match observed gameplay", None

    row = next(row for row in json.loads(claim["allowed"])
               if row["persistent_id"] == claim["arrangement"])
    duration = row.get("song_length_s")
    # Native active_ms excludes pauses, stopped chart clocks and rewinds.
    # Review arrival alone can also occur after broken/empty playback.
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        return "Valid catalog duration was not recorded at attempt start; reload catalog and restart", None
    if data["active_ms"] <= duration * 500:
        return (f"Insufficient active playback: {data['active_ms'] / 1000:.3f}s; "
                f"must exceed half of {duration:.3f}s"), None
    return "accepted", row["location_id"]


class GameplayStore(EventStore):
    """Accepted checks stay in a room/mapping-scoped ledger, even after server confirmation."""

    def __init__(self, path):
        super().__init__(path)
        version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, 1, 2, 3):
            self.close()
            raise ValueError("Unsupported gameplay ledger schema; use a compatible client/store.")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS attempt_claims (
                session TEXT NOT NULL, attempt INTEGER NOT NULL, room TEXT NOT NULL, mapping TEXT NOT NULL,
                allowed TEXT NOT NULL, started_ms INTEGER NOT NULL, arrangement TEXT, invalid TEXT,
                PRIMARY KEY(session, attempt));
            CREATE TABLE IF NOT EXISTS completion_decisions (
                session TEXT NOT NULL, event INTEGER NOT NULL, reason TEXT NOT NULL,
                room TEXT, mapping TEXT, location INTEGER, PRIMARY KEY(session, event));
            CREATE TABLE IF NOT EXISTS accepted_checks (
                room TEXT NOT NULL, mapping TEXT NOT NULL, location INTEGER NOT NULL,
                session TEXT NOT NULL, event INTEGER NOT NULL, PRIMARY KEY(room, mapping, location));
            CREATE TABLE IF NOT EXISTS accuracy_decisions (
                session TEXT NOT NULL, event INTEGER NOT NULL, reason TEXT NOT NULL,
                hits INTEGER, total INTEGER, PRIMARY KEY(session, event));
            CREATE TABLE IF NOT EXISTS native_goal_checks (
                room TEXT NOT NULL, mapping TEXT NOT NULL, location INTEGER NOT NULL,
                session TEXT NOT NULL, event INTEGER NOT NULL, PRIMARY KEY(room, mapping, location));
        """)
        if version < 3:
            with self.connection:
                self.connection.execute('INSERT OR IGNORE INTO native_goal_checks SELECT * FROM accepted_checks')
                self.connection.execute('INSERT OR IGNORE INTO native_goal_checks '
                                        'SELECT room,mapping,location,session,event FROM completion_decisions '
                                        "WHERE reason='accepted' AND location IS NOT NULL")
                self.connection.execute('PRAGMA user_version=3')

    def claim(self, session, attempt):
        row = self.connection.execute(
            "SELECT room,mapping,allowed,started_ms,arrangement,invalid FROM attempt_claims WHERE session=? AND attempt=?",
            (session, attempt)).fetchone()
        if row is None:
            return None
        return dict(zip(("room", "mapping", "allowed", "started_ms", "arrangement", "invalid"), row))

    def begin(self, session, attempt, scope, allowed, elapsed):
        with self.connection:
            self.connection.execute("INSERT OR IGNORE INTO attempt_claims VALUES (?,?,?,?,?,?,NULL,NULL)",
                                    (session, attempt, *scope, json.dumps(allowed, sort_keys=True), elapsed))

    def invalidate(self, session, attempt, reason):
        with self.connection:
            self.connection.execute("UPDATE attempt_claims SET invalid=COALESCE(invalid,?) WHERE session=? AND attempt=?",
                                    (reason, session, attempt))

    def invalidate_session(self, session, reason):
        with self.connection:
            self.connection.execute("UPDATE attempt_claims SET invalid=COALESCE(invalid,?) WHERE session=?", (reason, session))

    def change_room(self, room):
        with self.connection:
            self.connection.execute("UPDATE attempt_claims SET invalid=COALESCE(invalid,'AP room changed') WHERE room!=?",
                                    (room,))

    def invalidate_scope(self, scope, reason):
        with self.connection:
            self.connection.execute("UPDATE attempt_claims SET invalid=COALESCE(invalid,?) WHERE room=? AND mapping=?",
                                    (reason, *scope))

    def invalidate_song(self, scope, location, revision):
        """Withdraw the replaced song without discarding other songs' claims or receipts."""
        with self.connection:
            claims = self.connection.execute(
                'SELECT session,attempt,allowed,arrangement FROM attempt_claims '
                'WHERE room=? AND mapping=? AND invalid IS NULL', scope).fetchall()
            for session, attempt, encoded, arrangement in claims:
                rows = json.loads(encoded)
                removed = {row['persistent_id'] for row in rows if row['location_id'] == location
                           and row.get('reroll_revision', 0) < revision}
                if arrangement in removed:
                    self.connection.execute('UPDATE attempt_claims SET invalid=? WHERE session=? AND attempt=?',
                                            ('Assigned song was re-rolled', session, attempt))
                elif removed:
                    allowed = [row for row in rows if row['persistent_id'] not in removed]
                    self.connection.execute('UPDATE attempt_claims SET allowed=? WHERE session=? AND attempt=?',
                                            (json.dumps(allowed, sort_keys=True), session, attempt))

    def bind(self, session, attempt, arrangement):
        claim = self.claim(session, attempt)
        if claim is None or claim["invalid"]:
            return
        allowed = json.loads(claim["allowed"])
        if arrangement not in {row["persistent_id"] for row in allowed}:
            self.invalidate(session, attempt, "Arrangement was not assigned and unlocked at attempt start")
        elif claim["arrangement"] and claim["arrangement"] != arrangement:
            self.invalidate(session, attempt, "Arrangement changed during attempt")
        elif claim["arrangement"] is None:
            with self.connection:
                self.connection.execute("UPDATE attempt_claims SET arrangement=? WHERE session=? AND attempt=?",
                                        (arrangement, session, attempt))

    def decide(self, message):
        session, event, data = message["session_id"], message["event_id"], message["data"]
        existing = self.connection.execute("SELECT reason,location FROM completion_decisions WHERE session=? AND event=?",
                                           (session, event)).fetchone()
        if existing:
            return existing[0], existing[1], False
        claim = self.claim(session, data.get("attempt_id")) if positive(data.get("attempt_id")) else None
        reason, location = _completion_decision(claim, data)
        awards = set()
        proof = set()
        accuracy = None
        if location is not None:
            row = next(row for row in json.loads(claim['allowed']) if row['persistent_id'] == claim['arrangement'])
            minimum = row.get('death_link_minimum_bps')
            if minimum is not None:
                accuracy = final_accuracy(data)
                _, hits, total = accuracy
                if hits is None:
                    reason, location = 'DeathLink minimum accuracy could not be verified', None
                elif hits * 10000 < total * minimum:
                    reason, location = DEATHLINK_ACCURACY_FAILURE, None
        if location is not None:
            proof.add(location)
            if row.get('completion_pending', True):
                awards.add(location)
            stars = row.get('accuracy_stars', [])
            goal_stars = row.get('goal_accuracy_stars', [])
            if stars or goal_stars:
                accuracy = final_accuracy(data)
                _, hits, total = accuracy
                if hits is not None:
                    awards.update(star['location_id'] for star in stars
                                  if hits * 10000 >= total * star['threshold_bps'])
                    proof.update(star['location_id'] for star in [*stars, *goal_stars]
                                 if hits * 10000 >= total * star['threshold_bps'])
        with self.connection:
            if claim and reason in (DEATHLINK_ACCURACY_FAILURE, 'DeathLink minimum accuracy could not be verified'):
                self.connection.execute('UPDATE attempt_claims SET invalid=COALESCE(invalid,?) '
                                        'WHERE session=? AND attempt=?', (reason, session, data['attempt_id']))
            self.connection.execute("INSERT INTO completion_decisions VALUES (?,?,?,?,?,?)",
                                    (session, event, reason, claim["room"] if claim else None,
                                     claim["mapping"] if claim else None, location))
            if accuracy is not None:
                self.connection.execute('INSERT INTO accuracy_decisions VALUES (?,?,?,?,?)',
                                        (session, event, *accuracy))
            for award in sorted(awards):
                self.connection.execute("INSERT OR IGNORE INTO accepted_checks VALUES (?,?,?,?,?)",
                                        (claim["room"], claim["mapping"], award, session, event))
            for earned in sorted(proof):
                self.connection.execute('INSERT OR IGNORE INTO native_goal_checks VALUES (?,?,?,?,?)',
                                        (claim['room'], claim['mapping'], earned, session, event))
        return reason, location, True

    def result_checks(self, session, event):
        return {row[0] for row in self.connection.execute(
            'SELECT location FROM accepted_checks WHERE session=? AND event=?', (session, event))}

    def accuracy_decision(self, session, event):
        return self.connection.execute('SELECT reason,hits,total FROM accuracy_decisions WHERE session=? AND event=?',
                                       (session, event)).fetchone()

    def checks(self, scope):
        return {row[0] for row in self.connection.execute(
            "SELECT location FROM accepted_checks WHERE room=? AND mapping=?", scope)}

    def goal_checks(self, scope):
        return {row[0] for row in self.connection.execute(
            'SELECT location FROM native_goal_checks WHERE room=? AND mapping=?', scope)}


class AttemptGate:
    """Never arm the first active snapshot on attach; only a new observed attempt ID.

    Eligibility must exist at both surrounding snapshots. Unknown start ordering is
    deliberately conservative: wait for readiness and then launch/restart the song.
    """

    def __init__(self, store, authorization, hud_access=None):
        self.store, self.authorization = store, authorization
        self.hud_access = hud_access
        self.reset()

    def reset(self):
        self.previous_id = None
        self.previous_scope = None
        self.previous_allowed = []
        self.hud_enabled = False
        self.previous_access = None
        self.start_reasons = {}
        self.hud_start_sampled = False
        self.hud_arrangement = None
        self.journal_gap_attempt = None
        self.active_attempt = None
        self.settled_attempt = 0

    def clear_authorization(self):
        self.previous_scope, self.previous_allowed = None, []
        self.previous_access = None

    def observe(self, message):
        kind, session = message["type"], message["session_id"]
        if kind == "hello":
            self.reset()
            capabilities = message.get("capabilities")
            self.hud_enabled = (self.hud_access is not None and isinstance(capabilities, list)
                                and ATTEMPT_STATUS_CAPABILITY in capabilities)
            return None
        if kind == "gap":
            self.active_attempt = None
            self.store.invalidate_session(session, "Native result journal gap")
            self.journal_gap_attempt = self.previous_id
            self.previous_id = None
            self.previous_allowed = []
            self.previous_access = None
            self.start_reasons = {}
            self.hud_start_sampled = False
            self.hud_arrangement = None
            return None
        if kind == "result":
            attempt_id = message['data'].get('attempt_id')
            if positive(attempt_id):
                self.settled_attempt = max(self.settled_attempt, attempt_id)
                if self.active_attempt == (session, attempt_id):
                    self.active_attempt = None
            return self.store.decide(message)
        if kind != "snapshot":
            return None
        data = message["data"]
        attempt = data.get("attempt", {})
        attempt_id, elapsed = attempt.get("id"), data.get("elapsed_ms")
        self.active_attempt = None
        if data.get("status") != "observing" or not positive(attempt_id, True) or not positive(elapsed, True):
            self.previous_id = None
            self.clear_authorization()
            self.start_reasons = {}
            self.hud_start_sampled = False
            self.hud_arrangement = None
            return None
        if (positive(attempt_id) and attempt_id > self.settled_attempt and attempt.get('open') is True
                and data.get('menu') in {'LearnASong_Game', 'LearnASong_Pause'}):
            self.active_attempt = (session, attempt_id)
        scope, allowed = self.authorization()
        new_attempt = self.previous_id is not None and attempt_id > self.previous_id
        if self.hud_enabled:
            access = self.hud_access(allowed) if scope else None
            if attempt_id != self.previous_id or attempt.get("open") is not True:
                self.start_reasons = {}
                self.hud_start_sampled = False
                self.hud_arrangement = None
                if new_attempt and scope and scope == self.previous_scope and self.previous_access is not None:
                    self.start_reasons = {
                        chart: access[chart] if access.get(chart) == self.previous_access.get(chart)
                        else "unobserved_start"
                        for chart in access.keys() | self.previous_access.keys()
                    }
                    self.hud_start_sampled = True
            self.previous_access = access
        if new_attempt and attempt.get("open") is True and attempt.get("eligible") is True and scope == self.previous_scope:
            before = {(row["location_id"], row['persistent_id']) for row in self.previous_allowed}
            eligible = [row for row in allowed if (row["location_id"], row['persistent_id']) in before]
            if scope and eligible:
                self.store.begin(session, attempt_id, scope, eligible, elapsed)
        if attempt.get("open") is True:
            if attempt.get("eligible") is not True or attempt.get("invalid_reason") != "none":
                self.store.invalidate(session, attempt_id, "Native attempt became ineligible")
            # RR presentation may linger just after Restart. Bind only in full-song gameplay;
            # native eligibility remains the authority for RR invalidation/restart recovery.
            chart = data.get("timer", {}).get("chart_s")
            hooks = data.get("hooks", {})
            if (data.get("menu") in {"LearnASong_Game", "LearnASong_Pause"} and data.get("rr_active") is False
                    and all(hooks.get(name) is True for name in ("resume", "restart", "rr"))
                    and type(chart) in (int, float) and math.isfinite(chart) and chart >= 0):
                arrangement = normalize_id(data.get("identity", {}).get("arrangement_id"))
                if arrangement:
                    if self.hud_enabled and self.hud_arrangement is None:
                        self.hud_arrangement = arrangement
                    self.store.bind(session, attempt_id, arrangement)
        self.previous_id, self.previous_scope, self.previous_allowed = attempt_id, scope, allowed
        return None


class GameplayRuntime:
    def __init__(self, ctx, path=None, port=53513):
        self.ctx, self.port = ctx, port
        self.store = GameplayStore(Path(path) if path is not None else default_gameplay_path())
        self.gate = AttemptGate(self.store, self.authorization, self.hud_access)
        self.last_confirmed_scope = None
        self.wakeup = asyncio.Event()
        self.status = f"Waiting for Rocksmith on 127.0.0.1:{port}"
        self.last_decision = ""
        self.tasks = []
        self.deathlink_tasks = set()

    async def _send_accuracy_death(self, scope, minimum):
        # DeathLink is transient and has no delivery ACK. Do not replay an old death
        # after reconnect or a room change; the persisted result remains failed.
        ctx = self.ctx
        if (not ctx.slot_data or not ctx.slot_data.get('death_link') or not ctx.server
                or not ctx.server.socket.open
                or scope != (ctx.mapping_key, ctx.gameplay_mapping_hash or ctx.mapping_hash)):
            return
        try:
            await ctx.send_death(f'{ctx.player_names[ctx.slot]} finished below {percent_text(minimum)} accuracy')
        except ConnectionClosed:
            logger.warning('DeathLink notification was interrupted; the failed result remains recorded')

    def receive_deathlink(self):
        """Persist the current claim's invalidation before returning to network dispatch.

        Results already decided are immutable; a death is never queued for a future
        attempt. The first committed reason wins, as with other invalidations.
        """
        key = self.gate.active_attempt
        if key is None:
            return False
        claim = self.store.claim(*key)
        scope = (self.ctx.mapping_key, self.ctx.gameplay_mapping_hash or self.ctx.mapping_hash)
        if (not claim or claim['invalid'] or (claim['room'], claim['mapping']) != scope):
            return False
        self.store.invalidate(*key, 'DeathLink received')
        self.status = 'DeathLink received; start a fresh attempt to earn checks'
        self.last_decision = self.status
        return True

    def authorization(self):
        ctx = self.ctx
        if not ctx.assignment_ready or not ctx.server or not ctx.server.socket.open:
            return None, []
        scope = (ctx.mapping_key, getattr(ctx, 'gameplay_mapping_hash', None) or ctx.mapping_hash)
        # Freeze local duration with the authorization claim for offline/replayed results.
        # Do not change the room's persisted arrangement mapping or its fingerprint.
        allowed = []
        unlocked = ctx.unlocked_song_locations
        thresholds = ctx.slot_data.get('accuracy_thresholds_bps', [])
        death_minimum = thresholds[0] if ctx.slot_data.get('death_link') and thresholds else None
        for index, row in enumerate(ctx.mapping['assignments'], 1):
            stars = [star for star in star_checks(ctx.slot_data, index) if star['location_id'] not in ctx.checked_locations]
            completion_pending = row['location_id'] not in ctx.checked_locations
            required = goal_checks(ctx.slot_data, row['location_id'])
            evidence = ctx.goals.checks if hasattr(ctx, 'goals') else set()
            goal_pending = required - evidence
            goal_stars = [star for star in star_checks(ctx.slot_data, index) if star['location_id'] in goal_pending]
            if (completion_pending or stars or goal_pending) and row['location_id'] in unlocked:
                if 'charts' in row:
                    from .path_assignments import available_charts
                    charts = [chart for chart in available_charts(row, ctx.catalog)
                              if chart['route'].lower() in ctx.song_paths(index)]
                else:
                    charts = [row]
                for chart in charts:
                    resolution = ctx.catalog.resolve(chart['persistent_id'])
                    duration = resolution.matches[0].song_length_s if resolution.status == 'resolved' else None
                    allowed.append({**chart, 'song_length_s': duration, 'completion_pending': completion_pending,
                                    'death_link_minimum_bps': death_minimum,
                                    'accuracy_stars': stars, 'goal_accuracy_stars': goal_stars,
                                    'reroll_revision': (ctx.rerolls.song_revisions.get(row['location_id'], 0)
                                                        if hasattr(ctx, 'rerolls') else 0)})
        return scope, allowed

    def hud_access(self, allowed):
        """Describe excluded charts at a ready sample using the same mapping as authorization."""
        from .path_assignments import available_charts

        ctx = self.ctx
        authorized = {row["persistent_id"] for row in allowed}
        unlocked = ctx.unlocked_song_locations
        reasons = {}
        for index, row in enumerate(ctx.mapping["assignments"], 1):
            song_open = row["location_id"] in unlocked
            paths = ctx.song_paths(index) if "charts" in row else None
            available = ({chart["persistent_id"] for chart in available_charts(row, ctx.catalog)}
                         if paths is not None and song_open else set())
            for chart in row.get("charts", (row,)):
                pid = chart["persistent_id"]
                if pid in authorized:
                    reasons[pid] = "none"
                elif not song_open:
                    reasons[pid] = "song_locked"
                elif paths is not None and pid not in available:
                    reasons[pid] = "catalog_unavailable"
                elif paths is not None and chart["route"].lower() not in paths:
                    reasons[pid] = "path_locked"
                else:
                    reasons[pid] = "no_objectives"
        return reasons

    def _hud_decision(self, message):
        data = message["data"]
        attempt = data["attempt"]
        if attempt.get("eligible") is not True or attempt.get("invalid_reason") != "none":
            return "invalid", HUD_NATIVE_REASONS.get(str(attempt.get("invalid_reason")), "telemetry_fault")
        session, attempt_id = message["session_id"], attempt["id"]
        claim = self.store.claim(session, attempt_id)
        if claim and claim["invalid"] and claim["invalid"] != "Arrangement was not assigned and unlocked at attempt start":
            return "invalid", HUD_CLAIM_REASONS.get(claim["invalid"], "unobserved_start")
        if attempt_id == self.gate.journal_gap_attempt:
            return "invalid", "journal_gap"
        if claim and not claim["invalid"] and claim["arrangement"]:
            # The gate samples authorization before each HUD reply. An open socket
            # can still be waiting for login, the assignment or the re-roll journal.
            server = self.ctx.server
            if server and server.socket.open and self.gate.previous_scope is None:
                return "pending", "identifying"
            if self.last_confirmed_scope is None:
                return "pending", "identifying"
            room, mapping = self.last_confirmed_scope
            if claim["room"] != room:
                return "invalid", "room_changed"
            if claim["mapping"] != mapping:
                return "invalid", "unobserved_start"
            row = next((row for row in json.loads(claim["allowed"])
                        if row["persistent_id"] == claim["arrangement"]), None)
            duration = row.get("song_length_s") if row else None
            if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
                return "invalid", "catalog_unavailable"
            return "valid", "none"
        if claim and not claim["invalid"]:
            return "pending", "identifying"
        if not self.gate.hud_start_sampled:
            return "invalid", "unobserved_start"
        if not self.gate.hud_arrangement:
            return "pending", "identifying"
        reason = self.gate.start_reasons.get(self.gate.hud_arrangement, "unassigned")
        return ("inactive", reason) if reason in HUD_INACTIVE_REASONS else (
            "invalid", "unobserved_start" if reason == "none" else reason)

    def attempt_status(self, message):
        data = message["data"]
        attempt = data.get("attempt", {})
        if (data.get("status") != "observing" or attempt.get("open") is not True
                or not positive(attempt.get("id"))):
            return None
        state, reason = self._hud_decision(message)
        server = self.ctx.server
        return {
            "type": "attempt_status", "protocol": PROTOCOL, "session_id": message["session_id"],
            "attempt_id": attempt["id"], "snapshot_id": message["snapshot_id"],
            "state": state, "reason": reason,
            "ap_connected": bool(server and server.socket.open and self.ctx.slot is not None),
        }

    def ap_connected(self):
        ctx = self.ctx
        self.gate.clear_authorization()
        self.store.change_room(storage_key((ctx.server_seed_name, ctx.team, ctx.slot)))
        self.wakeup.set()

    def mapping_changed(self, location=None, revision=None):
        if self.ctx.mapping_key and self.ctx.mapping_hash:
            scope = (self.ctx.mapping_key, getattr(self.ctx, 'gameplay_mapping_hash', None) or self.ctx.mapping_hash)
            if location is None:
                self.store.invalidate_scope(scope, 'Server assignment changed')
            else:
                self.store.invalidate_song(scope, location, revision)
        self.gate.clear_authorization()

    def transport_status(self, status):
        self.gate.reset()
        if self.status != status:
            logger.info("Telemetry: %s", status)
        self.status = status

    def observe(self, message):
        if message["type"] == "hello":
            self.status = "Connected to Rocksmith; launch/restart an available song after client readiness"
            logger.info("Telemetry connected: session %s", message["session_id"])
        decision = self.gate.observe(message)
        if decision:
            reason, location, new = decision
            if new:
                self.last_decision = (f"Completion stored for AP check {location}" if location is not None
                                      else f"Completion ignored: {reason}")
                if location is not None and not self.store.result_checks(message['session_id'], message['event_id']):
                    self.last_decision = 'Eligible gameplay completion recorded; no new AP checks'
                accuracy = self.store.accuracy_decision(message['session_id'], message['event_id'])
                if location is not None and accuracy is not None:
                    status, hits, total = accuracy
                    value = f'{100 * hits / total:.2f}% ({hits}/{total} judged notes)' if hits is not None else f'unavailable ({status})'
                    count = len(self.store.result_checks(message['session_id'], message['event_id']))
                    self.last_decision = f'Eligible completion; accuracy {value}; {count} new AP checks stored'
                if reason == DEATHLINK_ACCURACY_FAILURE:
                    claim = self.store.claim(message['session_id'], message['data']['attempt_id'])
                    row = next(row for row in json.loads(claim['allowed']) if row['persistent_id'] == claim['arrangement'])
                    task = asyncio.create_task(self._send_accuracy_death(
                        (claim['room'], claim['mapping']), row['death_link_minimum_bps']))
                    self.deathlink_tasks.add(task)
                    task.add_done_callback(self.deathlink_tasks.discard)
                logger.info(self.last_decision)
            self.wakeup.set()
        elif message["type"] == "gap":
            self.last_decision = "Telemetry journal gap: restart the song for a new eligible attempt"
            logger.warning(self.last_decision)
        elif message["type"] == "snapshot":
            # Keep the last confirmed base mapping across an outage. A later
            # assignment replaces it even if the room key stayed the same.
            if self.gate.previous_scope is not None:
                self.last_confirmed_scope = self.gate.previous_scope
            attempt = message["data"].get("attempt", {})
            if attempt.get("open") is True and positive(attempt.get("id")):
                state, reason = self._hud_decision(message)
                if state == "valid":
                    self.status = f"Tracking eligible attempt {attempt['id']}"
                elif state == "pending":
                    self.status = "Checking current attempt eligibility"
                elif reason == 'deathlink':
                    self.status = 'DeathLink received; start a fresh attempt to earn checks'
                else:
                    self.status = "Current attempt is not armed; launch/restart after the client is ready"
            else:
                self.status = "Connected to Rocksmith; waiting for a new available song attempt"

    def pending_checks(self):
        if self.ctx.mapping_key and self.ctx.mapping_hash:
            return self.store.checks((self.ctx.mapping_key, getattr(self.ctx, 'gameplay_mapping_hash', None)
                                      or self.ctx.mapping_hash)) - self.ctx.checked_locations
        return set()

    async def flush(self):
        ctx = self.ctx
        if not ctx.assignment_ready:
            return
        if hasattr(ctx, 'rerolls'):
            from .assignments import AssignmentError
            try:
                await ctx.rerolls.sync_earnings()
                await ctx.goals.sync()
            except (AssignmentError, TimeoutError) as error:
                ctx.rerolls.block(error)
                return
        pending = self.pending_checks()
        allowed = ctx.unlocked_check_locations
        sent = await ctx.check_locations(pending & allowed)
        if sent:
            logger.info("Sent AP location checks: %s", sorted(sent))
        goal = ctx.slot_data["goal_location_id"]
        required = goal_checks(ctx.slot_data)
        played = ctx.goals.checks if hasattr(ctx, 'goals') else set()
        eligible = required <= ctx.checked_locations and (ctx.slot_data['schema_version'] < 4 or required <= played)
        if ctx.slot_data['schema_version'] >= 4 and eligible and goal not in ctx.checked_locations:
            await ctx.check_locations({goal})
        if (goal in ctx.checked_locations and any(item.item == ITEM_NAME_TO_ID["Encore Clear"] for item in ctx.items_received)
                and eligible
                and not ctx.finished_game):
            await ctx.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])
            ctx.finished_game = True
            logger.info("Rocksmith goal reported to Archipelago.")

    async def reporting_loop(self):
        while True:
            self.wakeup.clear()
            try:
                await self.flush()
            except asyncio.CancelledError:
                if asyncio.current_task().cancelling():
                    raise
                # Reconnect cancels outstanding storage replies, not this reporting task.
            except (OSError, sqlite3.Error, ConnectionClosed) as error:
                logger.error("Gameplay reporting will retry: %s", error)
            try:
                await asyncio.wait_for(self.wakeup.wait(), 1)
            except TimeoutError:
                pass

    def start(self):
        self.tasks = [
            asyncio.create_task(receive_telemetry(
                port=self.port, store=self.store, catalog=None, verbose=False,
                observer=self.observe, diagnostic=False, status=self.transport_status,
                attempt_status=self.attempt_status),
                name="Rocksmith telemetry receiver"),
            asyncio.create_task(self.reporting_loop(), name="Rocksmith AP check reporting"),
        ]

    async def stop(self):
        tasks = [*self.tasks, *self.deathlink_tasks]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.store.close()
