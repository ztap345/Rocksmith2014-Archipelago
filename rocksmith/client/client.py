"""Rocksmith CommonClient runtime, launched by its APWorld component or dev tools."""

import asyncio
from collections import deque
from copy import deepcopy
import logging
import math
from pathlib import Path
import re
from urllib.parse import urlsplit
import uuid

from CommonClient import ClientCommandProcessor, CommonContext
from Utils import async_start
from MultiServer import mark_raw
from .catalog import Catalog, CatalogError, TUNING_FILTERS
from .catalog_scan import CatalogScanError, scan_catalog
from .catalog_storage import default_catalog_path, default_gameplay_path, load_install_directory, save_install_directory, startup_catalog_path
from .assignments import AssignmentError, build_mapping, digest, local_issues, storage_key, validate_mapping
from ..items import GAME, ITEM_NAME_TO_ID
from ..locations import LOCATION_NAME_TO_ID, MAX_SONG_CHECKS
from ..policies import arrangement_filters
from ..progression import unlocked_locations, validate_progression, song_unlock_name, goal_checks
from ..accuracy import validate_accuracy, star_checks, unlocked_checks, percent_text
from ..paths import validate_paths, unlocked_paths
from ..rerolls import validate_rerolls
from .rerolls import RerollManager
from .goal_progress import GoalProgress
from ..progressive import access_name
from ..ids import SLOT_DATA_SCHEMA

logger = logging.getLogger("Client")


def validate_slot_data(data: object) -> dict:
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] not in range(1, SLOT_DATA_SCHEMA + 1):
        raise ValueError(f"Unsupported Rocksmith slot-data schema; expected version 1–{SLOT_DATA_SCHEMA}.")
    arrangement_filters(data)
    if ((data['schema_version'] >= 11 and type(data.get('death_link')) is not bool)
            or (data['schema_version'] < 11 and 'death_link' in data)):
        raise ValueError('Invalid DeathLink setting or incompatible slot-data schema.')
    policy = data.get("tuning_filter", "all" if data["schema_version"] == 1 else None)
    if not isinstance(policy, str) or policy not in TUNING_FILTERS:
        raise ValueError("Slot data has an invalid or missing tuning filter.")
    if data["schema_version"] == 1 and policy != "all":
        raise ValueError("Tuning filters require slot-data schema 2.")
    seed = data.get("assignment_seed")
    if not isinstance(seed, str) or not re.fullmatch(r"[0-9a-fA-F]{32}", seed):
        raise ValueError("Slot data is missing a valid assignment seed.")
    checks = data.get("checks")
    if not isinstance(checks, list) or not 1 <= len(checks) <= MAX_SONG_CHECKS:
        raise ValueError(f"Slot data must contain 1–{MAX_SONG_CHECKS} completion checks.")
    for index, check in enumerate(checks, 1):
        name = f"Song Check {index:02d}"
        if (not isinstance(check, dict) or check.get("name") != name
                or type(check.get("location_id")) is not int or check["location_id"] != LOCATION_NAME_TO_ID[name]
                or check.get("type") != "completion"):
            raise ValueError(f"Invalid completion-check definition at position {index}.")
    if (type(data.get("goal_location_id")) is not int
            or data.get("rr_invalidates_attempt") is not True):
        raise ValueError("Slot data has an incompatible goal or Riff Repeater policy.")
    validate_progression(data)
    validate_accuracy(data)
    validate_paths(data)
    validate_rerolls(data)
    for field in ("excluded_song_keys", "excluded_arrangement_ids"):
        values = data.get(field)
        if not isinstance(values, list) or any(not isinstance(value, str) or not value or value.strip() != value
                                              for value in values):
            raise ValueError(f"Invalid {field} in slot data.")
        if field == "excluded_arrangement_ids" and any(not re.fullmatch(r"[0-9a-fA-F]{32}", value) for value in values):
            raise ValueError("Invalid arrangement exclusion ID in slot data.")
    return deepcopy(data)


