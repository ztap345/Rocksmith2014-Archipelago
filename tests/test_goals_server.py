"""Real AP server and TCP telemetry peer exercise star-gated Encore reporting."""
from MultiServer import register_location_checks, send_items_to, send_new_items
from NetUtils import NetworkItem
from worlds.rocksmith.accuracy import star_checks
from worlds.rocksmith.items import ITEM_NAME_TO_ID
from worlds.rocksmith.progression import goal_checks
from test_accuracy import accuracy_data
from test_client import APServerTestBase, wait_until
from test_gameplay_server import GameplayServerTestBase
from test_assignments import make_catalog
from test_goals import old_goal_data
from test_gameplay import snapshot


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

    async def test_ap_clearance_counts_but_encore_item_does_not_bypass_missing_stars(self):
        data = self.client.slot_data
        required = goal_checks(data)
        goal = data['goal_locations'][0]
        last_star = max(required)
        send_items_to(self.host, 0, 1, NetworkItem(ITEM_NAME_TO_ID['Encore Clear'], -1, 0, 1))
        send_new_items(self.host)
        register_location_checks(self.host, 0, 1, (required - {last_star}) | {data['goal_location_id']})
        await wait_until(lambda: required - {last_star} <= self.client.checked_locations)
        await self.runtime.flush()
        self.assertFalse(self.client.finished_game)
        self.assertFalse(self.client.completed_goal_songs)
        register_location_checks(self.host, 0, 1, {last_star})
        await wait_until(lambda: self.client.finished_game)
        self.assertEqual(self.client.completed_goal_songs, {goal})
        self.assertFalse(self.runtime.store.checks((self.client.mapping_key, self.client.mapping_hash)))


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
        await wait_until(lambda: self.client.completed_goal_songs)
        self.assertEqual(self.client.goal_requirement_text, 'Completion only')
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, fingerprint)
        self.assertEqual(self.client.goal_requirement_text, 'Completion only')
