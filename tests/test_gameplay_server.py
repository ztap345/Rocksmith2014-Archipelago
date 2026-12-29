import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from MultiServer import get_received_items, send_items_to, send_new_items, update_client_status, register_location_checks
from NetUtils import NetworkItem, ClientStatus, LocationStore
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
        self.replay = []
        self.writers = set()

    async def connection(self, reader, writer):
        tasks = []
        self.writers.add(writer)
        try:
            client_hello = json.loads(await reader.readline())
            if client_hello.get("type") != "hello":
                raise AssertionError("expected receiver hello")
            greeting = frame("hello", read_only=True, last_event_id=self.last_event,
                             acknowledged_through=self.acknowledged)
            for message in (greeting, self.latest):
                writer.write(json.dumps(message).encode() + b"\n")
            for message in self.replay:
                if message['event_id'] > self.acknowledged:
                    writer.write(json.dumps(message).encode() + b'\n')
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
            self.writers.discard(writer)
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


class GameplayServerTestBase(APServerTestBase):
    player_yaml = "name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 2\n"

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.client.catalog = self.gameplay_catalog()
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

    def gameplay_catalog(self):
        return make_catalog(3)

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


class NonlinearGameplayServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 3\n  starting_song_count: 1\n'
                   '  goal_song_count: 1\n')

    async def test_specific_unlock_and_mapping_survive_reconnect(self):
        data = self.client.slot_data
        starts = set(self.client.unlocked_song_locations)
        locked = [check for check in data['checks'] if check['location_id'] not in starts]
        target = locked[-1]
        for _ in range(2):
            send_items_to(self.host, 0, 1, NetworkItem(target['required_item_id'], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: self.client.available_checks == 2)
        expected = starts | {target['location_id']}
        self.assertEqual(self.client.unlocked_song_locations, expected)
        self.assertEqual(self.client.song_unlocks, 1)
        mapping = self.client.mapping_hash
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, mapping)
        self.assertEqual(self.client.slot_data, data)
        self.assertEqual(self.client.unlocked_song_locations, expected)

    async def test_ap_completed_goal_does_not_count_even_after_reconnect(self):
        data = self.client.slot_data
        required = set(data['goal_locations'])
        send_items_to(self.host, 0, 1, NetworkItem(ITEM_NAME_TO_ID['Encore Clear'], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: len(self.client.items_received) == 1)
        await self.runtime.flush()
        self.assertFalse(self.client.finished_game)
        # Real AP check registration models server collection; no gameplay receipt is created.
        register_location_checks(self.host, 0, 1, required)
        await wait_until(lambda: required <= self.client.checked_locations)
        await self.runtime.flush()
        self.assertEqual(self.host.location_checks[0, 1], required)
        self.assertFalse(self.client.completed_goal_songs)
        self.assertFalse(self.runtime.store.checks((self.client.mapping_key, self.client.mapping_hash)))
        self.assertIn('[Goal song]', self.client.songs_text())
        self.assertIn('[Optional]', self.client.songs_text())
        before = len(self.client.items_received)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        await self.runtime.flush()
        self.assertEqual(len(self.client.items_received), before)
        self.assertFalse(self.client.finished_game)

    async def test_gameplay_completion_uses_song_specific_authorization(self):
        allowed = self.client.unlocked_song_locations
        row = next(row for row in self.client.mapping['assignments'] if row['location_id'] in allowed)
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1)
        await wait_until(lambda: row['location_id'] in self.client.checked_locations)
        self.assertIn(row['location_id'], self.runtime.store.checks((self.client.mapping_key, self.client.mapping_hash)))


class AllSongsGoalServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 3\n  starting_song_count: 3\n')

    async def test_all_checks_required_and_encore_awarded_once(self):
        data = self.client.slot_data
        required = data['goal_locations']
        register_location_checks(self.host, 0, 1, required[:-1])
        await wait_until(lambda: set(required[:-1]) <= self.client.checked_locations)
        await self.runtime.flush()
        self.assertNotIn(data['goal_location_id'], self.host.location_checks[0, 1])
        self.assertFalse(self.client.finished_game)
        register_location_checks(self.host, 0, 1, required[-1:])
        await wait_until(lambda: set(required) <= self.client.checked_locations)
        await self.runtime.flush()
        self.assertFalse(self.client.finished_game)
        self.assertFalse(self.client.completed_goal_songs)
        self.assertNotIn(data['goal_location_id'], self.host.location_checks[0, 1])
        for attempt, row in enumerate(self.client.mapping['assignments'], 1):
            await self.baseline(attempt - 1)
            await self.start_attempt(attempt, row['persistent_id'])
            await self.finish(attempt, row['persistent_id'], attempt)
        await wait_until(lambda: self.host.client_game_state[0, 1] == ClientStatus.CLIENT_GOAL)
        self.assertFalse(self.runtime.store.checks((self.client.mapping_key, self.client.gameplay_mapping_hash)))
        for _ in range(3):
            await self.runtime.flush()
        self.assertEqual(sum(item.item == ITEM_NAME_TO_ID['Encore Clear']
                             for item in self.client.items_received), 1)
        self.assertEqual(len(self.host.location_checks[0, 1]), 4)


class GameplayServerTests(GameplayServerTestBase):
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

class CompletionCollectionTests(GameplayServerTestBase):
    player_yamls = {
        'A_Rocksmith.yaml': 'name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 3\n',
        'Z_Buddy.yaml': 'name: FinishedBuddy\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 3\n',
    }

    async def collect_locked_check(self):
        self.assertEqual(self.client.slot, 1)
        row = self.row(1)
        # Keep the generated item pool intact, arranging one Buddy unlock at the
        # still-locked Rocksmith check to reproduce a specific collection case.
        locations = {slot: dict(self.host.locations[slot]) for slot in self.host.slot_info}
        source = next((slot, location) for slot, rows in locations.items() for location, item in rows.items()
                      if item[0] == ITEM_NAME_TO_ID['Song Unlock'] and item[1] == 2)
        source_slot, source_location = source
        locations[1][row['location_id']], locations[source_slot][source_location] = (
            locations[source_slot][source_location], locations[1][row['location_id']])
        self.host.locations = LocationStore(locations)
        self.host.collect_mode, self.host.release_mode = 'auto', 'disabled'
        update_client_status(self.host, SimpleNamespace(team=0, slot=2), ClientStatus.CLIENT_GOAL)
        await wait_until(lambda: row['location_id'] in self.client.checked_locations)
        self.assertEqual(self.client.song_unlocks, 0)
        return row

    def display_row(self, location):
        index = next(i for i,r in enumerate(self.client.mapping['assignments']) if r['location_id']==location)
        name = self.client.slot_data['checks'][index]['name']
        return next(line for line in self.client.songs_text().splitlines() if line.startswith(name+' —'))

    async def test_auto_collect_displays_locked_and_completed_independently(self):
        row = await self.collect_locked_check()
        label = self.display_row(row['location_id'])
        self.assertIn('Access: Locked', label)
        self.assertIn('Check: Completed', label)
        self.assertNotIn('Played:', label)
        self.assertEqual(self.client.available_checks, 1)
        self.assertFalse(self.runtime.pending_checks())
        self.assertFalse(self.client.finished_game)
        self.assertIn('Songs unlocked: 1/3', self.client.status_text())
        self.assertIn('AP checks completed:', self.client.status_text())

    async def test_unlock_changes_access_but_keeps_completed_clearance(self):
        row = await self.collect_locked_check()
        await self.give_unlock()
        await self.baseline(0)
        label = self.display_row(row['location_id'])
        self.assertIn('Access: Unlocked', label)
        self.assertIn('Check: Completed', label)
        self.assertEqual(self.client.available_checks, 2)
        before_checks = set(self.host.location_checks[0,1])
        before_items = [len(get_received_items(self.host,0,slot,True)) for slot in (1,2)]
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1)
        await self.runtime.flush()
        self.assertEqual(self.host.location_checks[0,1], before_checks)
        self.assertEqual([len(get_received_items(self.host,0,slot,True)) for slot in (1,2)],before_items)
        self.assertFalse(self.runtime.store.checks((self.client.mapping_key,self.client.mapping_hash)))

    async def test_reconnect_retains_independent_access_and_clearance(self):
        row = await self.collect_locked_check()
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda:self.client.assignment_ready)
        self.assertIn('Access: Locked',self.display_row(row['location_id']))
        self.assertIn('Check: Completed',self.display_row(row['location_id']))
        await self.give_unlock()
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda:self.client.assignment_ready)
        self.assertIn('Access: Unlocked',self.display_row(row['location_id']))
        self.assertIn('Check: Completed',self.display_row(row['location_id']))