def validate_address(address: str) -> str:
    address = address.strip()
    parsed = urlsplit(address if "://" in address else "ws://" + address)
    if parsed.scheme not in {"ws", "wss", "archipelago"} or not parsed.hostname or parsed.fragment:
        raise ValueError("Enter a server address such as 127.0.0.1:38281.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Enter only the server address here; use the client prompts for slot name and password.")
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("Server port must be between 1 and 65535.")
    return address


class RocksmithCommandProcessor(ClientCommandProcessor):
    @mark_raw
    def _cmd_reroll(self, arguments: str = '') -> bool:
        """/reroll: points; /reroll N: preview; /reroll N confirm: buy a replacement."""
        async_start(self.ctx.rerolls.command(arguments, self.output))
        return True

    @mark_raw
    def _cmd_catalog(self, path: str = "") -> bool:
        """Load an exported catalog JSON: /catalog C:/path/catalog.json. Does not scan game files."""
        if not path:
            self.output(f"Catalog: {self.ctx.catalog_path or 'not loaded'}")
            return True
        if len(path) >= 2 and path[0] == path[-1] and path[0] in {'"', "'"}:
            path = path[1:-1]
        if not self.ctx.begin_catalog_load(Path(path)):
            self.output("A catalog operation is running. Wait or cancel it in the Catalog tab.")
        return True

    def _cmd_songs(self) -> bool:
        """List the server-confirmed assignment, its fingerprint, and each check's availability."""
        self.output(self.ctx.songs_text())
        return True

    def _cmd_status(self) -> bool:
        """Show connection, slot-data and synchronized item status."""
        self.output(self.ctx.status_text())
        return True


