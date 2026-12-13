"""Count-based goals, star requirements and compatibility with existing room schemas."""
import unittest

from BaseClasses import CollectionState
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.accuracy import star_checks, star_name
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.options import RocksmithOptions
from worlds.rocksmith.progression import goal_checks
from legacy_fixture import pre_path_slot_data


def old_goal_data(data, schema=5):
    data = pre_path_slot_data(data)
    if schema == 6:
        return data
    data['schema_version'] = schema
    data.pop('goal_song_count')
    data.pop('goal_requires_all_accuracy_stars')
    data['goal_mode'] = ('all_songs' if len(data['goal_locations']) == len(data['checks'])
                         else 'random_subset')
    if schema == 4:
        data.pop('accuracy_thresholds_bps')
    return data


class GoalConfigurationTests(unittest.TestCase):
    def world(self, **options):
        return setup_multiworld(RocksmithWorld, seed=12365,
                                options={'song_check_count': 4, **options}).worlds[1]

    def test_default_zero_and_equal_count_mean_all(self):
        self.assertNotIn('goal', RocksmithOptions.type_hints)
        for count in (1, 4, 50):
            default = self.world(song_check_count=count).fill_slot_data()
            explicit = self.world(song_check_count=count, goal_song_count=count).fill_slot_data()
            self.assertEqual(default, explicit)
            self.assertEqual(default['goal_song_count'], count)
            self.assertEqual(len(default['goal_locations']), count)
            self.assertNotIn('goal_mode', default)
            self.assertFalse(default['goal_requires_all_accuracy_stars'])

    def test_goal_requirements_include_every_star_only_on_target_songs(self):
        for stars in (0, 1, 5):
            for enabled in (False, True):
                world = self.world(goal_song_count=2, accuracy_stars=stars,
                                   goal_requires_all_accuracy_stars=enabled)
                data = validate_slot_data(world.fill_slot_data())
                expected = set(data['goal_locations'])
                if enabled:
                    for index, check in enumerate(data['checks'], 1):
                        if check['location_id'] in expected:
                            expected.update(star['location_id'] for star in star_checks(data, index))
                self.assertEqual(goal_checks(data), expected)
                self.assertEqual(len(expected), 2 * (1 + (stars if enabled else 0)))
                optional = next(c['location_id'] for c in data['checks'] if c['location_id'] not in expected)
                self.assertFalse(goal_checks(data, optional))

    def test_encore_rule_references_required_stars(self):
        world = self.world(goal_song_count=1, accuracy_stars=3,
                           goal_requires_all_accuracy_stars=True, starting_song_count=4)
        index = world.goal_songs[0]
        state = CollectionState(world.multiworld)
        self.assertTrue(world.get_location('Encore').can_reach(state))
        # All stars share song access today, but Encore must reference each one for future rules.
        world.get_location(star_name(index, 2)).access_rule = lambda _: False
        self.assertFalse(world.get_location('Encore').can_reach(CollectionState(world.multiworld)))

    def test_legacy_goals_remain_completion_only(self):
        for schema in (4, 5):
            for count in (2, 4):
                data = old_goal_data(self.world(goal_song_count=count, accuracy_stars=3,
                                     goal_requires_all_accuracy_stars=True).fill_slot_data(), schema)
                self.assertEqual(validate_slot_data(data), data)
                self.assertEqual(goal_checks(data), set(data['goal_locations']))
                if schema == 4:
                    self.assertFalse(star_checks(data, 1))
                    # Keep every other field valid so rejection proves the accuracy-schema guard.
                    with self.assertRaisesRegex(ValueError, 'Accuracy stars require slot-data schema 5'):
                        validate_slot_data({**data, 'accuracy_thresholds_bps': [6000, 7500, 9000]})

    def test_invalid_goal_wire_data_fails_closed(self):
        data = self.world(accuracy_stars=3, goal_requires_all_accuracy_stars=True).fill_slot_data()
        for change in ({'goal_song_count': True}, {'goal_song_count': 0}, {'goal_song_count': 3},
                       {'goal_song_count': 51}, {'goal_song_count': None}, {'goal_mode': 'all_songs'},
                       {'goal_requires_all_accuracy_stars': 1}, {'goal_requires_all_accuracy_stars': None}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_slot_data({**data, **change})
        for field in ('goal_song_count', 'goal_requires_all_accuracy_stars'):
            missing = dict(data)
            missing.pop(field)
            with self.assertRaises(ValueError):
                validate_slot_data(missing)
        for schema in (4, 5):
            with self.assertRaises(ValueError):
                validate_slot_data({**data, 'schema_version': schema})

    def test_fill_and_accessibility_with_star_goals(self):
        for seed in range(5):
            mw = setup_multiworld([RocksmithWorld, RocksmithWorld], seed=seed,
                                  options=[{'song_check_count': 4, 'goal_song_count': 2,
                                            'accuracy_stars': 5, 'goal_requires_all_accuracy_stars': True},
                                           {'song_check_count': 3, 'goal_song_count': 3,
                                            'accuracy_stars': 0, 'goal_requires_all_accuracy_stars': True}])
            distribute_items_restrictive(mw)
            self.assertTrue(mw.can_beat_game())
            self.assertTrue(mw.fulfills_accessibility())
