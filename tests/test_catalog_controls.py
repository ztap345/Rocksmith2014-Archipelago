import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from worlds.rocksmith.client.catalog_scan import CatalogScanError
from worlds.rocksmith.client.client import RocksmithContext
from test_assignments import make_catalog, catalog_dict


class CatalogControlTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ctx = RocksmithContext(catalog=make_catalog())
        self.directory = TemporaryDirectory()
        self.path = Path(self.directory.name) / "catalog.json"
        self.path.write_text(json.dumps(catalog_dict(make_catalog(3))))

    async def asyncTearDown(self):
        await self.ctx.shutdown()
        self.directory.cleanup()

    async def test_ui_load_uses_existing_validation(self):
        self.assertTrue(self.ctx.begin_catalog_load(self.path))
        await self.ctx.catalog_task
        self.assertEqual(len(self.ctx.catalog.records), 3)
        self.assertEqual(self.ctx.catalog_path, self.path)
        self.assertIn("Loaded 3", self.ctx.catalog_status)
        self.assertFalse(self.ctx.catalog_busy)

    async def test_failed_scan_keeps_current_catalog(self):
        original = self.ctx.catalog
        with patch("worlds.rocksmith.client.client.scan_catalog", side_effect=CatalogScanError("bad archive")):
            self.ctx.begin_catalog_scan("game")
            self.assertFalse(await self.ctx.catalog_task)
        self.assertIs(self.ctx.catalog, original)
        self.assertIn("bad archive", self.ctx.catalog_status)

    async def test_install_preference_write_failure_does_not_block_scan(self):
        with patch("worlds.rocksmith.client.client.save_install_directory", side_effect=OSError("read-only settings")), \
                patch("worlds.rocksmith.client.client.scan_catalog", return_value=self.path), \
                self.assertLogs("Client", level="WARNING") as logs:
            self.ctx.begin_catalog_scan("game")
            self.assertTrue(await self.ctx.catalog_task)
        self.assertIn("read-only settings", " ".join(logs.output))

    async def test_successful_scan_loads_only_after_export_returns(self):
        async def export(game, output, progress):
            self.assertEqual(game, "chosen game")
            self.assertEqual(output, self.ctx.catalog_cache_path)
            progress("[1/1] songs.psarc")
            return self.path
        with patch("worlds.rocksmith.client.client.scan_catalog", side_effect=export):
            self.ctx.begin_catalog_scan("chosen game")
            self.assertTrue(await self.ctx.catalog_task)
        self.assertEqual(len(self.ctx.catalog.records), 3)

    async def test_cancel_and_shutdown_wait_for_scan_cleanup_and_prevent_overlap(self):
        entered, cleaned = asyncio.Event(), asyncio.Event()
        original = self.ctx.catalog
        async def export(*args, **kwargs):
            try:
                entered.set()
                await asyncio.Event().wait()
            finally:
                cleaned.set()
        with patch("worlds.rocksmith.client.client.scan_catalog", side_effect=export):
            self.ctx.begin_catalog_scan("game")
            await entered.wait()
            self.assertFalse(self.ctx.begin_catalog_load(self.path))
            self.ctx.cancel_catalog_operation()
            await asyncio.gather(self.ctx.catalog_task, return_exceptions=True)
            self.assertTrue(cleaned.is_set())
            self.assertIs(self.ctx.catalog, original)
            self.assertIn("cancelled", self.ctx.catalog_status)
            entered.clear()
            cleaned.clear()
            self.ctx.begin_catalog_scan("game")
            await entered.wait()
            await self.ctx.shutdown()
            self.assertTrue(cleaned.is_set())
