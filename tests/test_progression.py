"""Song-specific access, fixed goal sets and legacy-room compatibility."""
import copy
import unittest

from BaseClasses import CollectionState
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.progression import (
    ENCORE_LOCATION_NAME, LEGACY_UNLOCK_ID, SONG_UNLOCK_IDS, unlocked_locations,
)


class ProgressionTests(unittest.TestCase):
    def world(self, **options):
        return setup_multiworld(RocksmithWorld, seed=12358,
                                options={'song_check_count': 6, **options}).worlds[1]

    def test_specific_key_duplicate_and_legacy_items(self):
        data = self.world().fill_slot_data()
        starts = unlocked_locations(data, [])
        locked = [check for check in data['checks'] if check['location_id'] not in starts]
        target = locked[-1]
        keys = [LEGACY_UNLOCK_ID, target['required_item_id'], target['required_item_id']]
        self.assertEqual(unlocked_locations(data, keys), starts | {target['location_id']})
        self.assertEqual(len(starts), 2)

    def test_start_count_clamps_to_available_songs(self):
        world = self.world(song_check_count=1, starting_song_count=50)
        self.assertEqual(len(unlocked_locations(world.fill_slot_data(), [])), 1)
        self.assertEqual([item.name for item in world.multiworld.itempool], ['Practice Token'])

    def test_random_subset_is_fixed_and_only_required_keys_gate_encore(self):
        world = self.world(goal='random_subset', goal_song_count=2, starting_song_count=1)
        data = world.fill_slot_data()
        self.assertEqual(data, self.world(goal='random_subset', goal_song_count=2,
                                          starting_song_count=1).fill_slot_data())
        self.assertEqual(data, world.fill_slot_data())
        self.assertEqual(len(data['goal_locations']), 2)
        state = CollectionState(world.multiworld)
        for check in data['checks']:
            if check['location_id'] in data['goal_locations'] and check['required_item_id']:
                index = check['location_id'] - 0x52530100
                state.collect(world.create_item(f'Song {index:02d} Unlock'), prevent_sweep=True)
        self.assertTrue(world.get_location(ENCORE_LOCATION_NAME).can_reach(state))
        self.assertFalse(world.multiworld.has_beaten_game(state))

    def test_subset_bounds_and_fill(self):
        with self.assertRaisesRegex(ValueError, 'cannot exceed'):
            self.world(goal='random_subset', goal_song_count=7)
        for seed in range(8):
            mw = setup_multiworld([RocksmithWorld, RocksmithWorld], seed=seed,
                                  options=[{'song_check_count': 6, 'starting_song_count': 1,
                                            'goal': 'random_subset', 'goal_song_count': 2},
                                           {'song_check_count': 3, 'starting_song_count': 3}])
            distribute_items_restrictive(mw)
            self.assertTrue(mw.can_beat_game())
            self.assertTrue(mw.fulfills_accessibility())

    def test_invalid_progression_cannot_be_silently_ignored(self):
        original = self.world().fill_slot_data()
        validate_slot_data(original)
        mutations = [lambda d: d.update(goal_mode='any_songs'),
                     lambda d: d.update(goal_locations=[]),
                     lambda d: d.update(goal_locations=[True]),
                     lambda d: d.update(goal_locations=[123]),
                     lambda d: d.update(goal_locations=d['goal_locations'][:1]),
                     lambda d: d.update(goal_locations=d['goal_locations'] * 2),
                     lambda d: d.update(goal_location_id=True),
                     lambda d: d['checks'][0].pop('required_item_id'),
                     lambda d: d['checks'][0].update(required_item_id=SONG_UNLOCK_IDS[2]),
                     lambda d: [c.update(required_item_id=SONG_UNLOCK_IDS[i])
                                for i, c in enumerate(d['checks'], 1)]]
        for mutation in mutations:
            data = copy.deepcopy(original)
            mutation(data)
            with self.subTest(data=data), self.assertRaises(ValueError):
                validate_slot_data(data)
