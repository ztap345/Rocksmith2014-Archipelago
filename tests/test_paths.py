"""Path items, package grouping, alternate access and immutable chart assignments."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from BaseClasses import ItemClassification
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.client.assignments import build_mapping, validate_mapping, local_issues
from worlds.rocksmith.client.catalog import Catalog
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.client.path_assignments import available_charts, path_presentation
from worlds.rocksmith.client.gameplay import AttemptGate, GameplayStore
from worlds.rocksmith.paths import PATH_ORDER, PATH_ITEM_IDS, path_item_name, unlocked_paths
from worlds.rocksmith.progression import unlocked_locations
from legacy_fixture import pre_path_slot_data
from test_catalog import record
from test_gameplay import hello, snapshot, result, SCOPE
from test_accuracy import accuracy_data
from test_assignments import IDENTITY


def path_catalog(count=3, missing=()):
    rows = []
    for song in range(1, count + 1):
        for path_index, path in enumerate(PATH_ORDER):
            if path in missing:
                continue
            flags = {'lead': (1, 1, 0, 0), 'rhythm': (2, 0, 1, 0), 'bass': (4, 0, 0, 1)}[path]
            for variant in range(4):
                rows.append(record(persistent_id=f'{song * 100 + path_index * 10 + variant:032X}',
                                   archive=f'dlc/song{song}.psarc', song_key=f'Song{song}',
                                   title=f'Song {song}', arrangement_name=path.title(),
                                   route_mask=flags[0], path_lead=flags[1], path_rhythm=flags[2], path_bass=flags[3],
                                   represent=None if variant == 3 else int(variant == 0),
                                   bonus=None if variant == 3 else int(variant == 2), tuning=[0] * 6,
                                   song_length_s=20 + 20 * variant))
    return Catalog.from_dict({'schema_version': 1, 'complete': True, 'arrangements': rows})


def path_world(**options):
    return setup_multiworld(RocksmithWorld, seed=12367,
                            options={'song_check_count': 3, 'accuracy_stars': 3,
                                     'path_unlock_mode': 'separate', 'allowed_paths': list(PATH_ORDER),
                                     'tuning_filter': 'all', **options}).worlds[1]


class PathGenerationTests(unittest.TestCase):
    def test_item_budget_balance_and_classification(self):
        world = path_world(song_check_count=40, starting_song_count=3)
        pool = world.multiworld.itempool
        self.assertEqual(len(pool), 160)
        self.assertEqual(sum(item.name == 'Practice Token' for item in pool), 43)
        paths = [item for item in pool if item.name in {path_item_name(s, p) for s, p in PATH_ITEM_IDS}]
        self.assertEqual(len(paths), 80)
        self.assertTrue(all(item.classification == ItemClassification.useful for item in paths))
        self.assertEqual(len(set(PATH_ITEM_IDS.values())), 3000)
        self.assertEqual(len(world.multiworld.get_locations()), 161)

    def test_insufficient_budget_and_invalid_starting_paths_fail_early(self):
        for options in ({'accuracy_stars': 0}, {'accuracy_stars': 1},
                        {'starting_paths': ['bass'], 'allowed_paths': ['lead']}, {'starting_paths': []}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                path_world(**options)
        # No new paths means no extra slots are needed, even with accuracy disabled.
        world = path_world(accuracy_stars=0, starting_paths=['lead', 'rhythm', 'bass'])
        self.assertEqual(len(world.multiworld.itempool), 3)
        for starting in (['lead'], ['lead', 'rhythm']):
            validate_slot_data(path_world(starting_paths=starting).fill_slot_data())

    def test_path_items_do_not_unlock_songs_or_other_paths(self):
        data = path_world(starting_song_count=1).fill_slot_data()
        song = next(i for i, check in enumerate(data['checks'], 1) if check['required_item_id'])
        owned = [PATH_ITEM_IDS[song, 'rhythm']] * 2
        self.assertNotIn(data['checks'][song - 1]['location_id'], unlocked_locations(data, owned))
        self.assertEqual(unlocked_paths(data, song, owned), {'lead', 'rhythm'})
        other = song % 3 + 1
        self.assertEqual(unlocked_paths(data, other, owned), {'lead'})

    def test_malformed_wire_options_and_old_schema_are_rejected(self):
        data = path_world().fill_slot_data()
        for change in ({'path_unlocks': 1}, {'allow_alternates': 1}, {'allow_alternates': None},
                       {'starting_paths': []}, {'starting_paths': ['lead', 'lead']},
                       {'starting_paths': [True]}, {'starting_paths': ['wrong']},
                       {'allowed_variants': ['primary']}, {'accuracy_thresholds_bps': []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_slot_data({**data, **change})
        with self.assertRaises(ValueError):
            validate_slot_data({**data, 'schema_version': 6})
        old = pre_path_slot_data(path_world(path_unlock_mode='single_chart').fill_slot_data())
        self.assertEqual(validate_slot_data(old), old)

    def test_fill_with_path_items_and_shared_star_goals(self):
        for seed in (0, 1, 12367):
            mw = setup_multiworld([RocksmithWorld, RocksmithWorld], seed=seed,
                                  options=[{'song_check_count': 4, 'accuracy_stars': 3, 'path_unlock_mode': 'separate',
                                            'allowed_paths': list(PATH_ORDER),
                                            'goal_requires_all_accuracy_stars': True},
                                           {'song_check_count': 3, 'accuracy_stars': 1, 'path_unlock_mode': 'separate',
                                            'allowed_paths': list(PATH_ORDER),
                                            'starting_paths': ['lead', 'rhythm']}])
            distribute_items_restrictive(mw)
            self.assertFalse(mw.get_unfilled_locations())
            self.assertTrue(mw.can_beat_game())
            self.assertTrue(mw.fulfills_accessibility())


class PathAssignmentTests(unittest.TestCase):
    def test_grouping_is_deterministic_and_alternates_share_paths(self):
        data = path_world().fill_slot_data()
        catalog = path_catalog()
        mapping = build_mapping(catalog, data, IDENTITY)
        self.assertEqual(mapping, build_mapping(Catalog(tuple(reversed(catalog.records)), True), data, IDENTITY))
        self.assertEqual(len(mapping['assignments']), 3)
        self.assertEqual(len({r['archive'] for r in mapping['assignments']}), 3)
        self.assertEqual(local_issues(mapping, catalog), {})
        self.assertTrue(all(len(r['charts']) == 6 for r in mapping['assignments']))
        primary_only = build_mapping(catalog, {**data, 'allow_alternates': False}, IDENTITY)
        self.assertTrue(all(len(r['charts']) == 3 for r in primary_only['assignments']))
        self.assertEqual([r['archive'] for r in mapping['assignments']], [r['archive'] for r in primary_only['assignments']])

    def test_package_identity_prevents_cross_version_merges(self):
        rows = [r.to_dict() for r in path_catalog().records]
        for row in rows:
            row['song_key'] = 'ReusedKey'
        mapping = build_mapping(Catalog.from_dict({'schema_version': 1, 'complete': True, 'arrangements': rows}),
                                path_world().fill_slot_data(), IDENTITY)
        self.assertEqual(len({r['archive'] for r in mapping['assignments']}), 3)
        self.assertTrue(all(len(r['charts']) == 6 for r in mapping['assignments']))

    def test_missing_paths_are_visible_and_never_fabricated(self):
        catalog = path_catalog(missing=('rhythm',))
        data = path_world().fill_slot_data()
        mapping = build_mapping(catalog, data, IDENTITY)
        row = mapping['assignments'][0]
        summary, detail = path_presentation(row, data, 1, {'lead', 'rhythm'}, True, catalog)
        self.assertIn('Rhythm: Unavailable', summary)
        self.assertIn('Song 01 Rhythm Unlock', detail)
        self.assertTrue(all(c['route'] != 'Rhythm' for c in row['charts']))
        self.assertEqual(local_issues(mapping, catalog), {})

    def test_tuning_exclusions_and_unavailable_library_do_not_reroll(self):
        catalog = path_catalog()
        data = path_world(tuning_filter='standard_only').fill_slot_data()
        mapping = build_mapping(catalog, data, IDENTITY)
        row = mapping['assignments'][0]
        alternate = next(c for c in row['charts'] if c['route'] == 'Lead' and c['variant'] == 'alternate')
        excluded = {**data, 'excluded_arrangement_ids': [alternate['persistent_id']]}
        filtered = build_mapping(catalog, excluded, IDENTITY)
        self.assertNotIn(alternate['persistent_id'], {c['persistent_id'] for r in filtered['assignments'] for c in r['charts']})
        changed = [r.to_dict() for r in catalog.records]
        for record_row in changed:
            if record_row['persistent_id'] == alternate['persistent_id']:
                record_row['tuning'] = [-2, 0, 0, 0, 0, 0]
        changed = Catalog.from_dict({'schema_version': 1, 'complete': True, 'arrangements': changed})
        self.assertNotIn(alternate['persistent_id'], {c['persistent_id'] for c in available_charts(row, changed)})
        self.assertEqual(validate_mapping(mapping, data, IDENTITY), mapping)

    def test_corrupt_path_mapping_is_rejected(self):
        data = path_world().fill_slot_data()
        mapping = build_mapping(path_catalog(), data, IDENTITY)
        for change in ('duplicate', 'exclude', 'route', 'variant', 'tuning', 'anchor', 'injected_location', 'starting', 'archive'):
            bad = deepcopy(mapping)
            row = bad['assignments'][0]
            if change == 'duplicate': row['charts'].append(row['charts'][0])
            elif change == 'exclude': row['charts'][0]['persistent_id'] = 'invalid'
            elif change == 'route': row['charts'][0]['route'] = 'Vocals'
            elif change == 'variant': row['charts'][0]['variant'] = 'bonus'
            elif change == 'tuning': row['charts'][0]['tuning'] = [True] * 6
            elif change == 'anchor': row['charts'] = row['charts'][1:]
            elif change == 'injected_location': row['charts'][0]['location_id'] = 123
            elif change == 'starting': bad['starting_paths'] = ['bass']
            elif change == 'archive': row['archive'] = ''
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_mapping(bad, data, IDENTITY)


class PathAttemptTests(unittest.TestCase):
    def test_unlock_at_boundary_cannot_retroactively_arm_another_chart_on_same_song(self):
        lead = {'location_id': 101, 'persistent_id': '1' * 32, 'song_length_s': 2}
        rhythm = {**lead, 'persistent_id': '2' * 32}
        with TemporaryDirectory() as directory:
            store = GameplayStore(Path(directory) / 'attempts.sqlite3')
            try:
                allowed = [lead]
                gate = AttemptGate(store, lambda: (SCOPE, allowed))
                gate.observe(hello())
                gate.observe(snapshot())
                allowed = [lead, rhythm]
                gate.observe(snapshot(1, 1000, pid=rhythm['persistent_id'], open=True))
                self.assertIsNone(gate.observe(result(pid=rhythm['persistent_id'], active_ms=1500))[1])
            finally:
                store.close()

    def test_each_chart_uses_its_own_duration_and_shares_awards(self):
        lead = {'location_id': 101, 'persistent_id': '1' * 32, 'song_length_s': 2,
                'accuracy_stars': [{'location_id': 1001, 'threshold_bps': 9000}]}
        rhythm = {**lead, 'persistent_id': '2' * 32, 'song_length_s': 6}
        with TemporaryDirectory() as directory:
            store = GameplayStore(Path(directory) / 'attempts.sqlite3')
            try:
                gate = AttemptGate(store, lambda: (SCOPE, [lead, rhythm]))
                gate.observe(hello())
                gate.observe(snapshot())
                gate.observe(snapshot(1, 1000, pid=rhythm['persistent_id'], open=True))
                self.assertIsNone(gate.observe(result(1, 1, rhythm['persistent_id'], active_ms=2000,
                                                      **accuracy_data(95)))[1])
                gate.observe(snapshot(1, 4000))
                gate.observe(snapshot(2, 5000, pid=rhythm['persistent_id'], open=True))
                gate.observe(result(2, 2, rhythm['persistent_id'], active_ms=4000,
                                    captured_elapsed_ms=10000, **accuracy_data(75)))
                self.assertEqual(store.checks(SCOPE), {101})
                gate.observe(snapshot(2, 11000))
                gate.observe(snapshot(3, 12000, pid=lead['persistent_id'], open=True))
                gate.observe(result(3, 3, lead['persistent_id'], active_ms=1500,
                                    captured_elapsed_ms=15000, **accuracy_data(95)))
                self.assertEqual(store.checks(SCOPE), {101, 1001})
                self.assertEqual(store.result_checks('native-a', 3), {1001})
            finally:
                store.close()
