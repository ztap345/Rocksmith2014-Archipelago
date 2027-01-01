"""ID boundaries, maximum-size generation and real-network access/recovery."""
from copy import deepcopy
import json
import unittest

from Fill import distribute_items_restrictive
from MultiServer import send_items_to, send_new_items
from NetUtils import NetworkItem
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.ids import (MAX_SONGS, SLOT_DATA_SCHEMA, ENCORE_LOCATION_ID, SONG_LOCATION_IDS,
                                  SONG_UNLOCK_IDS, PROGRESSIVE_ITEM_IDS, PATH_ITEM_IDS, STAR_LOCATION_IDS)
from worlds.rocksmith.items import ITEM_NAME_TO_ID
from worlds.rocksmith.locations import LOCATION_NAME_TO_ID
from worlds.rocksmith.options import SongCheckCount, StartingSongCount, GoalSongCount
from worlds.rocksmith.client.client import validate_slot_data
from worlds.rocksmith.client.songs import song_rows, visible_rows
from test_client import APServerTestBase, wait_until
from test_paths import path_catalog


class SongCapacityTests(unittest.TestCase):
    def test_complete_id_layout_is_unique_and_within_network_limits(self):
        self.assertEqual(MAX_SONGS, 1000)
        self.assertEqual(ENCORE_LOCATION_ID, 0x52530100)
        self.assertEqual(len(ITEM_NAME_TO_ID), 5003)
        self.assertEqual(len(LOCATION_NAME_TO_ID), 6001)
        for names in (ITEM_NAME_TO_ID, LOCATION_NAME_TO_ID):
            self.assertEqual(len(names), len(set(names.values())))
            self.assertTrue(all(type(code) is int and 0 < code < 2**31 for code in names.values()))
        for song in (1, 50, 51, 127, 128, 254, 255, 999, 1000):
            self.assertEqual(SONG_LOCATION_IDS[song], 0x52530100 + song)
            self.assertEqual(SONG_UNLOCK_IDS[song], 0x52540000 + song)
            self.assertEqual(PROGRESSIVE_ITEM_IDS[song], 0x52550000 + song)
            for path, base in (('lead', 0x52560000), ('rhythm', 0x52570000), ('bass', 0x52580000)):
                self.assertEqual(PATH_ITEM_IDS[song, path], base + song)
            for tier in range(1, 6):
                self.assertEqual(STAR_LOCATION_IDS[song, tier], 0x52590000 + (tier - 1) * 0x10000 + song)

    def test_count_options_accept_the_new_boundary_and_reject_overflow(self):
        for option in (SongCheckCount, StartingSongCount, GoalSongCount):
            for value in (51, 128, 255, 999, 1000):
                self.assertEqual(option.from_any(value).value, value)
            for value in (-1, 1001):
                with self.subTest(option=option.__name__, value=value), self.assertRaises(Exception):
                    option.from_any(value)
        self.assertEqual(GoalSongCount.from_any(0).value, 0)
        for option in (SongCheckCount, StartingSongCount):
            with self.assertRaises(Exception):
                option.from_any(0)

    def test_old_collision_boundaries_and_maximum_fill_in_every_mode(self):
        for count in (51, 128, 255, 999, 1000):
            for mode in ('single_chart', 'separate', 'progressive'):
                with self.subTest(count=count, mode=mode):
                    world = setup_multiworld(RocksmithWorld, seed=12378, options={
                        'song_check_count': count, 'starting_song_count': 3, 'goal_song_count': 10,
                        'accuracy_stars': 5, 'allowed_paths': ['lead', 'rhythm', 'bass'],
                        'path_unlock_mode': mode,
                    }).worlds[1]
                    data = world.fill_slot_data()
                    self.assertEqual(data['schema_version'], SLOT_DATA_SCHEMA)
                    validate_slot_data(data)
                    self.assertEqual(len(world.multiworld.itempool), count * 6)
                    self.assertEqual(len(world.multiworld.get_locations()), count * 6 + 1)
                    self.assertEqual(data['checks'][-1]['name'], f'Song Check {count:02d}')
                    if count == 1000:
                        distribute_items_restrictive(world.multiworld)
                        self.assertTrue(world.multiworld.can_beat_game())
                        self.assertTrue(world.multiworld.fulfills_accessibility())
                        self.assertFalse(world.multiworld.get_unfilled_locations())

    def test_client_rejects_previous_room_ids_and_oversized_check_lists(self):
        data = setup_multiworld(RocksmithWorld, seed=12378).worlds[1].fill_slot_data()
        old = deepcopy(data)
        old['schema_version'] = 9
        old.pop('death_link')
        old['goal_location_id'] = 0x525301FF
        for index, check in enumerate(old['checks'], 1):
            if check['required_item_id'] is not None:
                check['required_item_id'] = 0x52530200 + index
        with self.assertRaises(ValueError):
            validate_slot_data(old)
        with self.assertRaisesRegex(ValueError, '1000'):
            validate_slot_data({**data, 'checks': [data['checks'][0]] * 1001})

    def test_full_name_package_fits_default_commonclient_message_budget(self):
        from CommonClient import CommonContext
        package = RocksmithWorld.get_data_package_data()
        size = len(json.dumps({'cmd': 'DataPackage', 'data': {'games': {'Rocksmith 2014': package}}}).encode())
        self.assertLess(size, CommonContext.max_size // 2)


class SongCapacityServerTests(APServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 1000\n  starting_song_count: 1\n  goal_song_count: 10\n'
                   '  accuracy_stars: 5\n  path_unlock_mode: progressive\n'
                   '  allowed_paths: [lead, rhythm, bass]\n  starting_paths: [lead]\n')

    async def test_song_1000_assigns_unlocks_and_restores_over_real_ap_network(self):
        self.client.catalog = path_catalog(1000)
        await self.join()
        await wait_until(lambda: self.client.assignment_ready, seconds=20)
        self.assertEqual(len(self.client.mapping['assignments']), 1000)
        fingerprint = self.client.mapping_hash
        initial = int(self.client.slot_data['checks'][999]['required_item_id'] is None)
        for count in range(initial + 1, 4):
            send_items_to(self.host, 0, 1, NetworkItem(PROGRESSIVE_ITEM_IDS[1000], -1, 0, 1))
            send_new_items(self.host)
            await wait_until(lambda: len(self.client.song_paths(1000)) == count)
        rows = visible_rows(song_rows(self.client), query='Song Check 1000', sort='Check order')
        target = next(row for row in rows if row.index == 1000)
        self.assertEqual(target.access, 'Unlocked')
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready, seconds=20)
        self.assertEqual(self.client.mapping_hash, fingerprint)
        self.assertEqual(self.client.song_paths(1000), {'lead', 'rhythm', 'bass'})
