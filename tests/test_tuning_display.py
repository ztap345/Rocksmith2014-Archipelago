"""Arrangement tuning names and search without changing assignment/access policy."""
from copy import deepcopy
from dataclasses import replace
import unittest

from worlds.rocksmith.client.assignments import build_mapping
from worlds.rocksmith.client.client import RocksmithContext
from worlds.rocksmith.client.catalog import Catalog
from worlds.rocksmith.client.songs import song_rows, song_details, visible_rows
from worlds.rocksmith.client.tuning import tuning_name
from test_assignments import IDENTITY
from test_paths import path_catalog, path_world


class TuningNameTests(unittest.TestCase):
    def test_standard_drop_and_bass_active_strings(self):
        for vector, route, expected in (
                ([0]*6, 'Lead', 'E Standard'), ([-1]*6, 'Rhythm', 'Eb Standard'),
                ([-2]*6, 'Lead', 'D Standard'), ([-3]*6, 'Lead', 'C# Standard'),
                ([-2,0,0,0,0,0], 'Lead', 'Drop D'), ([-3,-1,-1,-1,-1,-1], 'Lead', 'Drop C#'),
                ([-4,-2,-2,-2,-2,-2], 'Lead', 'Drop C'),
                ([0,0,0,0,None,None], 'Bass', 'E Standard'),
                ([-2,0,0,0,12,-12], 'Bass', 'Drop D')):
            with self.subTest(vector=vector, route=route):
                self.assertEqual(tuning_name(vector, route), expected)

    def test_custom_octave_and_unknown_never_claim_standard(self):
        self.assertEqual(tuning_name([-2,0,0,0,-2,-2], 'Lead'), 'D A D G A D')
        self.assertEqual(tuning_name([-12]*6, 'Lead'), 'E Standard (-12 st)')
        for vector in (None, [0]*4, [0,0,None,0,0,0], [True]*6):
            with self.subTest(vector=vector):
                self.assertEqual(tuning_name(vector, 'Lead'), 'Unknown tuning')


class TuningSearchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        records = [record.to_dict() for record in path_catalog(1).records]
        for record in records:
            if record['arrangement_name'] == 'Lead' and record['represent'] == 0 and record['bonus'] == 0:
                record['tuning'] = [-3,-1,-1,-1,-1,-1]
            elif record['arrangement_name'] == 'Rhythm':
                record['tuning'] = [-1]*6
        self.catalog = Catalog.from_dict({'schema_version': 1, 'complete': True, 'arrangements': records})
        self.ctx = RocksmithContext(catalog=self.catalog)
        self.ctx.slot = 1
        self.ctx.slot_data = path_world(song_check_count=1, starting_song_count=1).fill_slot_data()
        self.ctx.mapping = build_mapping(self.catalog, self.ctx.slot_data, IDENTITY)
        self.ctx.mapping_confirmed = self.ctx.items_synced = True

    async def asyncTearDown(self):
        await self.ctx.shutdown()

    async def test_different_alternate_tunings_and_locked_paths_are_searchable(self):
        before = deepcopy((self.ctx.mapping, self.ctx.slot_data, self.ctx.checked_locations))
        row = song_rows(self.ctx)[0]
        self.assertEqual(dict(row.path_tunings)['Lead'], 'E Standard / Drop C#')
        self.assertEqual(dict(row.path_tunings)['Rhythm'], 'Eb Standard')
        self.assertIn('Rhythm: Locked', row.arrangement)
        for query in ('drop c#', 'DROP Db', 'drop c♯', 'E♭ standard', 'eb rhythm', 'Primus nonsense'):
            with self.subTest(query=query):
                expected = () if query == 'Primus nonsense' else (row,)
                self.assertEqual(visible_rows((row,), query=query), expected)
        self.assertIn('Alternate Lead · Drop C#', song_details(row))
        self.assertEqual(before, (self.ctx.mapping, self.ctx.slot_data, self.ctx.checked_locations))
        self.assertEqual(visible_rows((replace(row, access='Locked'),), query='drop db', access='Unlocked'), ())

    async def test_legacy_single_chart_uses_catalog_tuning_without_mutating_map(self):
        self.ctx.slot_data = path_world(song_check_count=1, starting_song_count=1,
                                       path_unlock_mode='single_chart', allowed_paths=['lead'], allow_alternates=False).fill_slot_data()
        self.ctx.mapping = build_mapping(self.catalog, self.ctx.slot_data, IDENTITY)
        self.assertIsNone(self.ctx.mapping['assignments'][0]['tuning'])
        before = deepcopy(self.ctx.mapping)
        row = song_rows(self.ctx)[0]
        self.assertIn('Primary Lead · E Standard', row.arrangement)
        self.assertEqual(visible_rows((row,), query='e standard'), (row,))
        self.ctx.catalog = None
        row = song_rows(self.ctx)[0]
        self.assertIn('Unknown tuning', row.arrangement)
        self.assertEqual(self.ctx.mapping, before)
