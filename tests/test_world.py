import json
import unittest

from BaseClasses import CollectionState
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds import AutoWorldRegister
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.items import ITEM_NAME_TO_ID
from worlds.rocksmith.locations import LOCATION_NAME_TO_ID
from worlds.rocksmith.options import ExcludedArrangementIds, ExcludedSongKeys, SongCheckCount
from worlds.rocksmith.progression import ENCORE_LOCATION_NAME, SONG_UNLOCK_IDS, song_unlock_name


class WorldTests(unittest.TestCase):
    def make_world(self, count=10, **options):
        return setup_multiworld(RocksmithWorld, seed=12345, options={"song_check_count": count, **options})

    def test_pool_balance_and_real_goal(self):
        for count in (1, 10, 50):
            with self.subTest(count=count):
                mw = self.make_world(count)
                self.assertEqual(len(mw.get_locations()), count + 1)
                self.assertEqual(len(mw.get_unfilled_locations()), len(mw.itempool))
                self.assertEqual(len(mw.itempool), count)
                goal = mw.get_location(ENCORE_LOCATION_NAME, 1)
                self.assertTrue(goal.locked)
                self.assertEqual(goal.item.name, "Encore Clear")
                self.assertEqual(goal.item.code, ITEM_NAME_TO_ID["Encore Clear"])
                self.assertEqual(goal.address, LOCATION_NAME_TO_ID[goal.name])

    def test_unlock_gates_and_goal(self):
        mw = self.make_world(5)
        state = CollectionState(mw)
        starts = mw.worlds[1].starting_songs
        owned = set(starts)
        for index in range(1, 6):
            if index in starts:
                continue
            self.assertEqual({loc.name for loc in mw.get_reachable_locations(state)},
                             {f"Song Check {value:02d}" for value in owned})
            self.assertFalse(mw.has_beaten_game(state))
            state.collect(mw.worlds[1].create_item(song_unlock_name(index)), prevent_sweep=True)
            owned.add(index)
        self.assertIn(ENCORE_LOCATION_NAME, {loc.name for loc in mw.get_reachable_locations(state)})
        state.collect(mw.worlds[1].create_item("Encore Clear"), prevent_sweep=True)
        self.assertTrue(mw.has_beaten_game(state))

    def test_restrictive_fill_and_accessibility(self):
        for count in (1, 10, 50):
            for seed in (0, 12345, 67890):
                with self.subTest(count=count, seed=seed):
                    mw = setup_multiworld(RocksmithWorld, seed=seed, options={"song_check_count": count})
                    distribute_items_restrictive(mw)
                    self.assertFalse(mw.get_unfilled_locations())
                    self.assertTrue(mw.can_beat_game())
                    self.assertTrue(mw.fulfills_accessibility())

    def test_two_player_fill(self):
        mw = setup_multiworld([RocksmithWorld, RocksmithWorld], seed=12345,
                              options=[{"song_check_count": 5}, {"song_check_count": 10}])
        distribute_items_restrictive(mw)
        self.assertFalse(mw.get_unfilled_locations())
        self.assertTrue(mw.can_beat_game())
        self.assertTrue(mw.fulfills_accessibility())

    def test_fixed_ids_and_no_loaded_world_collisions(self):
        self.assertEqual(len(set(LOCATION_NAME_TO_ID.values())), 301)
        for game, world in AutoWorldRegister.world_types.items():
            if game == RocksmithWorld.game:
                continue
            self.assertFalse(set(ITEM_NAME_TO_ID.values()) & set(world.item_name_to_id.values()), game)
            self.assertFalse(set(LOCATION_NAME_TO_ID.values()) & set(world.location_name_to_id.values()), game)
        small, large = self.make_world(1), self.make_world(50)
        self.assertEqual(small.get_location("Song Check 01", 1).address,
                         large.get_location("Song Check 01", 1).address)

    def test_slot_data_is_plain_stable_and_library_independent(self):
        mw = self.make_world(4, excluded_song_keys=["ExampleSong"],
                             excluded_arrangement_ids=["ab" * 16])
        world = mw.worlds[1]
        data = world.fill_slot_data()
        self.assertEqual(json.loads(json.dumps(data)), data)
        self.assertEqual(world.fill_slot_data(), data)
        self.assertEqual(data["excluded_song_keys"], ["ExampleSong"])
        self.assertEqual(data["excluded_arrangement_ids"], ["AB" * 16])
        self.assertTrue(data["rr_invalidates_attempt"])
        self.assertEqual(sum(check["required_item_id"] is None for check in data["checks"]), 2)
        self.assertEqual(data["goal_location_id"], LOCATION_NAME_TO_ID[ENCORE_LOCATION_NAME])
        self.assertEqual(set(data['goal_locations']), {check['location_id'] for check in data['checks']})
        self.assertEqual(len(data["assignment_seed"]), 32)
        self.assertEqual(self.make_world(4).worlds[1].fill_slot_data()["assignment_seed"], data["assignment_seed"])

    def test_assignment_seeds_are_player_specific(self):
        mw = setup_multiworld([RocksmithWorld, RocksmithWorld], seed=12345)
        self.assertNotEqual(mw.worlds[1].assignment_seed, mw.worlds[2].assignment_seed)

    def test_exclusion_validation(self):
        for value in ([""], [" song"], [1]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ExcludedSongKeys.from_any(value)
        for value in (["Lead"], ["g" * 32], ["a" * 31], [1]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ExcludedArrangementIds.from_any(value)
        self.assertEqual(ExcludedSongKeys.from_any([]).value, set())
        self.assertEqual(ExcludedArrangementIds.from_any(["ab" * 16, "AB" * 16]).value, {"AB" * 16})

    def test_check_count_bounds(self):
        for count in (0, 51):
            with self.assertRaises(Exception):
                SongCheckCount.from_any(count)

    def test_repeatable_filler(self):
        world = self.make_world().worlds[1]
        item = world.create_item(world.get_filler_item_name())
        self.assertEqual(item.name, "Practice Token")
        self.assertFalse(item.advancement)
