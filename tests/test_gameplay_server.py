import asyncio
import json
from pathlib import Path

from MultiServer import send_items_to, send_new_items
from NetUtils import NetworkItem, ClientStatus
from worlds.rocksmith.items import ITEM_NAME_TO_ID

from worlds.rocksmith.client.client import RocksmithContext
from worlds.rocksmith.client.gameplay import GameplayRuntime
from test_assignments import make_catalog
from test_client import APServerTestBase, wait_until
from test_gameplay import frame, snapshot, result


class Bridge:
    """Protocol-1 loopback peer using production receiver framing and ACK handling."""

    def __init__(self):
        self.queue = asyncio.Queue()
        self.latest = snapshot()
        self.last_event = self.acknowledged = 0
        self.acks = []

    async def connection(self, reader, writer):
        tasks = []
        try:
            client_hello = json.loads(await reader.readline())
            if client_hello.get("type") != "hello":
                raise AssertionError("expected receiver hello")
            greeting = frame("hello", read_only=True, last_event_id=self.last_event,
                             acknowledged_through=self.acknowledged)
            for message in (greeting, self.latest):
                writer.write(json.dumps(message).encode() + b"\n")
            await writer.drain()
            outbound = asyncio.create_task(self.queue.get())
            inbound = asyncio.create_task(reader.readline())
            tasks = [outbound, inbound]
            while True:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                if inbound in done:
                    line = inbound.result()
                    if not line:
                        break
                    ack = json.loads(line)
                    self.acks.append(ack)
                    self.acknowledged = ack["event_id"]
                    inbound = asyncio.create_task(reader.readline())
                if outbound in done:
                    message = outbound.result()
                    writer.write(json.dumps(message).encode() + b"\n")
                    await writer.drain()
                    outbound = asyncio.create_task(self.queue.get())
                tasks = [outbound, inbound]
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            writer.close()
            await writer.wait_closed()

    async def emit(self, message):
        if message["type"] == "snapshot":
            self.latest = message
        elif message["type"] == "result":
            self.last_event = message["event_id"]
        await self.queue.put(message)