class RocksmithContext(CommonContext):
    game = GAME
    items_handling = 0b111  # local, remote and starting items
    want_slot_data = True
    command_processor = RocksmithCommandProcessor

    def __init__(self, server_address=None, password=None, catalog=None):
        super().__init__(server_address, password)
        self.slot_data: dict | None = None
        self.slot_error: str | None = None
        self.items_synced = False
        self.connection_phase = "Disconnected"
        self.catalog: Catalog | None = catalog
        self.catalog_path: Path | None = None
        self.catalog_cache_path = default_catalog_path()
        self.install_directory = load_install_directory()
        self.catalog_error: str | None = None
        self.catalog_status = (f"{len(catalog.records)} catalog records loaded." if catalog else
                               "Load a catalog JSON or scan your installed songs.")
        self.catalog_task = None
        self._catalog_generation = 0
        self._assignment_generation = 0
        self._assignment_task = None
        self._mapping_reply = None
        self._mapping_reply_kind = None
        self._mapping_reply_token = None
        self.mapping_key = None
        self.mapping = None
        self.mapping_hash = None
        self.mapping_error = None
        self.mapping_confirmed = False
        self.mapping_status = "Not connected"
        self.gameplay = None
        self.rerolls = RerollManager(self)
        self.goals = GoalProgress(self)
        self.gameplay_mapping_hash = None
        self._deathlink_seen = deque(maxlen=256)

    def on_deathlink(self, data):
        """AP Bounce callbacks and telemetry observers share the event loop."""
        if not self.slot_data or self.slot_data.get('death_link') is not True:
            return
        if (not isinstance(data, dict) or type(data.get('time')) not in (int, float)
                or not math.isfinite(data['time']) or data['time'] <= 0
                or not isinstance(data.get('source'), str) or not data['source'].strip()
                or ('cause' in data and not isinstance(data['cause'], str))):
            logger.warning('Ignored malformed DeathLink event')
            return
        key = (data['time'], data['source'])
        if key in self._deathlink_seen:
            return
        self._deathlink_seen.append(key)
        super().on_deathlink(data)
        if self.gameplay and self.gameplay.receive_deathlink():
            logger.warning('DeathLink invalidated the current attempt; start a fresh attempt to earn checks')
        else:
            logger.info('DeathLink received with no active eligible attempt; next attempt is unaffected')

    async def server_auth(self, password_requested=False):
        if password_requested and not self.password:
            self.connection_phase = "Awaiting room password"
            await super().server_auth(password_requested)
            if self.disconnected_intentionally:
                return
        if not self.auth:
            self.connection_phase = "Awaiting slot name"
        await self.get_username()
        if self.disconnected_intentionally:
            return
        self.connection_phase = "Authenticating"
        await self.send_connect()

    def _release_pending_prompts(self):
        while self.input_requests > 0:
            self.input_queue.put_nowait("")
            self.input_requests -= 1

    async def disconnect(self, allow_autoreconnect=False):
        if not allow_autoreconnect:
            self.disconnected_intentionally = True
            self._release_pending_prompts()
        await super().disconnect(allow_autoreconnect)

    async def shutdown(self):
        self.disconnected_intentionally = True
        self._release_pending_prompts()
        if self.catalog_task:
            self.catalog_task.cancel()
            await asyncio.gather(self.catalog_task, return_exceptions=True)
            self.catalog_task = None
        task = self._assignment_task
        self._reset_assignment()
        if task:
            await asyncio.gather(task, return_exceptions=True)
        await super().shutdown()

    async def connect(self, address=None):
        address = validate_address(address or self.server_address or "")
        await super().connect(address)
        self.connection_phase = "Connecting"

    def reset_server_state(self):
        if self.gameplay:
            self.gameplay.gate.clear_authorization()
        # Re-evaluate goal against validated mapping, checked locations and item history after reconnect.
        self.finished_game = False
        self._reset_assignment()
        super().reset_server_state()
        self.slot_data = None
        self.slot_error = None
        self.tags.discard('DeathLink')
        self.items_synced = False
        self.connection_phase = "Disconnected"

    def reset_session_state(self):
        self._reset_assignment()
        super().reset_session_state()
        self.slot_data = None
        self.slot_error = None
        self.tags.discard('DeathLink')
        self.items_synced = False

    def on_package(self, cmd, args):
        self.rerolls.on_package(cmd, args)
        try:
            self.goals.on_package(cmd, args)
        except AssignmentError as error:
            self.mapping_error = str(error)
            logger.error(self.mapping_error)
        # CommonClient processes authentication, indexed item packets and room updates first.
        if cmd == "Connected":
            self.connection_phase = "Connected"
            self.items_synced = False
            try:
                self.slot_data = validate_slot_data(args.get("slot_data"))
                self.slot_error = None
                logger.info("Rocksmith slot data loaded: schema %d, %d completion checks.",
                            self.slot_data['schema_version'], len(self.slot_data["checks"]))
            except ValueError as error:
                self.slot_data = None
                self.slot_error = str(error)
                logger.error("Rocksmith slot data rejected: %s", error)
            async_start(self.update_death_link(bool(self.slot_data and self.slot_data.get('death_link'))))
            self._start_assignment()
            if self.gameplay:
                self.gameplay.ap_connected()
            if self.server:
                # AP omits ReceivedItems for an empty history. This read-only round trip
                # follows the initial history packets, so an empty slot can become ready too.
                async_start(self.send_msgs([{"cmd": "Get", "keys": [f"_read_slot_data_{self.slot}"]}]))
        elif cmd == "ReceivedItems":
            if args["index"] == 0:
                self.items_synced = True
            logger.info("Item history: %d items; Song Unlocks: %d.", len(self.items_received), self.song_unlocks)
        elif cmd == "Retrieved" and self.slot is not None:
            if f"_read_slot_data_{self.slot}" in args.get("keys", {}):
                self.items_synced = True
            if self.mapping_key in args.get("keys", {}) and self._mapping_reply_kind == "Retrieved":
                self._deliver_mapping_reply(args["keys"][self.mapping_key])
        elif cmd == "SetReply" and self.mapping_key and args.get("key") == self.mapping_key:
            if (self._mapping_reply_kind == "SetReply"
                    and args.get("rocksmith_request") == self._mapping_reply_token):
                self._deliver_mapping_reply(args["value"])
            if self.mapping is not None and args["value"] != (self.rerolls.base or self.mapping):
                if self.gameplay:
                    self.gameplay.mapping_changed()
                self.mapping_confirmed = False
                self.mapping_error = "The server assignment changed unexpectedly. Inspect the room save before continuing."
                logger.error(self.mapping_error)
            elif self.mapping is None and self._assignment_task is None and args["value"] is not None:
                self._start_assignment()
        if self.gameplay:
            self.gameplay.wakeup.set()

    def _reset_assignment(self):
        self.goals.reset()
        self.rerolls.reset()
        self.gameplay_mapping_hash = None
        self._assignment_generation += 1
        if self._assignment_task:
            self._assignment_task.cancel()
        self._assignment_task = None
        self._mapping_reply = None
        self._mapping_reply_kind = None
        self._mapping_reply_token = None
        self.mapping_key = None
        self.mapping = None
        self.mapping_hash = None
        self.mapping_error = None
        self.mapping_confirmed = False
        self.mapping_status = "Not connected"

    def _start_assignment(self):
        if not self.server or self.slot_data is None or self.slot is None:
            return
        if self._assignment_task:
            self._assignment_task.cancel()
        self._assignment_generation += 1
        self.mapping_confirmed = False
        self.mapping_error = None
        self.mapping_status = "Reading assignment from server"
        self._assignment_task = asyncio.create_task(self._sync_assignment(self._assignment_generation),
                                                   name="Rocksmith arrangement assignment")

    def _deliver_mapping_reply(self, value):
        if self._mapping_reply is not None and not self._mapping_reply.done():
            self._mapping_reply.set_result(value)

    async def _request_mapping(self, command, kind, token=None):
        future = asyncio.get_running_loop().create_future()
        self._mapping_reply, self._mapping_reply_kind = future, kind
        self._mapping_reply_token = token
        try:
            await self.send_msgs(command)
            return await asyncio.wait_for(future, timeout=10)
        finally:
            if self._mapping_reply is future:
                self._mapping_reply = None
                self._mapping_reply_kind = None
                self._mapping_reply_token = None

    async def _sync_assignment(self, generation):
        try:
            identity = (self.server_seed_name, self.team, self.slot)
            data = self.slot_data
            self.mapping_key = storage_key(identity)
            value = await self._request_mapping([
                {"cmd": "SetNotify", "keys": [self.mapping_key]},
                {"cmd": "Get", "keys": [self.mapping_key]},
            ], "Retrieved")
            restored = value is not None
            if value is None:
                if self.catalog is None:
                    self.mapping_status = "Load a complete catalog with /catalog <path> to assign songs"
                    if self.catalog_error:
                        raise AssignmentError(self.catalog_error)
                    return
                self.mapping_status = "Selecting eligible arrangements"
                proposal = await asyncio.to_thread(build_mapping, self.catalog, data, identity)
                if generation != self._assignment_generation:
                    return
                self.mapping_status = "Waiting for server assignment confirmation"
                token = uuid.uuid4().hex
                # Atomic initialize-if-absent: never replace an existing room mapping.
                # The returned value (possibly another first join's proposal) is authoritative.
                value = await self._request_mapping([{
                    "cmd": "Set", "key": self.mapping_key, "default": proposal,
                    "want_reply": True, "operations": [{"operation": "default", "value": None}],
                    "rocksmith_request": token,
                }], "SetReply", token)
            accepted = validate_mapping(value, data, identity)
            if self.mapping is not None and (self.rerolls.base or self.mapping) != accepted:
                raise AssignmentError("Stored assignment changed; refusing to replace the active mapping.")
            self.mapping = accepted
            self.mapping_hash = digest(accepted)
            self.gameplay_mapping_hash = self.mapping_hash
            await self.rerolls.start(accepted)
            await self.goals.start()
            self.mapping_confirmed = True
            self.mapping_status = "Restored from server" if restored else "Confirmed by server"
            if self.gameplay:
                self.gameplay.wakeup.set()
            logger.info("Arrangement assignment %s: %s (%d checks). Open Songs or use /songs.",
                        self.mapping_status.lower(), self.mapping_hash, len(accepted["assignments"]))
        except (AssignmentError, TimeoutError) as error:
            self.mapping_confirmed = False
            self.mapping_error = str(error) or "The server did not confirm the assignment. Reconnect to retry."
            self.mapping_status = "Assignment blocked"
            logger.error("Assignment blocked: %s", self.mapping_error)
        finally:
            if generation == self._assignment_generation:
                self._assignment_task = None

    @property
    def catalog_busy(self):
        return self.catalog_task is not None and not self.catalog_task.done()

    def _begin_catalog_operation(self, operation, *args):
        if self.catalog_busy:
            return False
        self.catalog_task = asyncio.create_task(self._run_catalog_operation(operation, *args),
                                                name="Rocksmith catalog operation")
        return True

    def begin_catalog_load(self, path):
        return self._begin_catalog_operation(self.load_catalog, path)

    def begin_catalog_scan(self, game_directory):
        return self._begin_catalog_operation(self._scan_and_load_catalog, game_directory)

    def remember_install_directory(self, value):
        if not value.strip():
            return
        try:
            saved = save_install_directory(value.strip())
            if saved is not None:
                self.install_directory = saved
        except (OSError, ValueError) as error:
            logger.warning("Could not save Rocksmith installation folder: %s", error)

    def cancel_catalog_operation(self):
        if self.catalog_busy:
            self.catalog_task.cancel()

    async def _run_catalog_operation(self, operation, *args):
        try:
            return await operation(*args)
        except asyncio.CancelledError:
            self.catalog_status = "Catalog operation cancelled."
            raise
        except (CatalogScanError, OSError) as error:
            self.catalog_status = str(error)
            logger.error("Catalog scan failed: %s", error)
            return False

    def _catalog_scan_progress(self, line):
        self.catalog_status = "Scanning: " + line[:500]
        logger.info("Catalog scan: %s", line)

    async def _scan_and_load_catalog(self, game_directory):
        self.remember_install_directory(game_directory)
        self.catalog_status = "Scanning installed songs…"
        path = await scan_catalog(game_directory, self.catalog_cache_path, progress=self._catalog_scan_progress)
        return await self.load_catalog(path)

    async def load_catalog(self, path):
        self.catalog_status = "Loading catalog…"
        self._catalog_generation += 1
        generation = self._catalog_generation
        if self._assignment_task:
            self._assignment_task.cancel()
            self._assignment_task = None
            self._assignment_generation += 1
        self.catalog = None
        self.catalog_error = None
        self.mapping_confirmed = False
        try:
            loaded = await asyncio.to_thread(Catalog.load, path)
            if not loaded.complete:
                raise CatalogError("The catalog is incomplete; fix its archive scan errors and export again.")
            if generation != self._catalog_generation:
                return False
            self.catalog, self.catalog_path = loaded, Path(path).resolve()
            self.catalog_status = f"Loaded {len(loaded.records)} arrangement records. Existing room assignments are unchanged."
            logger.info("Loaded catalog: %d arrangement records from %s", len(loaded.records), self.catalog_path)
        except (CatalogError, OSError) as error:
            if generation != self._catalog_generation:
                return False
            self.catalog_path = None
            self.catalog_error = str(error)
            self.catalog_status = f"Catalog not loaded: {error}"
            logger.error("Catalog could not be loaded: %s", error)
        self._start_assignment()
        return self.catalog is not None

    @property
    def assignment_ready(self):
        return (self.slot is not None and self.slot_data is not None and self.items_synced
                and self.mapping is not None and self.mapping_confirmed and not self.mapping_error and self.rerolls.ready
                and self.goals.ready and not local_issues(self.mapping, self.catalog))

    def songs_text(self):
        if self.mapping_error:
            return "Assignment blocked: " + self.mapping_error
        if self.mapping is None:
            return self.mapping_status
        issues = local_issues(self.mapping, self.catalog)
        pending = self.gameplay.pending_checks() if self.gameplay else set()
        lines = [f"Assignment: {self.mapping_hash}", self.mapping_status]
        lines.append('Goal requirement: ' + self.goal_requirement_text)
        if not self.catalog:
            lines.append("Load a complete local catalog to verify availability. The stored mapping is unchanged.")
        for check, row in zip(self.slot_data["checks"], self.mapping["assignments"]):
            location = row["location_id"]
            if not self.mapping_confirmed:
                state = "Waiting for server"
            elif not self.items_synced:
                state = "Syncing items"
            elif location not in self.unlocked_song_locations:
                state = "Locked"
            else:
                state = "Unlocked"
            clearance = ("Completed" if location in self.checked_locations else
                         "Pending AP confirmation" if location in pending else "Not completed")
            goal = (" [Goal song]" if location in self.slot_data.get("goal_locations", []) else
                    " [Optional]" if self.slot_data["schema_version"] >= 4 else "")
            lines.append(f"\n{check['name']}{goal} — Access: {state} | Check: {clearance}\n"
                         f"{row['artist']} — {row['title']} | "
                         f"{row['variant']} {row['route']}\n{row['persistent_id']}")
            if location in issues:
                lines.append("Unavailable locally: " + issues[location])
            if 'charts' in row:
                from .path_assignments import path_presentation
                _, details = path_presentation(row, self.slot_data, self.slot_data['checks'].index(check) + 1,
                                               self.song_paths(self.slot_data['checks'].index(check) + 1),
                                               location in self.unlocked_song_locations, self.catalog)
                lines.append(details)
            if self.slot_data["schema_version"] >= 4:
                index = self.slot_data['checks'].index(check) + 1
                lines.append("Access item: " + (access_name(self.slot_data, index) if check['required_item_id'] is not None else "Starting song"))
            for tier, star in enumerate(star_checks(self.slot_data, self.slot_data['checks'].index(check) + 1), 1):
                status = ('Completed' if star['location_id'] in self.checked_locations else
                          'Pending AP confirmation' if star['location_id'] in pending else 'Not completed')
                lines.append(f"Accuracy Star {tier}: {percent_text(star['threshold_bps'])} — {status}")
        return "\n".join(lines)

    @property
    def song_unlocks(self):
        # Derive from CommonClient's authoritative indexed history, never increment per packet.
        if self.slot_data and self.slot_data["schema_version"] >= 4:
            required = {check['required_item_id'] for check in self.slot_data['checks']} - {None}
            return len({item.item for item in self.items_received} & required)
        return sum(item.item == ITEM_NAME_TO_ID["Song Unlock"] for item in self.items_received)

    @property
    def unlocked_song_locations(self):
        if not self.slot_data or not self.items_synced:
            return set()
        return unlocked_locations(self.slot_data, (item.item for item in self.items_received))

    @property
    def available_checks(self):
        if self.slot is None or self.slot_data is None or not self.items_synced:
            return None
        return len(self.unlocked_song_locations)

    @property
    def unlocked_check_locations(self):
        return unlocked_checks(self.slot_data, self.unlocked_song_locations) if self.slot_data else set()

    def song_paths(self, index):
        return unlocked_paths(self.slot_data, index, (item.item for item in self.items_received)) if self.items_synced else set()

    @property
    def goal_requirement_text(self):
        if (self.slot_data and self.slot_data['schema_version'] >= 6
                and self.slot_data['goal_requires_all_accuracy_stars']
                and self.slot_data.get('accuracy_thresholds_bps')):
            return ('Completion + all accuracy stars (highest: '
                    + percent_text(self.slot_data['accuracy_thresholds_bps'][-1]) + ') — gameplay required')
        return ('Completion only — gameplay required'
                if self.slot_data and self.slot_data['schema_version'] >= 4 else 'Completion only')

    @property
    def completed_goal_songs(self):
        if not self.slot_data:
            return set()
        return {location for location in self.slot_data.get('goal_locations', [])
                if goal_checks(self.slot_data, location) <= (self.goals.checks & self.checked_locations)}

    def status_text(self):
        if self.slot is None:
            if self.input_requests:
                return f"{self.connection_phase}. Enter your response at the client prompt."
            return f"{self.connection_phase}. Connect with your Rocksmith player slot."
        if self.slot_error:
            return f"Connected as {self.auth} | Incompatible slot data: {self.slot_error}"
        count = len(self.slot_data["checks"]) if self.slot_data else 0
        items = (f"Song Unlocks: {self.song_unlocks} | Songs unlocked: {self.available_checks}/{count}"
                 if self.items_synced else "Synchronizing received-item history…")
        locations = {check['location_id'] for check in self.slot_data['checks']}
        cleared = len(locations & self.checked_locations)
        stars = {star['location_id'] for index in range(1, count + 1) for star in star_checks(self.slot_data, index)}
        star_text = f'Accuracy stars: {len(stars & self.checked_locations)}/{len(stars)}\n' if stars else ''
        goals = set(self.slot_data.get('goal_locations', []))
        goal_text = (f"Goal songs completed: {len(self.completed_goal_songs)}/{len(goals)}"
                     f" | {self.goal_requirement_text}"
                     if self.slot_data['schema_version'] >= 4 else "")
        assignment = self.mapping_error or self.mapping_status
        if self.mapping is not None and self.mapping_confirmed:
            missing = len(local_issues(self.mapping, self.catalog))
            assignment += f" | {missing} unavailable locally" if missing else " | Catalog verified"
        return (f"Connected as {self.auth} | Seed: {self.server_seed_name}\n"
                f"Slot data: schema {self.slot_data['schema_version']} | {items}\n"
                f"{'Song completion checks' if stars else 'AP checks completed'}: {cleared}/{count}\n"
                + star_text
                + (goal_text + "\n" if goal_text else "")
                + f"Assignment: {assignment}"
                + (f" | {self.mapping_hash[:12]}" if self.mapping_hash else "")
                + f"\nTuning filter: {self.slot_data.get('tuning_filter', 'all').replace('_', ' ')}"
                + (f" | Paths: {', '.join(self.slot_data['allowed_paths'])}"
                   f" | Variants: {', '.join(sorted(arrangement_filters(self.slot_data)[1]))}"
                   if self.slot_data['schema_version'] >= 3 else "")
                + "\n" + (f"Telemetry: {self.gameplay.status}" if self.gameplay else "Telemetry is not started")
                + '\nDeathLink: ' + ('disabled' if not self.slot_data.get('death_link') else
                    ('receive + send below ' + percent_text(self.slot_data['accuracy_thresholds_bps'][0])
                     if self.slot_data.get('accuracy_thresholds_bps') else 'receive only (stars disabled)'))
                + (" | Goal reported" if self.finished_game else ""))

    def make_gui(self):
        from .ui import RocksmithManager
        return RocksmithManager


async def run_client(args):
    ctx = RocksmithContext(password=args.password)
    ctx.username = args.slot
    gameplay = None
    try:
        catalog_path = await asyncio.to_thread(startup_catalog_path, args.catalog, catalog_cache=ctx.catalog_cache_path)
        if catalog_path:
            await ctx.load_catalog(catalog_path)
        if not args.no_telemetry:
            from .gameplay import GameplayRuntime
            gameplay = ctx.gameplay = GameplayRuntime(ctx, args.gameplay_store or default_gameplay_path(), args.telemetry_port)
            gameplay.start()
        # Do not put credentials in the initial address passed to CommonClient.server_loop.
        if args.connect:
            await ctx.connect(args.connect)
        if not args.nogui:
            ctx.run_gui()
            ctx.ui_task.add_done_callback(lambda task: ctx.exit_event.set())
        ctx.run_cli()
        await ctx.exit_event.wait()
    finally:
        try:
            await ctx.shutdown()
        finally:
            if gameplay:
                await gameplay.stop()
                ctx.gameplay = None


def launch(args):
    from Utils import init_logging
    init_logging("RocksmithClient", exception_logger="Client")
    asyncio.run(run_client(args))
