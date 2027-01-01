"""Public YAML modes/defaults, hidden migration guards and unchanged wire contracts."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from Generate import read_weights_yamls, roll_settings
from Options import generate_yaml_templates, get_option_groups
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.options import PathUnlockMode
from worlds.rocksmith.client.client import validate_slot_data

ROOT = Path(__file__).resolve().parents[1]


class ConfigurationTests(unittest.TestCase):
    def test_minimal_defaults_and_effective_starting_count(self):
        world = setup_multiworld(RocksmithWorld, seed=12376).worlds[1]
        data = world.fill_slot_data()
        self.assertEqual((world.options.song_check_count.value, world.options.starting_song_count.value), (10, 2))
        self.assertEqual(world.options.path_unlock_mode.current_key, 'single_chart')
        self.assertEqual(data['allowed_paths'], ['lead'])
        self.assertEqual(data['tuning_filter'], 'standard_and_drop_only')
        self.assertEqual(data['accuracy_thresholds_bps'], [])
        self.assertFalse(data['goal_requires_all_accuracy_stars'])
        self.assertEqual(data['goal_song_count'], 10)
        self.assertEqual(data['schema_version'], 11)
        self.assertFalse(data['death_link'])
        self.assertNotIn('path_unlock_mode', data)
        capped = setup_multiworld(RocksmithWorld, seed=12376, options={'song_check_count': 1}).worlds[1]
        self.assertIn('1 starting (requested 2)', capped.configuration_summary())
        self.assertIn('stars disabled', capped.configuration_summary())

    def test_modes_keep_the_existing_wire_flags_and_item_budget(self):
        for mode, expected in (('single_chart', (False, False)), ('separate', (True, False)),
                               ('progressive', (True, True))):
            with self.subTest(mode=mode):
                world = setup_multiworld(RocksmithWorld, seed=12376, options={
                    'song_check_count': 40, 'starting_song_count': 3, 'accuracy_stars': 3,
                    'allowed_paths': ['lead', 'rhythm', 'bass'], 'path_unlock_mode': mode,
                }).worlds[1]
                data = world.fill_slot_data()
                self.assertEqual((data['path_unlocks'], data['progressive_path_unlocks']), expected)
                validate_slot_data(data)
                self.assertEqual(len(world.multiworld.itempool), 160)
                self.assertIn(f'mode {mode}', world.configuration_summary())
                self.assertIn('60%, 75%, 90%', world.configuration_summary())
        for value in (True, False, 'disabled', 'bad'):
            with self.subTest(value=value), self.assertRaises(Exception):
                PathUnlockMode.from_any(value)

    def test_obsolete_toggles_fail_even_when_false_or_mixed_with_new_mode(self):
        for key in ('path_unlocks', 'progressive_path_unlocks'):
            for value in (True, False):
                weights = {'name': 'Migration', 'game': 'Rocksmith 2014',
                           'Rocksmith 2014': {key: value, 'path_unlock_mode': 'progressive'}}
                original = deepcopy(weights)
                with self.subTest(key=key, value=value), self.assertRaises(Exception) as caught:
                    roll_settings(weights)
                self.assertIn('path_unlock_mode', str(caught.exception) + str(caught.exception.__cause__))
                self.assertEqual(weights, original)

    def test_basic_and_progressive_examples_generate_expected_configuration(self):
        for profile, songs, filler in ((ROOT / 'examples/Rocksmith.yaml', 10, 2),
                                       (ROOT / 'examples/progressive/Rocksmith.yaml', 40, 43)):
            with self.subTest(profile=profile):
                weights, = read_weights_yamls(str(profile))
                roll_settings(weights)
                world = setup_multiworld(RocksmithWorld, seed=12376,
                                         options=weights['Rocksmith 2014']).worlds[1]
                self.assertEqual(world.options.song_check_count.value, songs)
                self.assertEqual(sum(item.name == 'Practice Token' for item in world.multiworld.itempool), filler)

    def test_exported_template_groups_and_migration_guards(self):
        groups = get_option_groups(RocksmithWorld)
        self.assertTrue({'Songs and Goals', 'Paths and Arrangements', 'Accuracy Stars',
                         'Catalog Eligibility', 'Re-roll Economy'} <= groups.keys())
        keys = {key for group in groups.values() for key in group}
        self.assertIn('path_unlock_mode', keys)
        self.assertFalse({'path_unlocks', 'progressive_path_unlocks'} & keys)
        with TemporaryDirectory() as directory:
            generate_yaml_templates(directory)
            text = (Path(directory) / 'Rocksmith 2014.yaml').read_text(encoding='utf-8-sig')
            self.assertIn('path_unlock_mode:', text)
            self.assertNotIn('\n  path_unlocks:', text)
            self.assertNotIn('\n  progressive_path_unlocks:', text)
            self.assertIn('Songs and Goals', text)
