import copy
from dataclasses import replace
from types import SimpleNamespace
import unittest

from NetUtils import NetworkItem
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.client.assignments import build_mapping, digest
from worlds.rocksmith.client.client import RocksmithContext
from worlds.rocksmith.client.songs import AccuracyStar, song_rows, visible_rows, song_details
from legacy_fixture import linear_slot_data
from test_assignments import make_catalog


class SongsPresentationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ctx = RocksmithContext(catalog=make_catalog(4))
        self.ctx.slot = 1
        self.ctx.slot_data = setup_multiworld(RocksmithWorld, seed=12358,
            options={'song_check_count': 4, 'starting_song_count': 1,
                     'goal_song_count': 2}).worlds[1].fill_slot_data()
        self.ctx.mapping = build_mapping(self.ctx.catalog, self.ctx.slot_data, ('ui-test', 0, 1))
        self.ctx.mapping_hash = digest(self.ctx.mapping)
        self.ctx.mapping_confirmed = self.ctx.items_synced = True

    async def asyncTearDown(self):
        self.ctx.gameplay = None
        await self.ctx.shutdown()

    async def test_locked_completed_then_unlocked_completed_are_independent(self):
        check = next(check for check in self.ctx.slot_data['checks'] if check['required_item_id'])
        self.ctx.checked_locations = {check['location_id']}
        row = next(row for row in song_rows(self.ctx) if row.location == check['location_id'])
        self.assertEqual((row.access, row.check), ('Locked', 'Completed'))
        self.ctx.items_received.append(NetworkItem(check['required_item_id'], -1, 0))
        row = next(row for row in song_rows(self.ctx) if row.location == check['location_id'])
        self.assertEqual((row.access, row.check), ('Unlocked', 'Completed'))
        self.assertIn('Unlock', row.access_item)

    async def test_pending_availability_and_unknown_sync_remain_visible(self):
        location = self.ctx.slot_data['checks'][0]['location_id']
        self.ctx.gameplay = SimpleNamespace(pending_checks=lambda: {location})
        self.assertEqual(song_rows(self.ctx)[0].check, 'Pending AP confirmation')
        self.ctx.items_synced = False
        self.assertTrue(all(row.access == 'Syncing items' for row in song_rows(self.ctx)))
        self.ctx.mapping_confirmed = False
        self.assertTrue(all(row.access == 'Waiting for server' for row in song_rows(self.ctx)))
        self.ctx.catalog = None
        self.assertTrue(all(row.issue for row in song_rows(self.ctx)))

    async def test_filters_sorting_and_details_never_change_progression(self):
        before = copy.deepcopy((self.ctx.slot_data, self.ctx.mapping, self.ctx.items_received,
                                self.ctx.checked_locations, self.ctx.unlocked_song_locations))
        rows = song_rows(self.ctx)
        self.assertEqual(len(visible_rows(rows, goal='Goal songs')), 2)
        self.assertEqual(len(visible_rows(rows, goal='Optional songs')), 2)
        self.assertEqual(len(visible_rows(rows, access='Unlocked')), 1)
        self.assertEqual(len(visible_rows(rows, access='Locked')), 3)
        self.assertFalse(visible_rows(rows, completion='Completed'))
        self.assertEqual(len(visible_rows(rows, completion='Incomplete')), 4)
        self.assertEqual([row.index for row in visible_rows(rows, sort='Check order')], [1, 2, 3, 4])
        self.assertEqual(visible_rows(rows, sort='Goal first')[0].goal, 'Goal song')
        self.assertEqual(visible_rows(rows)[0].access, 'Unlocked')
        self.assertFalse(visible_rows(rows, query='no such song'))
        for row in rows:
            self.assertIn(row, visible_rows(rows, query=f'{row.artist.upper()} {row.title}'))
            detail = song_details(row)
            self.assertIn(row.persistent_id, detail)
            self.assertIn(row.access_item, detail)
        self.assertEqual(before, (self.ctx.slot_data, self.ctx.mapping, self.ctx.items_received,
                                 self.ctx.checked_locations, self.ctx.unlocked_song_locations))

    async def test_completed_pending_and_alphabetic_filters(self):
        base = song_rows(self.ctx)[0]
        rows = (replace(base, index=1, title='Zulu', artist='Alpha', check='Completed'),
                replace(base, index=2, title='Alpha', artist='Zulu', check='Pending AP confirmation'))
        self.assertEqual(visible_rows(rows, completion='Completed'), rows[:1])
        self.assertEqual(visible_rows(rows, completion='Pending'), rows[1:])
        self.assertEqual(visible_rows(rows, completion='Incomplete'), rows[1:])
        self.assertEqual(visible_rows(rows, sort='Song A–Z'), tuple(reversed(rows)))
        self.assertEqual(visible_rows(rows, sort='Artist A–Z'), rows)

    async def test_legacy_rooms_do_not_invent_goal_membership(self):
        self.ctx.slot_data = linear_slot_data(self.ctx.slot_data)
        rows = song_rows(self.ctx)
        self.assertTrue(all(row.goal == 'Legacy goal' for row in rows))
        self.assertEqual(rows[0].access_item, 'Starting song')
        self.assertEqual(rows[3].access_item, '3 Song Unlocks')
        self.assertFalse(visible_rows(rows, goal='Goal songs'))
        self.assertFalse(visible_rows(rows, goal='Optional songs'))

    async def test_completed_song_with_missing_stars_is_incomplete_and_replay_ready(self):
        base = song_rows(self.ctx)[0]
        row = replace(base, access='Unlocked', check='Completed', stars=(
            AccuracyStar(1, 6000, 1001, 'Completed'), AccuracyStar(2, 9000, 1002, 'Not completed')))
        self.assertEqual(visible_rows((row,), completion='Incomplete'), (row,))
        self.assertFalse(visible_rows((row,), completion='Completed'))
        self.assertIn('Star 2: 90% — Not completed', song_details(row))
        pending = replace(row, stars=(AccuracyStar(1, 9000, 1002, 'Pending AP confirmation'),))
        self.assertEqual(visible_rows((pending,), completion='Pending'), (pending,))

    async def test_no_assignment_returns_empty_rows(self):
        self.ctx.mapping = None
        self.assertEqual(song_rows(self.ctx), ())
