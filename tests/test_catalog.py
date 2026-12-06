import json
from pathlib import Path
from unittest import TestCase
from tempfile import TemporaryDirectory
import sys

if "worlds.rocksmith" in sys.modules:
    from worlds.rocksmith.client.catalog import Arrangement, Catalog, CatalogError, main, normalize_id
else:  # Also exercise the stdlib-only tool without loading an APWorld environment.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rocksmith"))
    from client.catalog import Arrangement, Catalog, CatalogError, main, normalize_id


LEAD = "B91F03722071A0312DFC118F9DDDF919"
ALTERNATE = "3EE855156A920C4848B3062D2EA4779B"


def record(**changes):
    value = {
        "persistent_id": LEAD, "archive": "dlc/song_p.psarc",
        "song_key": "Skid18an", "song_event": "Play_Skid18an",
        "title": "18 And Life", "artist": "Skid Row",
        "arrangement_name": "Lead", "arrangement_type": 0,
        "route_mask": 1, "path_lead": 1, "path_rhythm": 0, "path_bass": 0,
        "represent": 1, "bonus": 0, "shipping": True,
        "song_partition": 1, "arrangement_sort": 0, "song_length_s": 241.633,
    }
    value.update(changes)
    return value


def catalog(*rows, complete=True):
    return Catalog.from_dict({"schema_version": 1, "complete": complete, "arrangements": list(rows)})


class TestRocksmithCatalog(TestCase):
    def test_exact_normalized_id_and_identity(self):
        result = catalog(record()).resolve(LEAD.lower())
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.persistent_id, LEAD)
        self.assertEqual(result.matches[0].song_key, "Skid18an")
        self.assertEqual(result.matches[0].song_length_s, 241.633)

    def test_unknown_and_invalid_ids_never_fall_back_to_title(self):
        data = catalog(record())
        self.assertEqual(data.resolve("0" * 32).status, "unresolved")
        for key in ("18 And Life", " " + LEAD, LEAD + "\n", None, 123):
            with self.subTest(key=key):
                self.assertEqual(data.resolve(key).status, "invalid_id")
                self.assertIsNone(normalize_id(key))

    def test_duplicate_id_is_ambiguous_even_for_identical_metadata(self):
        data = catalog(record(), record(archive="dlc/another_p.psarc", persistent_id=LEAD.lower()))
        self.assertEqual(data.resolve(LEAD).status, "ambiguous")
        self.assertEqual(len(data.resolve(LEAD).matches), 2)
        self.assertEqual(data.summary()["playable_routes"], {})

    def test_routes_use_mask_instead_of_combo_name(self):
        lead = Arrangement.from_dict(record(arrangement_name="Combo", arrangement_type=2, song_partition=2))
        rhythm = Arrangement.from_dict(record(arrangement_name="Combo", arrangement_type=2,
                                              route_mask=2, path_lead=0, path_rhythm=1))
        self.assertEqual(lead.route, "Lead")
        self.assertEqual(rhythm.route, "Rhythm")

    def test_alternates_remain_distinct_and_numbering_is_not_invented(self):
        data = catalog(record(), record(persistent_id=ALTERNATE, represent=0, song_partition=2))
        self.assertEqual(data.resolve(LEAD).matches[0].variant, "primary")
        alternate = data.resolve(ALTERNATE).matches[0]
        self.assertEqual(alternate.variant, "alternate")
        self.assertIsNone(alternate.to_dict()["numbered_label"])
        self.assertEqual(data.summary()["distinct_ids"], 2)

    def test_bonus_and_represent_flags_both_preserved(self):
        value = Arrangement.from_dict(record(represent=0, bonus=1))
        self.assertEqual(value.variant, "bonus")
        self.assertEqual(value.to_dict()["represent"], 0)
        self.assertEqual(value.to_dict()["bonus"], 1)

    def test_unsupported_entries_are_retained_with_reasons(self):
        cases = (
            ({"arrangement_name": "Vocals", "route_mask": None}, "non_instrument"),
            ({"shipping": False}, "non_shipping"),
            ({"route_mask": 7, "path_rhythm": 1, "path_bass": 1}, "unknown_or_conflicting_route"),
            ({"route_mask": 1, "path_rhythm": 1}, "unknown_or_conflicting_route"),
            ({"artist": None}, "missing_song_metadata"),
        )
        for fields, reason in cases:
            with self.subTest(reason=reason):
                result = catalog(record(**fields)).resolve(LEAD)
                self.assertEqual(result.status, "unsupported")
                self.assertEqual(result.reason, reason)
                self.assertEqual(len(result.matches), 1)

    def test_missing_optional_fields_remain_unknown(self):
        value = record()
        for key in ("shipping", "represent", "bonus", "song_partition", "arrangement_sort", "song_length_s"):
            del value[key]
        result = catalog(value).resolve(LEAD)
        self.assertEqual(result.status, "resolved")
        self.assertIsNone(result.matches[0].shipping)
        self.assertIsNone(result.matches[0].song_length_s)
        self.assertEqual(result.matches[0].variant, "unknown")

    def test_incomplete_catalog_cannot_claim_unique_resolution(self):
        data = catalog(record(), complete=False)
        self.assertEqual(data.resolve(LEAD).status, "incomplete_catalog")
        self.assertEqual(data.resolve("0" * 32).status, "incomplete_catalog")
        self.assertEqual(data.summary()["playable_routes"], {})

    def test_validation_rejects_corrupt_values(self):
        for fields in ({"persistent_id": "bad"}, {"song_length_s": float("nan")},
                       {"song_length_s": float("inf")}, {"song_length_s": -1},
                       {"song_length_s": True}, {"shipping": 1}, {"route_mask": True},
                       {"song_length_s": 10 ** 1000},
                       {"path_lead": 2}, {"represent": "1"}, {"archive": ""}):
            with self.subTest(fields=fields), self.assertRaises(CatalogError):
                catalog(record(**fields))
        for data in ({}, {"schema_version": True}, {"schema_version": 2},
                     {"schema_version": 1, "complete": "true", "arrangements": []}):
            with self.subTest(data=data), self.assertRaises(CatalogError):
                Catalog.from_dict(data)

    def test_load_bom_unicode_and_cli_exit_codes(self):
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        with TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.json"
            path.write_text(json.dumps({"schema_version": 1, "complete": True,
                                       "arrangements": [record(artist="Björk")]}), encoding="utf-8-sig")
            self.assertEqual(Catalog.load(path).resolve(LEAD).matches[0].artist, "Björk")
            with redirect_stdout(StringIO()):
                self.assertEqual(main(["summary", str(path)]), 0)
                self.assertEqual(main(["resolve", str(path), LEAD]), 0)
                self.assertEqual(main(["resolve", str(path), "0" * 32]), 2)
            path.write_text("not json", encoding="utf-8")
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exit_result:
                main(["summary", str(path)])
            self.assertEqual(exit_result.exception.code, 2)
