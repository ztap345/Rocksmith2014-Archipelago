"""Path access over real AP networking, persisted mappings and TCP result delivery."""
from copy import deepcopy
from functools import partial
from pathlib import Path
from unittest.mock import patch
import websockets

from MultiServer import Context, server, send_items_to, send_new_items
from NetUtils import NetworkItem
from worlds.rocksmith.paths import PATH_ITEM_IDS
from worlds.rocksmith.client.songs import song_rows, song_details
from worlds.rocksmith.client.catalog import Catalog
from test_accuracy import accuracy_data
from test_client import APServerTestBase, wait_until
from test_gameplay_server import GameplayServerTestBase
from test_gameplay import snapshot
from test_paths import path_catalog
from legacy_fixture import pre_path_slot_data


class PathServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 2\n  starting_song_count: 1\n  accuracy_stars: 3\n'
                   '  path_unlock_mode: separate\n  allowed_paths: [lead, rhythm, bass]\n'
                   '  starting_paths: [lead]\n  allow_alternates: true\n')

    def gameplay_catalog(self):
        return path_catalog()

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.host.release_mode = self.host.collect_mode = 'disabled'

    def free_song(self):
        return next(i for i, row in enumerate(self.client.mapping['assignments'])
                    if row['location_id'] in self.client.unlocked_song_locations)

    def chart(self, song, route, variant='primary'):
        return next(c['persistent_id'] for c in self.row(song)['charts'] if c['route'] == route and c['variant'] == variant)

    async def give_path(self, song, path):
        send_items_to(self.host, 0, 1, NetworkItem(PATH_ITEM_IDS[song + 1, path], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: path in self.client.song_paths(song + 1))

    async def test_alternate_lead_and_unlocked_rhythm_share_checks_and_restore(self):
        song = self.free_song()
        lead = self.chart(song, 'Lead', 'alternate')
        await self.start_attempt(1, lead)
        await self.finish(1, lead, 1, **accuracy_data(75))
        location = self.row(song)['location_id']
        await wait_until(lambda: location in self.client.checked_locations)
        self.assertEqual(len(self.runtime.store.result_checks('native-a', 1)), 3)
        self.assertIn('Rhythm: Locked', self.client.songs_text())
        await self.give_path(song, 'rhythm')
        rhythm = self.chart(song, 'Rhythm', 'alternate')
        await self.bridge.emit(snapshot(1, 500000, open=False))
        await wait_until(lambda: rhythm in {r['persistent_id'] for r in self.runtime.gate.previous_allowed})
        await self.start_attempt(2, rhythm)
        await self.finish(2, rhythm, 2, **accuracy_data(95))
        await wait_until(lambda: len(self.host.location_checks[0, 1]) >= 4)
        self.assertEqual(len(self.runtime.store.result_checks('native-a', 2)), 1)
        mapping = deepcopy(self.client.mapping)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping, mapping)
        self.assertIn('rhythm', self.client.song_paths(song + 1))
        rows = song_rows(self.client)
        self.assertIn('Rhythm: Unlocked', rows[song].arrangement)
        self.assertIn(rhythm, song_details(rows[song]))

    async def test_locked_path_and_unlock_during_attempt_are_rejected(self):
        song = self.free_song()
        rhythm = self.chart(song, 'Rhythm')
        await self.start_attempt(1, rhythm)
        await self.give_path(song, 'rhythm')
        await self.bridge.emit(snapshot(1, 400000, pid=rhythm, open=True))
        await self.finish(1, rhythm, 1, **accuracy_data(95))
        self.assertFalse(self.host.location_checks[0, 1])
        await self.baseline(1)
        await self.start_attempt(2, rhythm)
        await self.finish(2, rhythm, 2, **accuracy_data(95))
        await wait_until(lambda: self.row(song)['location_id'] in self.client.checked_locations)

    async def test_path_item_cannot_bypass_song_lock(self):
        song = next(i for i in range(2) if i != self.free_song())
        await self.give_path(song, 'bass')
        bass = self.chart(song, 'Bass')
        await self.start_attempt(1, bass)
        await self.finish(1, bass, 1, **accuracy_data(95))
        self.assertFalse(self.host.location_checks[0, 1])
        row = song_rows(self.client)[song]
        self.assertEqual(row.access, 'Locked')
        self.assertIn('Bass: Song locked', row.arrangement)

    async def test_adding_local_chart_does_not_expand_saved_mapping(self):
        original = deepcopy(self.client.mapping)
        rows = [r.to_dict() for r in self.client.catalog.records]
        extra = dict(rows[0], persistent_id='F' * 32)
        self.client.catalog = Catalog.from_dict({'schema_version': 1, 'complete': True, 'arrangements': [*rows, extra]})
        self.assertEqual(self.client.mapping, original)
        self.assertNotIn('F' * 32, {r['persistent_id'] for r in self.runtime.authorization()[1]})

    async def test_server_save_reload_retains_paths_charts_and_shared_checks(self):
        song = self.free_song()
        await self.give_path(song, 'rhythm')
        rhythm = self.chart(song, 'Rhythm', 'alternate')
        await self.bridge.emit(snapshot(0, 500, open=False))
        await wait_until(lambda: rhythm in {r['persistent_id'] for r in self.runtime.gate.previous_allowed})
        await self.start_attempt(1, rhythm)
        await self.finish(1, rhythm, 1, **accuracy_data(75))
        await wait_until(lambda: self.row(song)['location_id'] in self.client.checked_locations)
        mapping, checked = deepcopy(self.client.mapping), set(self.client.checked_locations)
        saved = Path(self.directory.name) / 'paths.apsave'
        self.host.saving = True
        self.host.save_filename = str(saved)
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
        self.host.server = websockets.serve(partial(server, ctx=self.host), '127.0.0.1', port)
        self.listener = await self.host.server
        await wait_until(lambda: self.client.server is not None and self.client.server is not previous
                         and self.client.assignment_ready)
        self.assertEqual(self.client.mapping, mapping)
        self.assertEqual(self.client.checked_locations, checked)
        self.assertIn('rhythm', self.client.song_paths(song + 1))


class SchemaSixPathCompatibilityTests(APServerTestBase):
    modern_progression = True
    player_yaml = 'name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 1\n'

    async def test_old_room_keeps_single_assignment_and_variant_policy(self):
        self.host.slot_data[1] = pre_path_slot_data(self.host.slot_data[1])
        self.host.slot_data[1]['allowed_variants'] = ['primary', 'alternate', 'bonus', 'unknown']
        self.client.catalog = path_catalog(1)
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        mapping = deepcopy(self.client.mapping)
        self.assertEqual(mapping['schema_version'], 1)
        self.assertNotIn('charts', mapping['assignments'][0])
        self.assertEqual(self.client.slot_data['schema_version'], 6)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping, mapping)
