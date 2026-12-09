import sqlite3
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from BaseClasses import CollectionState
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.accuracy import (
    MAX_STARS, STAR_LOCATION_IDS, final_accuracy, star_name, star_checks, thresholds, unlocked_checks,
)
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.client.gameplay import AttemptGate, GameplayStore
from worlds.rocksmith.client.songs import AccuracyStar, visible_rows, song_details
from test_gameplay import PID, SCOPE, ROWS, hello, snapshot, result
import test_songs


def accuracy_data(hits=75, total=100, **changes):
    return {'accuracy_usable': True, 'counters_status': 'available', 'counters_age_ms': 0,
            'counters_source': 'review', 'notes_hit': hits, 'notes_missed': total - hits,
            'notes_total': total, 'accuracy_percent': 100 * hits / total if total else 0, **changes}


class AccuracyConfigurationTests(unittest.TestCase):
    def world(self, **options):
        return setup_multiworld(RocksmithWorld, seed=12361,
                               options={'song_check_count': 3, **options}).worlds[1]

    def test_threshold_endpoints_rounding_disable_and_one_star(self):
        self.assertEqual(thresholds(0, 90, 60), [])
        self.assertEqual(thresholds(1, 90, 60), [6000])
        self.assertEqual(thresholds(3, 60, 90), [6000, 7500, 9000])
        self.assertEqual(thresholds(4, 0, 1), [0, 33, 67, 100])
        self.assertEqual(thresholds(5, 60, 90), [6000, 6750, 7500, 8250, 9000])
        for args in ((True, 60, 90), (6, 60, 90), (-1, 60, 90), (3, 90, 90),
                     (3, 90, 60), (2, 0, 101), (2, 60.5, 90)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                thresholds(*args)

    def test_stable_ids_balanced_pool_and_no_extra_arrangements(self):
        ids = set()
        for count in (1, 3, 50):
            for stars in (0, 1, MAX_STARS):
                world = self.world(song_check_count=count, accuracy_stars=stars)
                data = world.fill_slot_data()
                validate_slot_data(data)
                self.assertEqual(len(data['checks']), count)
                self.assertEqual(len(world.multiworld.get_locations()), count * (1 + stars) + 1)
                self.assertEqual(len(world.multiworld.itempool), count * (1 + stars))
                self.assertEqual(world.fill_slot_data(), data)
                for song in range(1, count + 1):
                    for tier in range(1, stars + 1):
                        self.assertEqual(world.get_location(star_name(song, tier)).address,
                                         STAR_LOCATION_IDS[song, tier])
                        ids.add(STAR_LOCATION_IDS[song, tier])
        self.assertEqual(len(ids), 250)

    def test_invalid_slot_data_fails_closed_and_schema_four_still_works(self):
        data = self.world(accuracy_stars=3).fill_slot_data()
        for bad in (None, {}, [True], [75.0], [-1], [10001], [6000, 6000], [9000, 6000], list(range(6))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_slot_data({**data, 'accuracy_thresholds_bps': bad})
        missing = dict(data)
        missing.pop('accuracy_thresholds_bps')
        with self.assertRaises(ValueError):
            validate_slot_data(missing)
        legacy = {**missing, 'schema_version': 4}
        self.assertEqual(validate_slot_data(legacy), legacy)
        self.assertFalse(star_checks(legacy, 1))
        with self.assertRaises(ValueError):
            validate_slot_data({**data, 'schema_version': 4})

    def test_stars_share_song_access_and_do_not_gate_the_goal(self):
        world = self.world(accuracy_stars=3, starting_song_count=1)
        data = world.fill_slot_data()
        free = next(i for i, check in enumerate(data['checks'], 1) if check['required_item_id'] is None)
        locked = next(i for i in range(1, 4) if i != free)
        state = CollectionState(world.multiworld)
        self.assertTrue(world.get_location(star_name(free, 3)).can_reach(state))
        self.assertFalse(world.get_location(star_name(locked, 1)).can_reach(state))
        free_location = data['checks'][free-1]['location_id']
        self.assertEqual(unlocked_checks(data, {free_location}),
                         {free_location} | {star['location_id'] for star in star_checks(data, free)})
        self.assertEqual(set(data['goal_locations']), {check['location_id'] for check in data['checks']})
        one = self.world(song_check_count=1, accuracy_stars=5)
        self.assertTrue(one.get_location('Encore').can_reach(CollectionState(one.multiworld)))

    def test_multiplayer_fill_with_optional_star_locations(self):
        for seed in range(5):
            mw = setup_multiworld([RocksmithWorld, RocksmithWorld], seed=seed,
                                  options=[{'song_check_count': 3, 'accuracy_stars': 5},
                                           {'song_check_count': 4, 'accuracy_stars': 3,
                                            'goal': 'random_subset', 'goal_song_count': 2}])
            distribute_items_restrictive(mw)
            self.assertTrue(mw.can_beat_game())
            self.assertTrue(mw.fulfills_accessibility())


class FinalAccuracyTests(unittest.TestCase):
    def test_fresh_counts_and_cached_gameplay_source(self):
        self.assertEqual(final_accuracy(accuracy_data()), ('available', 75, 100))
        self.assertEqual(final_accuracy(accuracy_data(counters_source='gameplay', counters_age_ms=1000)),
                         ('available', 75, 100))

    def test_unusable_and_inconsistent_counter_data(self):
        for change in ({'accuracy_usable': False}, {'counters_status': 'stale'}, {'counters_age_ms': 1001},
                       {'counters_age_ms': True}, {'notes_hit': True}, {'notes_missed': -1},
                       {'notes_hit': 75.0}, {'notes_total': 101}, {'accuracy_percent': 74.9},
                       {'accuracy_percent': float('nan')}, {'accuracy_percent': float('inf')},
                       {'counters_source': 'riff_repeater'}):
            with self.subTest(change=change):
                self.assertIsNone(final_accuracy(accuracy_data(**change))[1])
        self.assertIsNone(final_accuracy(accuracy_data(0, 0))[1])
        self.assertIsNone(final_accuracy({})[1])


class AccuracyAwardsTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'stars.sqlite3'
        self.store = GameplayStore(self.path)
        self.addCleanup(lambda: self.store.close())
        self.stars = [{'location_id': STAR_LOCATION_IDS[1, tier], 'threshold_bps': threshold}
                      for tier, threshold in enumerate((3000, 6000, 9000), 1)]
        self.allowed = [{**ROWS[0], 'accuracy_stars': self.stars}]
        self.gate = AttemptGate(self.store, lambda: (SCOPE, self.allowed))
        self.gate.observe(hello())
        self.attempt = 0

    def finish(self, hits=75, total=100, **changes):
        self.gate.observe(snapshot(self.attempt, self.attempt * 10000))
        self.attempt += 1
        self.gate.observe(snapshot(self.attempt, self.attempt * 10000 + 1000, open=True))
        data = {'captured_elapsed_ms': self.attempt * 10000 + 3000, **accuracy_data(hits, total), **changes}
        message = result(self.attempt, self.attempt, **data)
        decision = self.gate.observe(message)
        return message, decision

    def test_progressive_replays_award_only_new_tiers(self):
        message, _ = self.finish(50)
        self.assertEqual(self.store.checks(SCOPE), {101, self.stars[0]['location_id']})
        self.allowed[0]['completion_pending'] = False
        message, _ = self.finish(75)
        self.assertEqual(self.store.result_checks('native-a', 2), {self.stars[1]['location_id']})
        message, _ = self.finish(95)
        expected = {101} | {star['location_id'] for star in self.stars}
        self.assertEqual(self.store.checks(SCOPE), expected)
        self.assertFalse(self.store.decide(message)[2])
        self.finish(25)
        self.assertEqual(self.store.checks(SCOPE), expected)

    def test_exact_ratio_boundary_and_all_reached_tiers(self):
        self.allowed[0]['accuracy_stars'] = [dict(star, threshold_bps=limit)
                                           for star, limit in zip(self.stars, (3333, 6667, 10000))]
        self.finish(2, 3)
        self.assertEqual(self.store.checks(SCOPE), {101, self.stars[0]['location_id']})
        self.finish(3, 3)
        self.assertEqual(self.store.checks(SCOPE), {101} | {star['location_id'] for star in self.stars})

    def test_missing_or_zero_accuracy_does_not_block_completion(self):
        message, _ = self.finish(0, 0)
        self.assertEqual(self.store.checks(SCOPE), {101})
        self.assertIn('zero judged', self.store.accuracy_decision('native-a', 1)[0])

    def test_short_or_rr_attempt_cannot_award_stars(self):
        self.finish(100, active_ms=1)
        self.finish(100, completion_candidate=False, invalid_reason='riff_repeater_opened')
        self.assertFalse(self.store.checks(SCOPE))

    def test_unusable_accuracy_can_be_retried_without_losing_completion(self):
        for change in ({'accuracy_usable': False}, {'counters_age_ms': 1001}, {'notes_total': 101},
                       {'accuracy_percent': 94}, {'notes_hit': True}):
            self.finish(95, **change)
            self.assertEqual(self.store.checks(SCOPE), {101})
        self.allowed[0]['completion_pending'] = False
        self.finish(95)
        self.assertEqual(len(self.store.checks(SCOPE)), 4)

    def test_star_batch_rolls_back_atomically_before_retry(self):
        self.store.connection.execute(f'''CREATE TRIGGER fail_star BEFORE INSERT ON accepted_checks
            WHEN NEW.location={self.stars[1]['location_id']} BEGIN SELECT RAISE(ABORT, 'test failure'); END''')
        with self.assertRaises(sqlite3.IntegrityError):
            self.finish(95)
        self.assertFalse(self.store.checks(SCOPE))
        self.assertFalse(self.store.connection.execute('SELECT * FROM completion_decisions').fetchall())
        self.assertFalse(self.store.connection.execute('SELECT * FROM accuracy_decisions').fetchall())
        self.store.connection.execute('DROP TRIGGER fail_star')
        message = result(1, 1, captured_elapsed_ms=13000, **accuracy_data(95))
        self.store.decide(message)
        self.assertEqual(len(self.store.checks(SCOPE)), 4)

    def test_version_one_upgrade_preserves_existing_decisions(self):
        self.allowed = ROWS
        self.finish()
        self.store.connection.execute('DROP TABLE accuracy_decisions')
        self.store.connection.execute('PRAGMA user_version=1')
        self.store.close()
        self.store = GameplayStore(self.path)
        self.assertEqual(self.store.checks(SCOPE), {101})
        self.assertEqual(self.store.connection.execute('PRAGMA user_version').fetchone()[0], 2)
        self.assertFalse(self.store.decide(result(1, 1))[2])


class AccuracyPresentationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_songs.SongsPresentationTests.asyncSetUp
    asyncTearDown = test_songs.SongsPresentationTests.asyncTearDown

    async def test_completed_song_with_missing_stars_is_incomplete_and_replay_ready(self):
        from worlds.rocksmith.client.songs import song_rows
        base = song_rows(self.ctx)[0]
        row = replace(base, access='Unlocked', check='Completed', stars=(
            AccuracyStar(1, 6000, 1001, 'Completed'), AccuracyStar(2, 9000, 1002, 'Not completed')))
        self.assertEqual(visible_rows((row,), completion='Incomplete'), (row,))
        self.assertFalse(visible_rows((row,), completion='Completed'))
        self.assertIn('Star 2: 90% — Not completed', song_details(row))
        pending = replace(row, stars=(AccuracyStar(1, 9000, 1002, 'Pending AP confirmation'),))
        self.assertEqual(visible_rows((pending,), completion='Pending'), (pending,))
