"""Real AP history, progressive path eligibility and persisted re-roll recovery."""
from copy import deepcopy
from functools import partial
from pathlib import Path
from unittest.mock import patch
import websockets

from MultiServer import Context, server, send_items_to, send_new_items
from NetUtils import NetworkItem
from worlds.rocksmith.progressive import PROGRESSIVE_ITEM_IDS
from worlds.rocksmith.client.songs import song_rows, song_details
from test_accuracy import accuracy_data
from test_client import wait_until
from test_gameplay import snapshot
from test_gameplay_server import GameplayServerTestBase
from test_paths import path_catalog


class ProgressiveServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 2\n  starting_song_count: 1\n  accuracy_stars: 3\n'
                   '  path_unlock_mode: progressive\n  allowed_paths: [lead, rhythm, bass]\n  starting_paths: [bass]\n'
                   '  allow_alternates: true\n  reroll_starting_points: 20\n')

    def gameplay_catalog(self):
        return path_catalog(3)

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.host.release_mode = self.host.collect_mode = 'disabled'

    def free_song(self):
        return next(i for i,r in enumerate(self.client.mapping['assignments'])
                    if r['location_id'] in self.client.unlocked_song_locations)

    def chart(self, song, route, variant='primary'):
        return next(c['persistent_id'] for c in self.row(song)['charts']
                    if c['route'] == route and c['variant'] == variant)

    async def give_copy(self, song, expected):
        send_items_to(self.host, 0, 1, NetworkItem(PROGRESSIVE_ITEM_IDS[song + 1], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: self.client.song_paths(song + 1) == set(expected))

    async def test_first_copy_opens_bass_then_lead_and_sync_replay_does_not_advance(self):
        song = 1 - self.free_song()
        self.assertFalse(self.client.song_paths(song + 1))
        await self.give_copy(song, ['bass'])
        self.assertIn(self.row(song)['location_id'], self.client.unlocked_song_locations)
        await self.give_copy(song, ['bass', 'lead'])
        history = len(self.client.items_received)
        await self.client.send_msgs([{'cmd': 'Sync'}])
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(len(self.client.items_received), history)
        self.assertEqual(self.client.song_paths(song + 1), {'bass', 'lead'})
        self.assertIn('Progressive stages: 2/3. Next: Rhythm.', song_details(song_rows(self.client)[song]))
        await self.give_copy(song, ['bass', 'lead', 'rhythm'])

    async def test_mid_attempt_unlock_rejected_then_alternate_paths_share_rewards(self):
        song = self.free_song()
        lead = self.chart(song, 'Lead', 'alternate')
        self.assertEqual(self.runtime.hud_access(self.runtime.authorization()[1])[lead], 'path_locked')
        await self.start_attempt(1, lead)
        await self.give_copy(song, ['bass', 'lead'])
        self.assertEqual(self.runtime.hud_access(self.runtime.authorization()[1])[lead], 'none')
        await self.finish(1, lead, 1, **accuracy_data(95))
        self.assertFalse(self.host.location_checks[0, 1])
        await self.baseline(1)
        await self.start_attempt(2, lead)
        await self.finish(2, lead, 2, **accuracy_data(75))
        await wait_until(lambda: self.row(song)['location_id'] in self.client.checked_locations)
        self.assertEqual(len(self.runtime.store.result_checks('native-a', 2)), 3)
        await self.give_copy(song, ['bass', 'lead', 'rhythm'])
        rhythm = self.chart(song, 'Rhythm', 'alternate')
        await self.baseline(2)
        await self.start_attempt(3, rhythm)
        await self.finish(3, rhythm, 3, **accuracy_data(95))
        await wait_until(lambda: len(self.runtime.store.result_checks('native-a', 3)) == 1)

    async def test_reroll_and_server_restart_preserve_stage(self):
        song = self.free_song()
        await self.give_copy(song, ['bass', 'lead'])
        original = deepcopy(self.row(song))
        output = []
        await self.client.rerolls.command(str(song + 1), output.append)
        await self.client.rerolls.command(f'{song + 1} confirm', output.append)
        self.assertNotEqual(original['song_key'], self.row(song)['song_key'], output)
        self.assertEqual(self.client.song_paths(song + 1), {'bass', 'lead'})
        expected = deepcopy(self.client.mapping)
        saved = Path(self.directory.name) / 'progressive.apsave'
        self.host.saving, self.host.save_filename = True, str(saved)
        self.assertTrue(self.host.save(now=True))
        self.host.exit_event.set()
        port = self.listener.sockets[0].getsockname()[1]
        previous = self.client.server
        self.listener.close()
        await self.listener.wait_closed()
        restored = Context('127.0.0.1', port, None, 'test-password', 1, 10, True)
        restored.load(str(self.seed))
        restored.save_filename = str(saved)
        with patch.object(restored, '_start_async_saving'):
            restored.init_save(True)
        self.host = restored
        self.listener = await websockets.serve(partial(server, ctx=restored), '127.0.0.1', port)
        await wait_until(lambda: self.client.server is not None and self.client.server is not previous
                         and self.client.assignment_ready)
        self.assertEqual(self.client.mapping, expected)
        self.assertEqual(self.client.song_paths(song + 1), {'bass', 'lead'})
