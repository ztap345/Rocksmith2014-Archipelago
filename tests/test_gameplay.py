import asyncio
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from worlds.rocksmith.client.gameplay import AttemptGate, GameplayRuntime, GameplayStore
from worlds.rocksmith.client.telemetry import connection

PID = "1" * 32
OTHER = "2" * 32
SCOPE = ("room-a", "mapping-a")
ROWS = [{"location_id": 101, "persistent_id": PID, "song_key": "Song", "song_length_s": 1.5}]


def frame(kind, **fields):
    return {"type": kind, "protocol": 1, "session_id": "native-a", **fields}


def hello():
    return frame("hello", read_only=True, last_event_id=0, acknowledged_through=0)


def snapshot(attempt=0, elapsed=0, pid=PID, open=False, eligible=True, rr=False, **changes):
    data = {"status": "observing", "elapsed_ms": elapsed, "menu": "LearnASong_Game" if open else "LearnASong_SongOptions",
            "attempt": {"id": attempt, "open": open, "eligible": eligible, "invalid_reason": "none" if eligible else "riff_repeater_opened"},
            "identity": {"arrangement_id": pid}, "timer": {"chart_s": elapsed / 1000}, "rr_active": rr,
            "hooks": {"resume": True, "restart": True, "rr": True}, **changes}
    return frame("snapshot", snapshot_id=elapsed, data=data)


def result(event=1, attempt=1, pid=PID, **changes):
    return frame("result", event_id=event, data={"attempt_id": attempt, "completion_candidate": True,
                 "invalid_reason": "none", "active_ms": 1000, "captured_elapsed_ms": 3000,
                 "arrangement_id_candidate": pid, **changes})


class AttemptPolicyTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "gameplay.sqlite3"
        self.store = GameplayStore(self.path)
        self.addCleanup(lambda: self.store.close())
        self.scope, self.allowed = SCOPE, ROWS
        self.gate = AttemptGate(self.store, lambda: (self.scope, self.allowed))
        self.gate.observe(hello())

    def arm(self):
        self.gate.observe(snapshot())
        self.gate.observe(snapshot(1, 1000, open=True))

    def test_hud_lock_at_start_restart_offline_pause_and_invalidation(self):
        ctx = SimpleNamespace(server=SimpleNamespace(socket=SimpleNamespace(open=True)), slot=1,
                              mapping={"assignments": ROWS}, unlocked_song_locations=set())
        runtime = GameplayRuntime(ctx, self.path.with_name("hud.sqlite3"))
        self.addCleanup(runtime.store.close)
        runtime.gate.authorization = lambda: (
            (SCOPE, ROWS if ctx.unlocked_song_locations else []) if ctx.server.socket.open else (None, []))
        runtime.observe({**hello(), "capabilities": ["attempt_status_v1"]})

        def check(message, state, reason, online=True):
            runtime.observe(message)
            status = runtime.attempt_status(message)
            self.assertEqual((status["state"], status["reason"], status["ap_connected"]),
                             (state, reason, online))

        runtime.observe(snapshot())
        check(snapshot(1, 1000, open=True), "invalid", "song_locked")
        ctx.unlocked_song_locations.add(101)
        check(snapshot(1, 1500, open=True), "invalid", "song_locked")
        check(snapshot(2, 2000, open=True), "valid", "none")
        ctx.server.socket.open = False
        check(snapshot(2, 2500, open=True, menu="LearnASong_Pause"), "valid", "none", False)
        check(snapshot(2, 3000, open=True, eligible=False, rr=True), "invalid", "riff_repeater", False)
        self.assertIsNone(runtime.attempt_status(snapshot(2, 3500)))

    def test_hud_reconnect_waits_for_matching_confirmed_base_mapping(self):
        chart = SimpleNamespace(song_length_s=1.5)
        ctx = SimpleNamespace(server=SimpleNamespace(socket=SimpleNamespace(open=True)), slot=1,
                              assignment_ready=True, mapping_key=SCOPE[0], mapping_hash=SCOPE[1],
                              mapping={"assignments": ROWS}, unlocked_song_locations={101},
                              slot_data={"schema_version": 4}, checked_locations=set(),
                              catalog=SimpleNamespace(resolve=lambda pid: SimpleNamespace(status="resolved", matches=[chart])))
        runtime = GameplayRuntime(ctx, self.path.with_name("reconnect.sqlite3"))
        self.addCleanup(runtime.store.close)
        greeting = {**hello(), "capabilities": ["attempt_status_v1"]}
        runtime.observe(greeting)
        runtime.observe(snapshot())
        current = snapshot(1, 1000, open=True)

        def check(state, reason, connected):
            runtime.observe(current)
            status = runtime.attempt_status(current)
            self.assertEqual((status["state"], status["reason"], status["ap_connected"]),
                             (state, reason, connected))

        check("valid", "none", True)
        ctx.server.socket.open = ctx.assignment_ready = False
        ctx.slot = None
        runtime.gate.clear_authorization()
        check("valid", "none", False)
        runtime.observe(greeting)
        ctx.server.socket.open = True
        check("pending", "identifying", False)
        ctx.slot = 1
        check("pending", "identifying", True)
        ctx.assignment_ready = True
        ctx.gameplay_mapping_hash, ctx.mapping_hash = SCOPE[1], "unrelated-reroll"
        check("valid", "none", True)
        ctx.gameplay_mapping_hash = "different-base"
        check("invalid", "unobserved_start", True)
        ctx.server.socket.open = False
        check("invalid", "unobserved_start", False)
        ctx.server.socket.open = True
        ctx.mapping_key = "other-room"
        check("invalid", "room_changed", True)

    def test_new_observed_eligible_attempt_is_accepted_and_deduplicated(self):
        self.arm()
        self.assertEqual(self.gate.observe(result()), ("accepted", 101, True))
        self.assertEqual(self.gate.observe(result()), ("accepted", 101, False))
        self.assertEqual(self.store.checks(SCOPE), {101})

    def test_attach_mid_song_and_retained_snapshot_cannot_grant_credit(self):
        self.gate.observe(snapshot(1, 1000, open=True, last_result=result()["data"]))
        self.assertFalse(self.store.checks(SCOPE))
        self.assertIsNone(self.gate.observe(result())[1])

    def test_south_park_stalled_playback_regression(self):
        # Captured December 3: 38.127s chart, review after 12.043s, only 250ms active.
        self.allowed = [{**ROWS[0], "song_length_s": 38.127}]
        self.gate.observe(snapshot(0, 93080))
        self.gate.observe(snapshot(1, 93832, open=True, timer={"chart_s": 0}))
        self.gate.observe(snapshot(1, 95087, open=True, timer={"chart_s": 0}))
        self.gate.observe(snapshot(1, 98098, open=True, timer={"chart_s": 4.367}))
        self.gate.observe(snapshot(1, 104116, open=True, timer={"chart_s": 4.367}))
        self.gate.observe(snapshot(1, 104871, open=True, timer={"chart_s": 0}))
        decision = self.gate.observe(result(active_ms=250, captured_elapsed_ms=105875,
                                           notes_hit=0, notes_missed=0, notes_total=0))
        self.assertIn("Insufficient active playback", decision[0])
        self.assertIsNone(decision[1])
        self.assertFalse(self.store.checks(SCOPE))

    def test_majority_requires_more_than_half_and_not_successful_notes(self):
        self.allowed = [{**ROWS[0], "song_length_s": 2}]
        self.arm()
        for event, active in enumerate((999, 1000, 1001), 1):
            with self.subTest(active_ms=active):
                decision = self.gate.observe(result(event, active_ms=active,
                                                   notes_hit=0, notes_missed=0, notes_total=0))
                self.assertEqual(decision[1], 101 if active > 1000 else None)

    def test_missing_invalid_and_legacy_claim_durations_cannot_award(self):
        for attempt, duration in enumerate((None, 0, -1, True, "38", float("inf")), 1):
            with self.subTest(duration=duration):
                self.allowed = [{**ROWS[0], "song_length_s": duration}]
                self.gate.observe(snapshot(attempt - 1, attempt * 5000))
                self.gate.observe(snapshot(attempt, attempt * 5000 + 1000, open=True))
                decision = self.gate.observe(result(attempt, attempt, captured_elapsed_ms=attempt * 5000 + 3000))
                self.assertIsNone(decision[1])
                self.assertIn("Valid catalog duration", decision[0])
        # Pre-gate claims have no duration key at all.
        self.store.begin("legacy", 1, SCOPE, [{k: v for k, v in ROWS[0].items() if k != "song_length_s"}], 1000)
        self.store.bind("legacy", 1, PID)
        self.assertIsNone(self.store.decide({**result(), "session_id": "legacy"})[1])

    def test_unlock_arriving_mid_attempt_is_not_retroactive(self):
        self.allowed = []
        self.gate.observe(snapshot())
        self.gate.observe(snapshot(1, 1000, open=True))
        self.allowed = ROWS
        self.gate.observe(snapshot(1, 2000, open=True))
        self.assertIsNone(self.gate.observe(result())[1])

    def test_unlock_between_boundary_samples_is_conservatively_rejected(self):
        self.allowed = []
        self.gate.observe(snapshot())
        self.allowed = ROWS
        self.gate.observe(snapshot(1, 1000, open=True))
        self.assertIsNone(self.gate.observe(result())[1])

    def test_rr_invalidates_but_new_restart_can_recover(self):
        self.arm()
        self.gate.observe(snapshot(1, 1500, open=True, eligible=False, rr=True))
        self.assertIsNone(self.gate.observe(result(completion_candidate=False, invalid_reason="riff_repeater_opened"))[1])
        self.gate.observe(snapshot(2, 2000, open=True, rr=True, menu="RiffRepeater_Pause"))
        self.gate.observe(snapshot(2, 2100, open=True))
        self.assertEqual(self.gate.observe(result(2, 2, captured_elapsed_ms=4000))[1], 101)

    def test_pause_resume_rewind_does_not_create_another_attempt(self):
        self.arm()
        self.gate.observe(snapshot(1, 1500, open=True, menu="LearnASong_Pause"))
        self.gate.observe(snapshot(1, 2000, open=True, timer={"chart_s": 0.5}))
        self.assertEqual(self.gate.observe(result())[1], 101)

    def test_unassigned_or_changing_arrangement_is_rejected(self):
        self.arm()
        self.gate.observe(snapshot(1, 2000, pid=OTHER, open=True))
        self.assertIsNone(self.gate.observe(result(pid=OTHER))[1])

    def test_abandonment_without_result_and_closed_snapshot_never_award(self):
        self.arm()
        self.gate.observe(snapshot(1, 2000, open=False))
        self.assertFalse(self.store.checks(SCOPE))

    def test_native_timing_identity_or_eligibility_errors_are_rejected(self):
        self.arm()
        for index, changes in enumerate(({"completion_candidate": False}, {"active_ms": True}, {"active_ms": 0},
                                         {"captured_elapsed_ms": 1}, {"arrangement_id_candidate": OTHER},
                                         {"invalid_reason": "sampling_gap"}), 1):
            self.assertIsNone(self.gate.observe(result(index, **changes))[1])

    def test_claim_and_check_ledger_survive_reopening_before_replay(self):
        self.arm()
        # A later local catalog change cannot change the duration frozen in this claim.
        self.allowed = [{**ROWS[0], "song_length_s": 1000}]
        self.store.close()
        self.store = GameplayStore(self.path)
        self.gate = AttemptGate(self.store, lambda: (self.scope, self.allowed))
        self.gate.observe(hello())
        self.gate.observe(snapshot(1, 4000, open=False, last_result=result()["data"]))
        self.assertEqual(self.gate.observe(result())[1], 101)
        self.store.close()
        self.store = GameplayStore(self.path)
        self.assertEqual(self.store.checks(SCOPE), {101})

    def test_new_room_or_native_gap_cannot_reuse_an_active_claim(self):
        self.arm()
        self.store.change_room("room-b")
        self.assertIsNone(self.gate.observe(result())[1])
        self.gate.observe(snapshot(2, 2000, open=True))
        self.gate.observe(frame("gap", from_event_id=2, through_event_id=3))
        self.assertIsNone(self.gate.observe(result(4, 2, captured_elapsed_ms=4000))[1])

    def test_other_native_session_cannot_reuse_attempt_id(self):
        self.arm()
        self.assertIsNone(self.gate.observe({**result(), "session_id": "native-b"})[1])