class GameplayServerTests(APServerTestBase):
    player_yaml = "name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 2\n"

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.client.catalog = make_catalog(3)
        self.bridge = Bridge()
        self.bridge_listener = await asyncio.start_server(self.bridge.connection, "127.0.0.1", 0)
        self.bridge_port = self.bridge_listener.sockets[0].getsockname()[1]
        self.store_path = Path(self.directory.name) / (self._testMethodName + ".sqlite3")
        self.runtime = self.client.gameplay = GameplayRuntime(self.client, self.store_path, self.bridge_port)
        self.runtime.start()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        await self.baseline(0)

    async def asyncTearDown(self):
        await self.client.shutdown()
        await self.runtime.stop()
        self.client.gameplay = None
        self.bridge_listener.close()
        await self.bridge_listener.wait_closed()
        self.host.exit_event.set()
        self.listener.close()
        await self.listener.wait_closed()

    def row(self, index=0):
        return self.client.mapping["assignments"][index]

    async def baseline(self, attempt):
        await self.bridge.emit(snapshot(attempt, attempt * 300000, open=False))
        await wait_until(lambda: self.runtime.gate.previous_scope == (self.client.mapping_key, self.client.mapping_hash)
                         and self.runtime.gate.previous_id == attempt)

    async def start_attempt(self, attempt, pid):
        await self.bridge.emit(snapshot(attempt, attempt * 300000 + 1000, pid=pid, open=True))
        await wait_until(lambda: self.runtime.gate.previous_id == attempt)

    async def finish(self, attempt, pid, event, **changes):
        data = {"active_ms": 130000, "captured_elapsed_ms": attempt * 300000 + 200000, **changes}
        await self.bridge.emit(result(event, attempt, pid, **data))
        await wait_until(lambda: self.bridge.acknowledged == event)

    async def test_premature_review_is_acked_without_check_item_or_goal(self):
        first = self.row()
        await self.start_attempt(1, first["persistent_id"])
        await self.finish(1, first["persistent_id"], 1, active_ms=250,
                          notes_hit=0, notes_missed=0, notes_total=0)
        await self.runtime.flush()
        self.assertIn("Insufficient active playback", self.runtime.last_decision)
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertFalse(self.client.items_received)
        self.assertFalse(self.client.finished_game)
        self.assertFalse(self.runtime.pending_checks())

    async def test_two_eligible_completions_deliver_unlock_then_report_goal(self):
        first, final = self.row(), self.row(1)
        await self.start_attempt(1, first["persistent_id"])
        await self.finish(1, first["persistent_id"], 1)
        await wait_until(lambda: first["location_id"] in self.client.checked_locations and self.client.song_unlocks == 1)
        await self.baseline(1)
        await self.start_attempt(2, final["persistent_id"])
        await self.finish(2, final["persistent_id"], 2)
        await wait_until(lambda: self.host.client_game_state[0, 1] == ClientStatus.CLIENT_GOAL)
        self.assertEqual(len(self.host.location_checks[0, 1]), 2)
        self.assertEqual(len(self.client.items_received), 2)
        self.assertTrue(self.client.finished_game)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        await self.runtime.flush()
        self.assertEqual(len(self.client.items_received), 2)
        self.assertEqual(len(self.host.location_checks[0, 1]), 2)
        self.assertEqual(self.host.client_game_state[0, 1], ClientStatus.CLIENT_GOAL)

    async def test_locked_arrangement_does_not_become_eligible_when_item_arrives_mid_song(self):
        final = self.row(1)
        await self.start_attempt(1, final["persistent_id"])
        send_items_to(self.host, 0, 1, NetworkItem(ITEM_NAME_TO_ID["Song Unlock"], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: self.client.song_unlocks == 1)
        await self.bridge.emit(snapshot(1, 6500, pid=final["persistent_id"], open=True))
        await self.finish(1, final["persistent_id"], 1)
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertFalse(self.runtime.pending_checks())

    async def test_rr_invalid_completion_and_retained_result_never_send_checks(self):
        first = self.row()
        await self.start_attempt(1, first["persistent_id"])
        await self.bridge.emit(snapshot(1, 6500, pid=first["persistent_id"], open=True, eligible=False, rr=True))
        await self.finish(1, first["persistent_id"], 1, completion_candidate=False, invalid_reason="riff_repeater_opened")
        await self.bridge.emit(snapshot(1, 9000, last_result=result(1, 1, first["persistent_id"])["data"]))
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertFalse(self.runtime.pending_checks())

    async def test_completion_queued_offline_survives_client_restart_and_is_sent_once(self):
        first = self.row()
        await self.start_attempt(1, first["persistent_id"])
        await self.client.disconnect()
        await self.finish(1, first["persistent_id"], 1)
        self.assertFalse(self.host.location_checks[0, 1])
        await self.client.shutdown()
        await self.runtime.stop()
        self.client = RocksmithContext(password="test-password", catalog=make_catalog(3))
        self.client.username = "RocksmithPlayer"
        self.runtime = self.client.gameplay = GameplayRuntime(self.client, self.store_path, self.bridge_port)
        self.runtime.start()
        await self.join()
        await wait_until(lambda: first["location_id"] in self.client.checked_locations)
        self.assertEqual(self.client.song_unlocks, 1)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        await self.runtime.flush()
        self.assertEqual(len(self.host.location_checks[0, 1]), 1)
        self.assertEqual(self.client.song_unlocks, 1)

    async def test_cheated_goal_item_alone_does_not_report_goal(self):
        send_items_to(self.host, 0, 1, NetworkItem(ITEM_NAME_TO_ID["Encore Clear"], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: len(self.client.items_received) == 1)
        await self.runtime.flush()
        self.assertNotEqual(self.host.client_game_state[0, 1], ClientStatus.CLIENT_GOAL)
        self.assertFalse(self.client.finished_game)

    async def test_same_ap_session_reconnect_does_not_repeat_item_delivery(self):
        first = self.row()
        await self.start_attempt(1, first["persistent_id"])
        await self.finish(1, first["persistent_id"], 1)
        await wait_until(lambda: first["location_id"] in self.client.checked_locations)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        await self.runtime.flush()
        self.assertEqual(len(self.host.location_checks[0, 1]), 1)
        self.assertEqual(len(self.client.items_received), 1)

    async def test_other_room_ledger_never_sends_checks_to_current_slot(self):
        first = self.row()
        old_scope = ("some-other-room", "some-other-mapping")
        self.runtime.store.begin("old-native", 1, old_scope, [{**first, "song_length_s": 1.5}], 0)
        self.runtime.store.bind("old-native", 1, first["persistent_id"])
        message = {**result(1, 1, first["persistent_id"]), "session_id": "old-native"}
        self.runtime.store.decide(message)
        self.assertEqual(self.runtime.store.checks(old_scope), {first["location_id"]})
        await self.runtime.flush()
        self.assertFalse(self.host.location_checks[0, 1])
