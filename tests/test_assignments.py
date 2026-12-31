from copy import deepcopy
import unittest

from worlds.rocksmith.client.assignments import AssignmentError, build_mapping, digest, local_issues, storage_key, validate_mapping
from worlds.rocksmith.client.catalog import Catalog
from test_catalog import record

IDENTITY = ("test-seed", 0, 1)


def assignment_data(count=10):
    return {
        "schema_version": 1, "assignment_seed": "a" * 32,
        "excluded_song_keys": [], "excluded_arrangement_ids": [],
        "checks": [{"name": f"Song Check {index:02d}", "location_id": 0x52530100 + index,
                    "required_song_unlocks": index - 1, "type": "completion"} for index in range(1, count + 1)],
        "goal_location_id": 0x52530100 + count, "rr_invalidates_attempt": True,
    }


def make_catalog(count=20, offset=1):
    return Catalog.from_dict({"schema_version": 1, "complete": True, "arrangements": [
        record(persistent_id=f"{index:032X}", song_key=f"Song{index:02d}", title=f"Local Song {index}",
               artist="Test Artist", tuning=[0] * 6) for index in range(offset, offset + count)]})


def catalog_dict(catalog):
    return {"schema_version": 1, "complete": catalog.complete,
            "arrangements": [row.to_dict() for row in catalog.records]}


class AssignmentTests(unittest.TestCase):
    def test_deterministic_unique_mapping_is_independent_of_archive_order(self):
        catalog = make_catalog()
        first = build_mapping(catalog, assignment_data(), IDENTITY)
        second = build_mapping(Catalog(tuple(reversed(catalog.records)), True), assignment_data(), IDENTITY)
        self.assertEqual(first, second)
        self.assertEqual(len(first["assignments"]), 10)
        self.assertEqual(len({row["persistent_id"] for row in first["assignments"]}), 10)
        self.assertEqual([row["location_id"] for row in first["assignments"]],
                         [check["location_id"] for check in assignment_data()["checks"]])
        changed = build_mapping(catalog, {**assignment_data(), "assignment_seed": "b" * 32}, IDENTITY)
        self.assertNotEqual(first["assignments"], changed["assignments"])

    def test_song_and_arrangement_exclusions_are_both_applied(self):
        data = assignment_data()
        data["excluded_song_keys"] = ["Song01", "Song02"]
        data["excluded_arrangement_ids"] = [f"{3:032x}"]
        mapping = build_mapping(make_catalog(), data, IDENTITY)
        self.assertFalse({row["song_key"] for row in mapping["assignments"]} & {"Song01", "Song02"})
        self.assertNotIn(f"{3:032X}", {row["persistent_id"] for row in mapping["assignments"]})

    def test_insufficient_or_incomplete_catalog_cannot_produce_partial_mapping(self):
        for catalog in (make_catalog(2), Catalog(make_catalog().records, False)):
            with self.subTest(complete=catalog.complete), self.assertRaises(AssignmentError):
                build_mapping(catalog, assignment_data(), IDENTITY)

    def test_ambiguous_ids_require_repair_or_exclusion(self):
        original = make_catalog()
        ambiguous = Catalog(original.records + (original.records[0],), True)
        with self.assertRaisesRegex(AssignmentError, "ambiguous"):
            build_mapping(ambiguous, assignment_data(), IDENTITY)
        data = assignment_data()
        data["excluded_arrangement_ids"] = [original.records[0].persistent_id]
        self.assertEqual(len(build_mapping(ambiguous, data, IDENTITY)["assignments"]), 10)

    def test_unsupported_entries_are_not_selected(self):
        data = catalog_dict(make_catalog())
        data["arrangements"].append(record(persistent_id="F" * 32, arrangement_name="Vocals"))
        mapping = build_mapping(Catalog.from_dict(data), assignment_data(), IDENTITY)
        self.assertNotIn("F" * 32, {row["persistent_id"] for row in mapping["assignments"]})

    def test_storage_namespace_is_seed_team_and_slot_specific(self):
        keys = {storage_key(identity) for identity in (IDENTITY, ("other", 0, 1), ("test-seed", 1, 1), ("test-seed", 0, 2))}
        self.assertEqual(len(keys), 4)
        for identity in ((None, 0, 1), ("seed", True, 1), ("seed", 0, False)):
            with self.assertRaises(AssignmentError):
                storage_key(identity)

    def test_stored_mapping_validation_rejects_identity_config_and_content_changes(self):
        data = assignment_data()
        original = build_mapping(make_catalog(), data, IDENTITY)
        cases = []
        for field, value in (("schema_version", True), ("schema_version", 2), ("algorithm", "other"),
                             ("slot_data_sha256", "bad"), ("assignments", []),
                             ("identity", {"seed_name": "other", "team": 0, "slot": 1})):
            cases.append({**original, field: value})
        for field, value in (("location_id", True), ("persistent_id", "bad"), ("song_key", ""),
                             ("route", "Vocals"), ("variant", "invented")):
            changed = deepcopy(original)
            changed["assignments"][0][field] = value
            cases.append(changed)
        repeated = deepcopy(original)
        repeated["assignments"][1]["persistent_id"] = repeated["assignments"][0]["persistent_id"]
        cases.append(repeated)
        for value in cases:
            with self.subTest(value=value), self.assertRaises(AssignmentError):
                validate_mapping(value, data, IDENTITY)

    def test_changed_or_missing_library_does_not_reassign_stored_checks(self):
        data = assignment_data()
        original = build_mapping(make_catalog(), data, IDENTITY)
        fingerprint = digest(original)
        self.assertEqual(len(local_issues(original, None)), 10)
        self.assertEqual(len(local_issues(original, make_catalog(offset=100))), 10)
        expanded = Catalog(make_catalog().records + make_catalog(offset=100).records, True)
        self.assertEqual(local_issues(original, expanded), {})
        self.assertEqual(digest(validate_mapping(original, data, IDENTITY)), fingerprint)

    def test_mapping_respects_minimum_and_maximum_check_counts(self):
        for count in (1, 50):
            with self.subTest(count=count):
                mapping = build_mapping(make_catalog(50), assignment_data(count), IDENTITY)
                self.assertEqual(len(mapping["assignments"]), count)
