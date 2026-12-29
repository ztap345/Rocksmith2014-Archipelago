"""Real AP server and TCP telemetry peer exercise star-gated Encore reporting."""
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import websockets
from MultiServer import Context, register_location_checks, send_items_to, send_new_items, server, update_client_status
from NetUtils import NetworkItem, LocationStore, ClientStatus
from worlds.rocksmith.accuracy import star_checks
from worlds.rocksmith.items import ITEM_NAME_TO_ID
from worlds.rocksmith.progression import goal_checks
from test_accuracy import accuracy_data
from test_client import APServerTestBase, wait_until
from test_gameplay_server import GameplayServerTestBase
from test_assignments import make_catalog
from test_goals import old_goal_data
from test_gameplay import snapshot
from worlds.rocksmith.client.client import RocksmithContext


class StarGoalServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 2\n  starting_song_count: 1\n  goal_song_count: 1\n'
                   '  accuracy_stars: 3\n  goal_requires_all_accuracy_stars: true\n')

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.host.release_mode = self.host.collect_mode = 'disabled'

    async def test_partial_goal_stays_unfinished_then_replay_and_reconnect(self):
        data = self.client.slot_data
        goal = data['goal_locations'][0]
        row = next(row for row in self.client.mapping['assignments'] if row['location_id'] == goal)
        index = next(i for i, check in enumerate(data['checks'], 1) if check['location_id'] == goal)
        key = data['checks'][index - 1]['required_item_id']
        if key is not None:
            send_items_to(self.host, 0, 1, NetworkItem(key, -1, 0, 1))
            send_new_items(self.host)
            await wait_until(lambda: goal in self.client.unlocked_song_locations)
            # Let telemetry observe the new access before the attempt boundary, as in normal play.
            await self.bridge.emit(snapshot(0, 500, open=False))
            await wait_until(lambda: any(row['location_id'] == goal for row in self.runtime.gate.previous_allowed))
        stars = [star['location_id'] for star in star_checks(data, index)]
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1, **accuracy_data(75))
        await wait_until(lambda: {goal, *stars[:2]} <= self.client.checked_locations)
        await self.runtime.flush()
        self.assertFalse(self.client.finished_game)
        self.assertNotIn(data['goal_location_id'], self.host.location_checks[0, 1])
        self.assertEqual(self.client.completed_goal_songs, set())
        self.assertIn('Goal songs completed: 0/1', self.client.status_text())
        self.assertIn('Completion + all accuracy stars (highest: 90%)', self.client.status_text())
        fingerprint = self.client.mapping_hash
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, fingerprint)
        self.assertFalse(self.client.finished_game)
        await self.baseline(1)
        await self.start_attempt(2, row['persistent_id'])
        await self.finish(2, row['persistent_id'], 2, **accuracy_data(90))
        await wait_until(lambda: self.client.finished_game)
        self.assertEqual(self.client.completed_goal_songs, {goal})
        self.assertEqual(self.host.location_checks[0, 1], goal_checks(data) | {data['goal_location_id']})
        before = len(self.client.items_received)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        await self.runtime.flush()
        self.assertTrue(self.client.finished_game)
        self.assertEqual(len(self.client.items_received), before)

    async def test_ap_clearance_and_encore_require_native_completion_and_stars(self):
        data = self.client.slot_data
        required = goal_checks(data)
        goal = data['goal_locations'][0]
        send_items_to(self.host, 0, 1, NetworkItem(ITEM_NAME_TO_ID['Encore Clear'], -1, 0, 1))
        send_new_items(self.host)
        register_location_checks(self.host, 0, 1, required | {data['goal_location_id']})
        await wait_until(lambda: required <= self.client.checked_locations)
        await self.runtime.flush()
        self.assertFalse(self.client.finished_game)
        self.assertFalse(self.client.completed_goal_songs)
        index = next(i for i, check in enumerate(data['checks'], 1) if check['location_id'] == goal)
        key = data['checks'][index - 1]['required_item_id']
        if key is not None:
            send_items_to(self.host, 0, 1, NetworkItem(key, -1, 0, 1))
            send_new_items(self.host)
            await wait_until(lambda: goal in self.client.unlocked_song_locations)
        row = self.client.mapping['assignments'][index - 1]
        await self.baseline(0)
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1, **accuracy_data(75))
        await self.runtime.flush()
        self.assertFalse(self.client.finished_game)
        self.assertFalse(self.client.completed_goal_songs)
        await self.baseline(1)
        await self.start_attempt(2, row['persistent_id'])
        await self.finish(2, row['persistent_id'], 2, **accuracy_data(90))
        await wait_until(lambda: self.client.finished_game)
        self.assertEqual(self.client.completed_goal_songs, {goal})
        self.assertFalse(self.runtime.store.checks((self.client.mapping_key, self.client.mapping_hash)))
        self.assertEqual(self.client.rerolls.balance, data['reroll_starting_points'])