class Writer:
    def __init__(self):
        self.lines = []

    def write(self, data):
        self.lines.append(json.loads(data))

    async def drain(self):
        pass


class ReceiptOrderingTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_decision_is_not_acked_and_raw_receipt_replay_recovers(self):
        with TemporaryDirectory() as directory:
            store = GameplayStore(Path(directory) / "events.sqlite3")
            gate = AttemptGate(store, lambda: (SCOPE, ROWS))
            writers = []

            async def receive():
                reader, writer = asyncio.StreamReader(), Writer()
                writers.append(writer)
                for message in (hello(), snapshot(), snapshot(1, 1000, open=True), result()):
                    reader.feed_data(json.dumps(message).encode() + b"\n")
                reader.feed_eof()
                await connection(reader, writer, store, observer=gate.observe, diagnostic=False)
                return writer

            try:
                with patch.object(store, "decide", side_effect=sqlite3.OperationalError("disk error")):
                    with self.assertRaises(sqlite3.OperationalError):
                        await receive()
                self.assertEqual(store.connection.execute("SELECT count(*) FROM results").fetchone()[0], 1)
                self.assertFalse(any(line["type"] == "ack" for line in writers[0].lines))
                self.assertFalse(store.checks(SCOPE))
                writer = await receive()
                self.assertEqual(store.checks(SCOPE), {101})
                self.assertEqual([line["event_id"] for line in writer.lines if line["type"] == "ack"], [1])
            finally:
                store.close()
