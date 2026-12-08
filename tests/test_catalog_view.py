import asyncio
import unittest
from types import SimpleNamespace

from worlds.rocksmith.client.catalog import Catalog
from worlds.rocksmith.client.catalog_view import catalog_operation, catalog_summary
from test_catalog import record


class CatalogSummaryTests(unittest.TestCase):
    def test_empty_and_incomplete_catalog_states(self):
        self.assertEqual(catalog_summary(None)[0], 'No catalog loaded')
        incomplete = Catalog.from_dict({'schema_version': 1, 'complete': False, 'arrangements': [record()]})
        title, detail, _, tone = catalog_summary(incomplete)
        self.assertEqual((title, tone), ('Incomplete catalog', 'warning'))
        self.assertIn('Rescan', detail)

    def test_counts_separate_songs_records_and_uniquely_playable_arrangements(self):
        rows = [record(persistent_id='1' * 32, song_key='One'),
                record(persistent_id='2' * 32, song_key='One'),
                record(persistent_id='3' * 32, song_key='Two'),
                record(persistent_id='3' * 32, song_key='Two')]
        catalog = Catalog.from_dict({'schema_version': 1, 'complete': True, 'arrangements': rows})
        title, detail, _, tone = catalog_summary(catalog)
        self.assertEqual((title, tone), ('Catalog loaded', 'success'))
        self.assertIn('2 songs', detail)
        self.assertIn('2 playable arrangements', detail)
        self.assertIn('4 arrangement records', detail)
        self.assertEqual(len(catalog.records), 4)


class CatalogOperationTests(unittest.IsolatedAsyncioTestCase):
    def context(self, **values):
        return SimpleNamespace(**{'catalog_busy': False, 'catalog_task': None, 'catalog_error': None,
                                  'catalog': None, 'catalog_status': '', **values})

    async def test_busy_state_preserves_progress_message(self):
        ctx = self.context(catalog_busy=True, catalog_status='Scanning: [2/10] archive.psarc')
        self.assertEqual(catalog_operation(ctx)[0], 'Scanning installed songs')
        self.assertEqual(ctx.catalog_status, 'Scanning: [2/10] archive.psarc')
        ctx.catalog_status = 'Loading catalog…'
        self.assertEqual(catalog_operation(ctx)[0], 'Loading catalog')

    async def test_success_failure_and_cancellation_are_distinct(self):
        async def outcome(value):
            return value
        for value, expected in ((True, 'Ready to scan or load'), (False, 'Operation failed')):
            task = asyncio.create_task(outcome(value))
            await task
            self.assertEqual(catalog_operation(self.context(catalog_task=task))[0], expected)
        task = asyncio.create_task(asyncio.sleep(10))
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(catalog_operation(self.context(catalog_task=task))[0], 'Operation cancelled')

    async def test_load_error_and_no_catalog_are_distinct(self):
        self.assertEqual(catalog_operation(self.context())[0], 'Ready to scan or load')
        self.assertEqual(catalog_operation(self.context(catalog_error='invalid JSON'))[0], 'Catalog not loaded')

    async def test_unexpected_task_error_is_visible(self):
        async def fail():
            raise OSError('unavailable path')
        task = asyncio.create_task(fail())
        await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(catalog_operation(self.context(catalog_task=task))[0], 'Operation failed')