class SchemaFiveGoalCompatibilityTests(APServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 1\n  accuracy_stars: 3\n')

    async def test_existing_room_restores_completion_only_goals(self):
        self.host.slot_data[1] = old_goal_data(self.host.slot_data[1])
        self.client.catalog = make_catalog(1)
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.slot_data['schema_version'], 5)
        fingerprint = self.client.mapping_hash
        register_location_checks(self.host, 0, 1, set(self.client.slot_data['goal_locations']))
        await wait_until(lambda: set(self.client.slot_data['goal_locations']) <= self.client.checked_locations)
        self.assertFalse(self.client.completed_goal_songs)
        self.assertEqual(self.client.goal_requirement_text, 'Completion only — gameplay required')
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, fingerprint)
        self.assertEqual(self.client.goal_requirement_text, 'Completion only — gameplay required')


class AutoCollectionGoalTests(GameplayServerTestBase):
    modern_progression = True
    player_yamls = {
        'A.yaml': 'name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 1\n',
        'B.yaml': 'name: FinishedBuddy\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 1\n',
    }

    async def test_other_player_auto_collection_clears_checks_but_not_gameplay_goal(self):
        row = self.row()
        locations = {slot: dict(self.host.locations[slot]) for slot in self.host.slot_info}
        source_slot, source_location = next((slot, loc) for slot, rows in locations.items()
                                            for loc, item in rows.items() if item[1] == 2)
        locations[1][row['location_id']], locations[source_slot][source_location] = (
            locations[source_slot][source_location], locations[1][row['location_id']])
        self.host.locations = LocationStore(locations)
        self.host.collect_mode, self.host.release_mode = 'auto', 'disabled'
        update_client_status(self.host, SimpleNamespace(team=0, slot=2), ClientStatus.CLIENT_GOAL)
        await wait_until(lambda: row['location_id'] in self.client.checked_locations)
        await self.runtime.flush()
        self.assertIn('Check: Completed', self.client.songs_text())
        self.assertFalse(self.client.completed_goal_songs)
        self.assertFalse(self.client.finished_game)
        self.assertNotIn(self.client.slot_data['goal_location_id'], self.host.location_checks[0, 1])
        await self.baseline(0)
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1)
        await wait_until(lambda: self.client.finished_game)
        self.assertEqual(self.client.completed_goal_songs, {row['location_id']})
        self.assertFalse(self.runtime.pending_checks())
        self.assertFalse(self.runtime.store.checks((self.client.mapping_key, self.client.gameplay_mapping_hash)))
        self.assertEqual(self.client.rerolls.balance, self.client.slot_data['reroll_starting_points'])

    async def test_gameplay_proof_survives_server_restart_and_fresh_client_without_local_ledger(self):
        row = self.row()
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1)
        await wait_until(lambda: self.client.finished_game)
        saved = Path(self.directory.name) / 'gameplay-goal.apsave'
        self.host.saving, self.host.save_filename = True, str(saved)
        self.assertTrue(self.host.save(now=True))
        self.host.exit_event.set()
        port = self.listener.sockets[0].getsockname()[1]
        self.listener.close()
        await self.listener.wait_closed()
        restored = Context('127.0.0.1', port, None, 'test-password', 1, 10, True)
        restored.load(str(self.seed))
        restored.save_filename = str(saved)
        with patch.object(restored, '_start_async_saving'):
            restored.init_save(True)
        self.host = restored
        self.listener = await websockets.serve(partial(server, ctx=self.host), '127.0.0.1', port)
        other = RocksmithContext(password='test-password', catalog=self.gameplay_catalog())
        other.username = 'RocksmithPlayer'
        try:
            await other.connect(self.address)
            await wait_until(lambda: other.assignment_ready)
            self.assertIsNone(other.gameplay)
            self.assertEqual(other.completed_goal_songs, {row['location_id']})
            self.assertEqual(other.goals.checks, {row['location_id']})
        finally:
            await other.shutdown()
