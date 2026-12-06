from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import Utils
from worlds.rocksmith.client.catalog_storage import default_catalog_path, load_install_directory, save_install_directory, startup_catalog_path


class CatalogStorageTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.cache = self.root / "AP Cache" / "rocksmith" / "catalog.json"
        self.existing = self.root / "local-data" / "catalog.json"
        self.existing.parent.mkdir()
        self.existing.write_bytes(b"existing catalog is not moved or overwritten")

    def test_default_delegates_to_archipelago_game_specific_cache(self):
        with patch("worlds.rocksmith.client.catalog_storage.cache_path", return_value=str(self.cache)) as resolver:
            self.assertEqual(default_catalog_path(), self.cache)
        resolver.assert_called_once_with("rocksmith", "catalog.json")
        self.assertFalse(self.cache.parent.exists())

    def test_no_cache_means_no_automatic_load_or_migration(self):
        self.assertIsNone(startup_catalog_path(catalog_cache=self.cache))
        self.assertFalse(self.cache.parent.exists())
        self.assertEqual(self.existing.read_bytes(), b"existing catalog is not moved or overwritten")

    def test_existing_cache_selected_without_modifying_either_file(self):
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(b"cached catalog")
        self.assertEqual(startup_catalog_path(catalog_cache=self.cache), self.cache)
        self.assertEqual(self.cache.read_bytes(), b"cached catalog")
        self.assertEqual(self.existing.read_bytes(), b"existing catalog is not moved or overwritten")

    def test_explicit_path_wins_even_when_missing_or_invalid(self):
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(b"valid cache is irrelevant to an explicit override")
        for path in (self.existing, self.root / "does-not-exist.json"):
            with self.subTest(path=path):
                self.assertEqual(startup_catalog_path(path, catalog_cache=self.cache), path)
        self.assertEqual(self.existing.read_bytes(), b"existing catalog is not moved or overwritten")

    def test_install_directory_persists_across_settings_reload_without_touching_game(self):
        game = self.root / "Steam Library" / "Rocksmith2014"
        game.mkdir(parents=True)
        for name in ("Rocksmith2014.exe", "songs.psarc"):
            (game / name).write_bytes(b"unchanged game file")
        settings = self.root / "_persistent_storage.yaml"
        with patch("Utils.user_path", return_value=str(settings)), \
                patch.object(Utils.persistent_load, "storage", {}, create=True):
            self.assertEqual(load_install_directory(), "")
            self.assertFalse(settings.exists())
            self.assertEqual(save_install_directory(game), str(game.resolve()))
            Utils.persistent_load.storage = {}
            self.assertEqual(load_install_directory(), str(game.resolve()))
            self.assertEqual(Utils.persistent_load()["rocksmith"]["install_directory"], str(game.resolve()))
        for name in ("Rocksmith2014.exe", "songs.psarc"):
            self.assertEqual((game / name).read_bytes(), b"unchanged game file")

    def test_invalid_install_selection_does_not_overwrite_saved_preference(self):
        with patch("worlds.rocksmith.client.catalog_storage.persistent_store") as store:
            self.assertIsNone(save_install_directory(self.root))
            (self.root / "Rocksmith2014.exe").touch()
            self.assertIsNone(save_install_directory(self.root))
        store.assert_not_called()

    def test_missing_or_invalid_install_preference_is_empty(self):
        for settings in ({}, {"rocksmith": []}, {"rocksmith": {"install_directory": 42}}):
            with self.subTest(settings=settings), patch("worlds.rocksmith.client.catalog_storage.persistent_load", return_value=settings):
                self.assertEqual(load_install_directory(), "")

    def test_unavailable_saved_folder_is_restored_without_discovery(self):
        saved = str(self.root / "disconnected-drive")
        with patch("worlds.rocksmith.client.catalog_storage.persistent_load", return_value={"rocksmith": {"install_directory": saved}}):
            self.assertEqual(load_install_directory(), saved)
