"""Re-roll eligibility, package replacement and generated policy boundaries."""
from copy import deepcopy
import unittest
from types import SimpleNamespace

from worlds.rocksmith.client.assignments import AssignmentError, build_mapping, validate_mapping
from worlds.rocksmith.client.rerolls import replacement, package, RerollManager
from worlds.rocksmith.client.client import validate_slot_data
from test_assignments import IDENTITY
from test_paths import path_catalog, path_world


class RerollPolicyTests(unittest.TestCase):
    def test_configured_policy_validates_and_rejects_invalid_partial_discount(self):
        data = path_world(reroll_starting_points=0, reroll_points_per_check=0,
                          reroll_cost=0, reroll_partial_cost=0).fill_slot_data()
        validate_slot_data(data)
        for field, value in (('reroll_cost', True), ('reroll_partial_cost', -1),
                             ('reroll_points_per_check', 10001)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_slot_data({**data, field: value})
        with self.assertRaisesRegex(ValueError, 'cannot be lower'):
            path_world(reroll_cost=10, reroll_partial_cost=5)

    def test_replacement_excludes_assigned_packages_and_reuses_history_only_when_exhausted(self):
        catalog, data = path_catalog(5), path_world().fill_slot_data()
        original = build_mapping(catalog, data, IDENTITY)
        occupied = {package(row) for row in original['assignments']}
        first = replacement(catalog, data, IDENTITY, original, 1, set())
        self.assertNotIn(package(first), occupied)
        changed = deepcopy(original)
        changed['assignments'][0] = first
        second = replacement(catalog, data, IDENTITY, changed, 1, occupied)
        self.assertNotIn(package(second), occupied | {package(first)})
        changed['assignments'][0] = second
        third = replacement(catalog, data, IDENTITY, changed, 1, occupied | {package(first)})
        self.assertNotIn(package(third), {package(row) for row in changed['assignments']})
        changed['assignments'][0] = third
        validate_mapping(changed, data, IDENTITY)
        self.assertEqual(original['assignments'][1:], changed['assignments'][1:])
        with self.assertRaisesRegex(AssignmentError, 'No other eligible'):
            replacement(path_catalog(3), data, IDENTITY,
                        build_mapping(path_catalog(3), data, IDENTITY), 1, set())

    def test_single_chart_policy_still_replaces_whole_package(self):
        data = path_world(path_unlock_mode='single_chart', allowed_paths=['lead'], allow_alternates=True).fill_slot_data()
        catalog = path_catalog(8)
        mapping = build_mapping(catalog, data, IDENTITY)
        row = replacement(catalog, data, IDENTITY, mapping, 1, set())
        self.assertNotIn(package(row, catalog), {package(r, catalog) for r in mapping['assignments']})
        self.assertEqual(row['route'], 'Lead')

    def test_malformed_purchase_cannot_change_mapping_or_spend_points(self):
        catalog, data = path_catalog(5), path_world().fill_slot_data()
        mapping = build_mapping(catalog, data, IDENTITY)
        ctx = SimpleNamespace(slot_data=data, mapping=deepcopy(mapping), catalog=catalog, gameplay=None,
                              server_seed_name=IDENTITY[0], team=IDENTITY[1], slot=IDENTITY[2])
        manager = RerollManager(ctx)
        from worlds.rocksmith.client.assignments import digest
        valid = {'parent': digest(mapping), 'number': 1, 'cleared': [], 'earned': [], 'cost': 5,
                 'row': replacement(catalog, data, IDENTITY, mapping, 1, set())}
        for field, value in (('parent', 'stale'), ('number', True), ('cost', True),
                             ('cleared', [999]), ('earned', [999]), ('row', mapping['assignments'][0])):
            with self.subTest(field=field), self.assertRaises(AssignmentError):
                manager.apply({**valid, field: value})
            self.assertEqual(ctx.mapping, mapping)
            self.assertEqual(manager.spent, 0)
        manager.apply(valid)
        self.assertEqual(manager.balance, 0)
