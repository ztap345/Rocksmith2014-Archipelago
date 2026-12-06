import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from worlds.rocksmith.client.catalog_scan import CatalogScanError, run_worker, scan_catalog
from test_catalog import record


class CatalogScanTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.game = self.root / 'game & folder'
        self.game.mkdir()
        for name in ('songs.psarc', 'Rocksmith2014.exe'):
            (self.game / name).write_bytes(b'game bytes')
        self.output = self.root / 'cache/catalog.json'
        self.output.parent.mkdir()
        self.output.write_text('previous cache')
        self.payload = json.dumps({'schema_version': 1, 'complete': True, 'arrangements': [record()]})
        self.started = asyncio.Event()

    async def worker(self, bundle, game, output, progress, **kwargs):
        self.assertEqual(self.output.read_text(), 'previous cache')
        self.assertEqual(game, self.game)
        output.write_text(self.payload)
        self.started.set()
        if progress:
            progress('[1/1] songs.psarc')

    async def run_scan(self, **kwargs):
        with patch('worlds.rocksmith.client.catalog_scan.prepare_bundle', return_value=self.root / 'bundle'), \
                patch('worlds.rocksmith.client.catalog_scan.run_worker', side_effect=self.worker):
            return await scan_catalog(self.game, self.output, **kwargs)

    async def test_success_preserves_game_and_publishes_validated_catalog(self):
        progress = []
        self.assertEqual(await self.run_scan(progress=progress.append), self.output)
        self.assertTrue(json.loads(self.output.read_text())['complete'])
        self.assertEqual(progress, ['[1/1] songs.psarc'])
        self.assertEqual({p.name: p.read_bytes() for p in self.game.iterdir()},
                         {'songs.psarc': b'game bytes', 'Rocksmith2014.exe': b'game bytes'})
        self.assertFalse(list(self.output.parent.glob('.catalog-scan-*')))

    async def test_invalid_incomplete_and_failed_scan_preserve_cache(self):
        for payload in ('not JSON', self.payload.replace('"complete": true', '"complete": false')):
            self.payload = payload
            with self.assertRaises(CatalogScanError):
                await self.run_scan()
            self.assertEqual(self.output.read_text(), 'previous cache')
        with patch('worlds.rocksmith.client.catalog_scan.prepare_bundle', return_value=self.root), \
                patch('worlds.rocksmith.client.catalog_scan.run_worker', side_effect=CatalogScanError('bad archive')), \
                self.assertRaises(CatalogScanError):
            await scan_catalog(self.game, self.output)
        self.assertEqual(self.output.read_text(), 'previous cache')

    async def test_dependency_failure_preserves_cache(self):
        with patch('worlds.rocksmith.client.catalog_scan.prepare_bundle', side_effect=RuntimeError('damaged wheel')), \
                self.assertRaisesRegex(CatalogScanError, 'damaged wheel'):
            await scan_catalog(self.game, self.output)
        self.assertEqual(self.output.read_text(), 'previous cache')

    async def test_cancel_cleans_temporary_output_and_preserves_cache(self):
        async def wait(*args, **kwargs):
            self.started.set()
            await asyncio.Event().wait()
        with patch('worlds.rocksmith.client.catalog_scan.prepare_bundle', return_value=self.root), \
                patch('worlds.rocksmith.client.catalog_scan.run_worker', side_effect=wait):
            task = asyncio.create_task(scan_catalog(self.game, self.output))
            await self.started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertEqual(self.output.read_text(), 'previous cache')
        self.assertFalse(list(self.output.parent.glob('.catalog-scan-*')))

    async def test_invalid_game_or_output_never_prepares_dependencies(self):
        with patch('worlds.rocksmith.client.catalog_scan.prepare_bundle') as prepare:
            for game, output in ((self.root, self.output), (self.game, self.game / 'catalog.json'),
                                 (self.game, self.root / 'cache.txt')):
                with self.assertRaises(CatalogScanError):
                    await scan_catalog(game, output)
            prepare.assert_not_called()

    async def test_publish_failure_preserves_cache(self):
        with patch.object(Path, 'replace', side_effect=PermissionError('read-only')), self.assertRaises(PermissionError):
            await self.run_scan()
        self.assertEqual(self.output.read_text(), 'previous cache')

    async def test_timeout_preserves_cache(self):
        with patch('worlds.rocksmith.client.catalog_scan.prepare_bundle', return_value=self.root), \
                patch('worlds.rocksmith.client.catalog_scan.run_worker', side_effect=TimeoutError), \
                self.assertRaisesRegex(CatalogScanError, 'timed out'):
            await scan_catalog(self.game, self.output)
        self.assertEqual(self.output.read_text(), 'previous cache')


class WorkerLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancellation_terminates_and_joins_spawned_worker(self):
        context = MagicMock()
        receiver, sender = MagicMock(), MagicMock()
        receiver.poll.return_value = False
        context.Pipe.return_value = (receiver, sender)
        process = context.Process.return_value
        process.pid = 123
        process.is_alive.return_value = True
        started = asyncio.Event()
        process.start.side_effect = started.set
        with patch('worlds.rocksmith.client.catalog_scan.multiprocessing.get_context', return_value=context):
            task = asyncio.create_task(run_worker('bundle', 'game', 'output', None))
            await started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        process.terminate.assert_called_once()
        process.join.assert_called_once()
        process.close.assert_called_once()
        receiver.close.assert_called_once()

    async def test_unexpected_child_exit_is_reported(self):
        context = MagicMock()
        receiver, sender = MagicMock(), MagicMock()
        receiver.poll.return_value = False
        context.Pipe.return_value = (receiver, sender)
        process = context.Process.return_value
        process.pid, process.exitcode = 123, 5
        process.is_alive.return_value = False
        with patch('worlds.rocksmith.client.catalog_scan.multiprocessing.get_context', return_value=context), \
                self.assertRaisesRegex(CatalogScanError, 'exit 5'):
            await run_worker('bundle', 'game', 'output', None)
        process.join.assert_called_once()
