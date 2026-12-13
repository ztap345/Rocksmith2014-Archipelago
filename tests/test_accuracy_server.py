import asyncio

from NetUtils import ClientStatus
from worlds.rocksmith.accuracy import star_checks
from test_client import APServerTestBase, wait_until
from test_assignments import make_catalog
from test_gameplay import result, snapshot
from test_gameplay_server import GameplayServerTestBase
from test_accuracy import accuracy_data


class AccuracyServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 1\n  accuracy_stars: 3\n'
                   '  accuracy_low_percent: 60\n  accuracy_high_percent: 90\n')

    async def asyncSetUp(self):
        await super().asyncSetUp()
        # Preserve optional stars after goal for explicit replay verification.
        self.host.release_mode = self.host.collect_mode = 'disabled'

    def stars(self):
        return [star['location_id'] for star in star_checks(self.client.slot_data, 1)]

    async def test_goals_unchanged_and_replay_earns_only_remaining_tiers(self):
        row = self.row()
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1, **accuracy_data(50))
        await wait_until(lambda: self.host.client_game_state[0, 1] == ClientStatus.CLIENT_GOAL)
        self.assertEqual(self.host.location_checks[0, 1], {row['location_id'], self.client.slot_data['goal_location_id']})
        self.assertTrue(self.client.finished_game)
        self.assertEqual(len(self.client.items_received), 2)
        self.assertTrue(self.runtime.authorization()[1])
        await self.baseline(1)
        await self.start_attempt(2, row['persistent_id'])
        await self.finish(2, row['persistent_id'], 2, **accuracy_data(75))
        await wait_until(lambda: set(self.stars()[:2]) <= self.client.checked_locations)
        self.assertEqual(len(self.client.items_received), 4)
        self.assertNotIn(self.stars()[2], self.client.checked_locations)
        self.assertIn('Accuracy Star 3: 90% — Not completed', self.client.songs_text())
        await self.baseline(2)
        await self.start_attempt(3, row['persistent_id'])
        await self.finish(3, row['persistent_id'], 3, **accuracy_data(95))
        await wait_until(lambda: set(self.stars()) <= self.client.checked_locations)
        self.assertEqual(len(self.client.items_received), 5)
        self.assertFalse(self.runtime.authorization()[1])
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(len(self.client.items_received), 5)
        self.assertEqual(len(self.host.location_checks[0, 1]), 5)

    async def test_offline_batch_is_durable_and_replay_does_not_duplicate_rewards(self):
        row = self.row()
        await self.start_attempt(1, row['persistent_id'])
        await self.client.disconnect()
        await self.finish(1, row['persistent_id'], 1, **accuracy_data(95))
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertEqual(len(self.runtime.store.checks((self.runtime.store.claim('native-a', 1)['room'],
                                                       self.runtime.store.claim('native-a', 1)['mapping']))), 4)
        await self.join()
        await wait_until(lambda: self.client.finished_game and set(self.stars()) <= self.client.checked_locations)
        self.assertEqual(len(self.client.items_received), 5)
        replay = result(1, 1, row['persistent_id'], active_ms=130000,
                        captured_elapsed_ms=500000, **accuracy_data(95))
        self.bridge.acknowledged = 0  # Model a lost ACK, then a legal reconnect replay.
        self.bridge.replay = [replay]
        previous_acks = len(self.bridge.acks)
        for writer in tuple(self.bridge.writers):
            writer.close()
            await writer.wait_closed()
        await wait_until(lambda: len(self.bridge.acks) > previous_acks)
        self.bridge.replay = []
        self.assertEqual(len(self.client.items_received), 5)
        self.assertEqual(len(self.host.location_checks[0, 1]), 5)

    async def test_zero_notes_and_short_results_do_not_fabricate_stars(self):
        row = self.row()
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1, active_ms=1, **accuracy_data(100))
        self.assertFalse(self.host.location_checks[0, 1])
        await self.baseline(1)
        await self.start_attempt(2, row['persistent_id'])
        await self.finish(2, row['persistent_id'], 2, **accuracy_data(0, 0))
        await wait_until(lambda: row['location_id'] in self.client.checked_locations)
        self.assertFalse(set(self.stars()) & self.client.checked_locations)

    async def test_live_accuracy_does_not_award_before_results(self):
        row = self.row()
        await self.start_attempt(1, row['persistent_id'])
        await self.bridge.emit(snapshot(1, 302000, pid=row['persistent_id'], open=True,
                                        notes={'hits': 100, 'misses': 0}, accuracy_percent=100))
        await asyncio.sleep(0.1)
        await self.runtime.flush()
        self.assertFalse(self.host.location_checks[0, 1])

    async def test_normal_auto_release_can_clear_optional_stars_without_accuracy_awards(self):
        self.host.release_mode = 'auto'
        row = self.row()
        await self.start_attempt(1, row['persistent_id'])
        await self.finish(1, row['persistent_id'], 1, **accuracy_data(50))
        await wait_until(lambda: set(self.stars()) <= self.client.checked_locations)
        self.assertEqual(self.runtime.store.checks((self.client.mapping_key, self.client.mapping_hash)),
                         {row['location_id']})
        self.assertFalse(self.runtime.authorization()[1])


class SchemaFourAccuracyCompatibilityTests(APServerTestBase):
    modern_progression = True
    player_yaml = 'name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 1\n'

    async def test_existing_schema_four_room_restores_without_stars(self):
        data = self.host.slot_data[1]
        data['schema_version'] = 4
        data.pop('goal_song_count')
        data.pop('goal_requires_all_accuracy_stars')
        data['goal_mode'] = 'all_songs'
        data.pop('accuracy_thresholds_bps')
        self.client.catalog = make_catalog(1)
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        mapping_hash = self.client.mapping_hash
        self.assertEqual(self.client.slot_data['schema_version'], 4)
        self.assertEqual(self.client.unlocked_check_locations, self.client.unlocked_song_locations)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, mapping_hash)
