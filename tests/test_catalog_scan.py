import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, patch

from worlds.rocksmith.client.catalog_scan import CatalogScanError, scan_catalog
from test_catalog import record


class ExportProcess:
    def __init__(self, code=0, hold=False):
        self.code, self.hold = code, hold
        self.returncode = None
        self.terminated = False
        self.stdout = self.lines()

    async def lines(self):
        yield b"[1/1] songs.psarc\n"
        if self.hold:
            await asyncio.Event().wait()

    async def wait(self):
        if self.returncode is None:
            self.returncode = self.code
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15


class CatalogScanTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.game = self.root / "game & folder"
        self.game.mkdir()
        for name in ("songs.psarc", "Rocksmith2014.exe"):
            (self.game / name).write_bytes(b"game bytes")
        self.parser = self.root / "parser"
        self.parser.mkdir()
        for name in ("Newtonsoft.Json.dll", "Rocksmith2014PsarcLib.dll"):
            (self.parser / name).touch()
        self.output = self.root / "cache" / "catalog.json"
        self.output.parent.mkdir()
        self.output.write_text("previous cache")
        self.payload = json.dumps({"schema_version": 1, "complete": True, "arrangements": [record()]})
        self.process = ExportProcess()
        self.started = asyncio.Event()
        self.arguments = None

    async def launch(self, *args, **kwargs):
        self.arguments = args
        exporter = Path(args[args.index("-File") + 1])
        self.assertTrue(exporter.is_file())
        self.assertIn("#Requires -Version 7.0", exporter.read_text())
        self.assertEqual(self.output.read_text(), "previous cache")
        Path(args[args.index("-OutputPath") + 1]).write_text(self.payload)
        self.started.set()
        return self.process

    async def run_scan(self, **kwargs):
        with patch("worlds.rocksmith.client.catalog_scan.shutil.which", return_value="pwsh"), \
                patch("worlds.rocksmith.client.catalog_scan.asyncio.create_subprocess_exec", side_effect=self.launch):
            return await scan_catalog(self.game, self.output, parser_directory=self.parser, **kwargs)

    async def test_success_validates_before_atomic_cache_replacement_and_keeps_game_files(self):
        progress = []
        result = await self.run_scan(progress=progress.append)
        self.assertEqual(result, self.output)
        self.assertTrue(json.loads(self.output.read_text())["complete"])
        self.assertEqual(progress, ["[1/1] songs.psarc"])
        self.assertEqual(self.arguments[self.arguments.index("-GameDirectory") + 1], str(self.game))
        self.assertIn("-File", self.arguments)
        self.assertNotIn("-Command", self.arguments)
        self.assertEqual({p.name: p.read_bytes() for p in self.game.iterdir()},
                         {"songs.psarc": b"game bytes", "Rocksmith2014.exe": b"game bytes"})
        self.assertFalse(list(self.output.parent.glob(".catalog-scan-*")))

    async def test_packaged_client_uses_installed_parser_without_source_checkout(self):
        installed = self.game / "RSMods"
        installed.mkdir()
        for name in ("Newtonsoft.Json.dll", "Rocksmith2014PsarcLib.dll"):
            (installed / name).touch()
        with patch("worlds.rocksmith.client.catalog_scan.PARSER_DIRECTORY", self.root / "no-source-checkout"), \
                patch("worlds.rocksmith.client.catalog_scan.shutil.which", return_value="pwsh"), \
                patch("worlds.rocksmith.client.catalog_scan.asyncio.create_subprocess_exec", side_effect=self.launch):
            await scan_catalog(self.game, self.output)
        self.assertEqual(self.arguments[self.arguments.index("-ParserDirectory") + 1], str(installed))
        exporter = Path(self.arguments[self.arguments.index("-File") + 1])
        self.assertEqual(exporter.suffix, ".ps1")

    async def test_incomplete_nonzero_and_invalid_output_preserve_cache(self):
        for code, payload in ((2, self.payload), (1, self.payload),
                              (0, self.payload.replace('"complete": true', '"complete": false')),
                              (0, "not JSON")):
            with self.subTest(code=code, payload=payload[:20]):
                self.process = ExportProcess(code)
                self.payload = payload
                with self.assertRaises(CatalogScanError):
                    await self.run_scan()
                self.assertEqual(self.output.read_text(), "previous cache")
                self.assertFalse(list(self.output.parent.glob(".catalog-scan-*")))

    async def test_cancel_terminates_exporter_and_preserves_cache(self):
        self.process = ExportProcess(hold=True)
        task = asyncio.create_task(self.run_scan())
        await self.started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(self.process.terminated)
        self.assertEqual(self.output.read_text(), "previous cache")
        self.assertFalse(list(self.output.parent.glob(".catalog-scan-*")))

    async def test_invalid_game_or_output_or_missing_parser_never_starts_child(self):
        cases = [(self.root, self.output, self.parser), (self.game, self.game / "catalog.json", self.parser),
                 (self.game, self.root / "cache.txt", self.parser), (self.game, self.output, self.root / "missing")]
        with patch("worlds.rocksmith.client.catalog_scan.asyncio.create_subprocess_exec", new_callable=AsyncMock) as child:
            for game, output, parser in cases:
                with self.subTest(game=game, output=output, parser=parser), self.assertRaises(CatalogScanError):
                    await scan_catalog(game, output, parser_directory=parser)
            child.assert_not_called()

    async def test_missing_powershell_does_not_replace_cache(self):
        with patch("worlds.rocksmith.client.catalog_scan.shutil.which", return_value=None), self.assertRaises(CatalogScanError):
            await scan_catalog(self.game, self.output, parser_directory=self.parser)
        self.assertEqual(self.output.read_text(), "previous cache")

    async def test_publish_failure_preserves_previous_cache_and_cleans_temporary_output(self):
        with patch.object(Path, "replace", side_effect=PermissionError("cache is read-only")), \
                self.assertRaises(PermissionError):
            await self.run_scan()
        self.assertEqual(self.output.read_text(), "previous cache")
        self.assertFalse(list(self.output.parent.glob(".catalog-scan-*")))

    async def test_timeout_terminates_child_and_preserves_cache(self):
        deadline = AsyncMock()
        deadline.__aenter__.side_effect = TimeoutError
        with patch("worlds.rocksmith.client.catalog_scan.asyncio.timeout", return_value=deadline), self.assertRaises(CatalogScanError):
            await self.run_scan()
        self.assertTrue(self.process.terminated)
        self.assertEqual(self.output.read_text(), "previous cache")
        self.assertFalse(list(self.output.parent.glob(".catalog-scan-*")))
