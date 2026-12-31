"""Progressive item budgets, primary-set order, access and old-room compatibility."""
from itertools import combinations
import unittest

from BaseClasses import CollectionState, ItemClassification
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.client.assignments import build_mapping
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.client.path_assignments import path_presentation
from worlds.rocksmith.items import ITEM_NAME_TO_ID
from worlds.rocksmith.paths import PATH_ORDER, PATH_ITEM_IDS, unlocked_paths
from worlds.rocksmith.progression import SONG_UNLOCK_IDS, unlocked_locations
from worlds.rocksmith.progressive import PROGRESSIVE_ITEM_IDS, enabled, item_name, stage, stages
from legacy_fixture import pre_progressive_slot_data
from test_assignments import IDENTITY
from test_paths import path_catalog, path_world


def world(**options):
    return path_world(progressive_path_unlocks=True, **options)


class ProgressiveGenerationTests(unittest.TestCase):
    def test_budget_ids_and_required_copy_classification(self):
        value = world(song_check_count=40, starting_song_count=3)
        pool = value.multiworld.itempool
        self.assertEqual(len(pool), 160)
        self.assertEqual(sum(item.name == 'Practice Token' for item in pool), 43)
        progressive = [item for item in pool if item.code in PROGRESSIVE_ITEM_IDS.values()]
        self.assertEqual(len(progressive), 117)
        self.assertEqual(sum(item.advancement for item in progressive), 37)
        self.assertEqual(sum(item.classification == ItemClassification.useful for item in progressive), 80)
        self.assertFalse(any(item.code in {*SONG_UNLOCK_IDS.values(), *PATH_ITEM_IDS.values()} for item in pool))
        self.assertEqual(len(set(ITEM_NAME_TO_ID.values())), len(ITEM_NAME_TO_ID))

    def test_all_primary_sets_and_allowed_subsets_have_deterministic_stages(self):
        for count in range(1, 4):
            for allowed in combinations(PATH_ORDER, count):
                for primary_count in range(1, count + 1):
                    for primary in combinations(allowed, primary_count):
                        data = world(allowed_paths=list(allowed), starting_paths=list(primary)).fill_slot_data()
                        order = stages(data)
                        self.assertEqual(set(order[0]), set(primary))
                        self.assertEqual(order[1:], tuple((p,) for p in PATH_ORDER if p in allowed and p not in primary))
        data = world(starting_paths=['bass']).fill_slot_data()
        self.assertEqual(stages(data), (('bass',), ('lead',), ('rhythm',)))

    def test_starting_stage_counts_are_per_song_capped_and_do_not_accept_old_items(self):
        data = world(starting_song_count=1, starting_paths=['bass']).fill_slot_data()
        free = next(i for i,c in enumerate(data['checks'], 1) if c['required_item_id'] is None)
        locked = next(i for i,c in enumerate(data['checks'], 1) if c['required_item_id'] is not None)
        self.assertEqual(unlocked_paths(data, free, []), {'bass'})
        self.assertFalse(unlocked_paths(data, locked, []))
        wrong = [SONG_UNLOCK_IDS[locked], PATH_ITEM_IDS[locked, 'lead']]
        self.assertFalse(unlocked_paths(data, locked, wrong))
        self.assertNotIn(data['checks'][locked - 1]['location_id'], unlocked_locations(data, wrong))
        owned = [PROGRESSIVE_ITEM_IDS[locked]]
        self.assertEqual(unlocked_paths(data, locked, owned), {'bass'})
        self.assertEqual(unlocked_paths(data, locked, owned * 2), {'bass', 'lead'})
        self.assertEqual(unlocked_paths(data, locked, owned * 9), {'bass', 'lead', 'rhythm'})
        self.assertEqual(stage(data, locked, owned * 9), 3)
        self.assertEqual(unlocked_paths(data, free, owned * 9), {'bass'})

    def test_progression_rules_fill_and_accessibility(self):
        for primary in (['lead'], ['bass'], ['rhythm'], ['lead', 'bass']):
            mw = setup_multiworld(RocksmithWorld, seed=12374,
                options={'song_check_count': 4, 'starting_song_count': 1, 'accuracy_stars': 3,
                         'path_unlocks': True, 'progressive_path_unlocks': True, 'starting_paths': primary})
            value = mw.worlds[1]
            target = next(i for i in range(1, 5) if i not in value.starting_songs)
            state = CollectionState(mw)
            location = value.get_location(f'Song Check {target:02d}')
            self.assertFalse(location.can_reach(state))
            state.collect(value.create_item(item_name(target)), prevent_sweep=True)
            self.assertTrue(location.can_reach(state))
            distribute_items_restrictive(mw)
            self.assertFalse(mw.get_unfilled_locations())
            self.assertTrue(mw.can_beat_game())
            self.assertTrue(mw.fulfills_accessibility())

    def test_invalid_flags_budget_and_schema_eight_compatibility(self):
        for options in ({'path_unlocks': False}, {'accuracy_stars': 0},
                        {'starting_paths': ['bass'], 'allowed_paths': ['lead']}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                world(**options)
        data = world().fill_slot_data()
        for change in ({'progressive_path_unlocks': 1}, {'progressive_path_unlocks': None},
                       {'schema_version': 8}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_slot_data({**data, **change})
        old = pre_progressive_slot_data(data)
        validate_slot_data(old)
        self.assertFalse(enabled(old))
        locked = next(i for i,c in enumerate(old['checks'], 1) if c['required_item_id'] is not None)
        self.assertNotIn(old['checks'][locked - 1]['location_id'], unlocked_locations(old, [PROGRESSIVE_ITEM_IDS[locked]]))
        self.assertEqual(unlocked_paths(old, locked, [PATH_ITEM_IDS[locked, 'bass']]), {'lead', 'bass'})

    def test_missing_chart_remains_unavailable_at_its_fixed_stage(self):
        data = world(starting_paths=['bass']).fill_slot_data()
        catalog = path_catalog(missing=('lead',))
        mapping = build_mapping(catalog, data, IDENTITY)
        row = mapping['assignments'][0]
        summary, details = path_presentation(row, data, 1, {'bass', 'lead'}, True, catalog)
        self.assertIn('Lead: Unavailable', summary)
        self.assertIn('stage 2', details)
        self.assertEqual(stages(data), (('bass',), ('lead',), ('rhythm',)))
