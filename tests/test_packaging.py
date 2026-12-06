import contextlib
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import worlds
from worlds.LauncherComponents import Type, components
from worlds.rocksmith import components as rocksmith_components
from worlds.rocksmith.client.launcher import launch_client, parse_args
from worlds.rocksmith.client.gameplay import GameplayRuntime
from worlds.rocksmith.client.catalog_storage import default_gameplay_path

from dev import build_archive


class LauncherTests(unittest.TestCase):
    def test_one_standard_uri_capable_client_component(self):
        registered = [entry for entry in components if entry.display_name == "Rocksmith 2014 Client"]
        self.assertEqual(len(registered), 1)
        self.assertEqual(registered[0].type, Type.CLIENT)
        self.assertEqual(registered[0].game_name, "Rocksmith 2014")
        self.assertTrue(registered[0].supports_uri)

    def test_component_uses_archipelago_launch_helper(self):
        with patch("worlds.rocksmith.components.launch") as start:
            rocksmith_components.launch_client("--no-telemetry")
        start.assert_called_once_with(launch_client, name="Rocksmith 2014 Client", args=("--no-telemetry",))

    def test_default_arguments_keep_standard_prompts_and_managed_storage(self):
        args = parse_args([])
        self.assertIsNone(args.slot)
        self.assertIsNone(args.password)
        self.assertIsNone(args.connect)
        self.assertIsNone(args.gameplay_store)
        self.assertEqual(args.telemetry_port, 53513)

    def test_uri_decodes_credentials_and_keeps_them_out_of_address(self):
        args = parse_args(["archipelago://Rocksmith%20Player:example%40password@localhost:38281"])
        self.assertEqual(args.slot, "Rocksmith Player")
        self.assertEqual(args.password, "example@password")
        self.assertEqual(args.connect, "ws://localhost:38281")

    def test_launch_preserves_explicit_catalog_store_and_custom_port(self):
        with patch("worlds.rocksmith.client.client.launch") as run:
            launch_client("--catalog", "chosen.json", "--gameplay-store", "ledger.sqlite3",
                          "--telemetry-port", "53514", "--no-telemetry", "--slot", "Player")
        args = run.call_args.args[0]
        self.assertEqual(args.catalog, Path("chosen.json"))
        self.assertEqual(args.gameplay_store, Path("ledger.sqlite3"))
        self.assertEqual(args.telemetry_port, 53514)
        self.assertTrue(args.no_telemetry)
        self.assertEqual(args.slot, "Player")

    def test_invalid_port_is_rejected_before_client_start(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parse_args(["--telemetry-port", "65536"])

    def test_gameplay_default_is_persistent_not_cache_or_apworld(self):
        with TemporaryDirectory() as directory:
            data = Path(directory) / "AP Data"
            with patch("worlds.rocksmith.client.catalog_storage.user_data_dir", return_value=str(data)):
                path = default_gameplay_path()
            self.assertTrue(path.is_relative_to(data))
            self.assertFalse(path.exists())
            with patch("worlds.rocksmith.client.gameplay.default_gameplay_path", return_value=path):
                runtime = GameplayRuntime(None)
            try:
                runtime.store.record_result({"session_id": "packaging-test", "event_id": 1})
            finally:
                runtime.store.close()
            with patch("worlds.rocksmith.client.gameplay.default_gameplay_path", return_value=path):
                restored = GameplayRuntime(None)
            try:
                self.assertEqual(restored.store.connection.execute("SELECT COUNT(*) FROM results").fetchone()[0], 1)
            finally:
                restored.store.close()


class ArchiveTests(unittest.TestCase):
    def test_archive_contains_client_and_resource_without_local_data(self):
        with TemporaryDirectory() as directory:
            archive = Path(directory) / "rocksmith.apworld"
            build_archive(archive)
            with zipfile.ZipFile(archive) as package:
                names = set(package.namelist())
            self.assertIn("rocksmith/components.py", names)
            self.assertIn("rocksmith/client/client.py", names)
            self.assertIn("rocksmith/client/launcher.py", names)
            self.assertIn("rocksmith/client/scanner_vendor/manifest.json", names)
            self.assertTrue(any(name.endswith(".whl") for name in names))
            self.assertTrue(all(name.startswith("rocksmith/") for name in names))
            self.assertFalse(any(".sqlite" in name or "__pycache__" in name or "local-data/" in name for name in names))

    def test_archive_loads_and_registers_without_source_tree_or_client_imports(self):
        with TemporaryDirectory() as directory:
            archive = Path(directory) / "rocksmith.apworld"
            build_archive(archive)
            script = """
import importlib, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import ModuleUpdate
ModuleUpdate.update_ran = True
import settings
settings.no_gui = True
settings.skip_autosave = True
import worlds
container = worlds.APWorldContainer(sys.argv[2])
container.read()
worlds.add_apworld_spec(worlds.WorldSource(sys.argv[2], is_zip=True, relative=False), container)
world = importlib.import_module('worlds.rocksmith')
assert not any(name.startswith('worlds.rocksmith.client') for name in sys.modules)
from worlds.LauncherComponents import components
assert len([entry for entry in components if entry.display_name == 'Rocksmith 2014 Client']) == 1
from worlds.rocksmith.client import client
assert '.apworld' in client.__file__
assert 'worlds.rocksmith.client.ui' not in sys.modules
from importlib.resources import as_file, files
with as_file(files('worlds.rocksmith.client').joinpath('scanner_vendor', 'manifest.json')) as resource:
    assert resource.is_file() and 'sha256' in resource.read_text()
print('isolated archive import, lazy registration and resource extraction passed')
"""
            core = Path(worlds.__file__).resolve().parent.parent
            result = subprocess.run([sys.executable, "-I", "-c", script, str(core), str(archive)],
                                    cwd=directory, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("isolated archive import", result.stdout)
