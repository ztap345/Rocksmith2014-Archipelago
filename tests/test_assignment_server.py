import asyncio
from functools import partial
import json
from pathlib import Path
from unittest.mock import patch

from MultiServer import Context, server
import websockets

from worlds.rocksmith.client.assignments import digest, storage_key
from worlds.rocksmith.client.client import RocksmithContext
from worlds.rocksmith.client.catalog import Catalog
from test_client import APServerTestBase, wait_until
from test_assignments import catalog_dict, make_catalog


class AssignmentServerTests(APServerTestBase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.client.catalog = make_catalog()
        self.peers = []

    async def asyncTearDown(self):
        for peer in self.peers:
            await peer.shutdown()
        await super().asyncTearDown()

    async def assigned(self):
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)

    async def reload_catalog(self, catalog):
        path = Path(self.directory.name) / "catalog.json"
        path.write_text(json.dumps(catalog_dict(catalog)), encoding="utf-8")
        await self.client.load_catalog(path)
        await wait_until(lambda: self.client.mapping_confirmed or self.client.mapping_error is not None)

    async def test_first_join_waits_for_server_confirmation(self):
        gate = asyncio.Event()
        replied = asyncio.Event()
        original = self.client._request_mapping

        async def hold_confirmation(command, kind, token=None):
            value = await original(command, kind, token)
            if kind == "SetReply":
                replied.set()
                await gate.wait()
            return value

        with patch.object(self.client, "_request_mapping", side_effect=hold_confirmation):
            await self.join()
            await asyncio.wait_for(replied.wait(), 3)
            self.assertIsNone(self.client.mapping)
            self.assertFalse(self.client.assignment_ready)
            self.assertIn(self.client.mapping_key, self.host.stored_data)
            gate.set()
            await wait_until(lambda: self.client.assignment_ready)
        self.assertEqual(self.client.mapping, self.host.stored_data[self.client.mapping_key])
        self.assertFalse(self.host.location_checks[0, 1])

    async def test_first_join_without_catalog_does_not_write_a_mapping(self):
        self.client.catalog = None
        await self.join()
        await wait_until(lambda: self.client._assignment_task is None)
        self.assertIsNone(self.client.mapping)
        self.assertNotIn(self.client.mapping_key, self.host.stored_data)
        self.assertIn("catalog", self.client.mapping_status)

    async def test_insufficient_catalog_does_not_save_partial_assignment(self):
        self.client.catalog = make_catalog(2)
        await self.join()
        await wait_until(lambda: self.client.mapping_error is not None)
        self.assertIn("Need 10", self.client.mapping_error)
        self.assertNotIn(self.client.mapping_key, self.host.stored_data)

    async def test_invalid_existing_mapping_is_not_overwritten(self):
        key = storage_key((self.host.seed_name, 0, 1))
        invalid = {"schema_version": 99}
        self.host.stored_data[key] = invalid
        await self.join()
        await wait_until(lambda: self.client.mapping_error is not None)
        self.assertEqual(self.host.stored_data[key], invalid)
        self.assertFalse(self.client.assignment_ready)

    async def test_existing_null_mapping_is_not_replaced_by_default_operation(self):
        key = storage_key((self.host.seed_name, 0, 1))
        self.host.stored_data[key] = None
        await self.join()
        await wait_until(lambda: self.client.mapping_error is not None)
        self.assertIsNone(self.host.stored_data[key])
        self.assertFalse(self.client.assignment_ready)

    async def test_concurrent_first_joins_accept_the_same_server_winner(self):
        peer = RocksmithContext(password="test-password", catalog=make_catalog(offset=100))
        peer.username = "RocksmithPlayer"
        self.peers.append(peer)
        gate = asyncio.Event()
        proposals = []

        def intercepted(original):
            async def send(messages):
                if any(message["cmd"] == "Set" for message in messages):
                    proposals.append(next(message["default"] for message in messages if message["cmd"] == "Set"))
                    if len(proposals) == 2:
                        gate.set()
                    await asyncio.wait_for(gate.wait(), 3)
                await original(messages)
            return send

        with patch.object(self.client, "send_msgs", side_effect=intercepted(self.client.send_msgs)), \
                patch.object(peer, "send_msgs", side_effect=intercepted(peer.send_msgs)):
            await asyncio.gather(self.client.connect(self.address), peer.connect(self.address))
            await wait_until(lambda: self.client.mapping_confirmed and peer.mapping_confirmed)
        self.assertEqual(len(proposals), 2)
        self.assertNotEqual(proposals[0], proposals[1])
        self.assertEqual(self.client.mapping, peer.mapping)
        self.assertIn(self.client.mapping, proposals)
        self.assertEqual(self.host.stored_data[self.client.mapping_key], self.client.mapping)
        # The losing client's different local library blocks its unavailable rows; it cannot reroll.
        self.assertNotEqual(self.client.assignment_ready, peer.assignment_ready)

    async def test_reconnect_restores_mapping_and_new_client_needs_no_local_mapping_file(self):
        await self.assigned()
        fingerprint = self.client.mapping_hash
        await self.client.disconnect()
        await self.assigned()
        self.assertEqual(self.client.mapping_hash, fingerprint)
        await self.client.shutdown()
        self.client = RocksmithContext(password="test-password")
        self.client.username = "RocksmithPlayer"
        await self.join()
        await wait_until(lambda: self.client.mapping_confirmed)
        self.assertEqual(self.client.mapping_hash, fingerprint)
        self.assertFalse(self.client.assignment_ready)
        self.assertIn("Catalog required", self.client.songs_text())
        await self.reload_catalog(make_catalog())
        self.assertTrue(self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, fingerprint)

    async def test_library_changes_never_reshuffle_existing_mapping(self):
        await self.assigned()
        original = self.client.mapping
        expanded = Catalog(make_catalog().records + make_catalog(offset=100).records, True)
        await self.reload_catalog(expanded)
        self.assertTrue(self.client.assignment_ready)
        self.assertEqual(self.client.mapping, original)
        await self.reload_catalog(make_catalog(offset=100))
        self.assertFalse(self.client.assignment_ready)
        self.assertIn("unresolved", self.client.songs_text())
        self.assertEqual(self.client.mapping, original)
        self.assertEqual(self.host.stored_data[self.client.mapping_key], original)

    async def test_exclusions_and_insufficient_pool_recovery(self):
        data = self.host.slot_data[1]
        data["excluded_song_keys"] = ["Song01", "Song02"]
        data["excluded_arrangement_ids"] = [f"{3:032X}"]
        self.client.catalog = make_catalog(10)
        await self.join()
        await wait_until(lambda: self.client.mapping_error is not None)
        self.assertNotIn(self.client.mapping_key, self.host.stored_data)
        await self.reload_catalog(make_catalog(20))
        self.assertTrue(self.client.assignment_ready)
        self.assertFalse({row["song_key"] for row in self.client.mapping["assignments"]} & {"Song01", "Song02"})
        self.assertNotIn(f"{3:032X}", {row["persistent_id"] for row in self.client.mapping["assignments"]})

    async def test_incomplete_catalog_reload_preserves_mapping_but_blocks_availability(self):
        await self.assigned()
        original = self.client.mapping
        await self.reload_catalog(Catalog(make_catalog().records, False))
        self.assertFalse(self.client.assignment_ready)
        self.assertIn("incomplete", self.client.catalog_error)
        self.assertEqual(self.client.mapping, original)
        self.assertEqual(self.host.stored_data[self.client.mapping_key], original)

    async def test_unexpected_server_replacement_blocks_progress(self):
        await self.assigned()
        original = self.client.mapping
        # Use the real DataStorage handler, as another authenticated client could.
        await self.client.send_msgs([{"cmd": "Set", "key": self.client.mapping_key, "default": None,
                                     "operations": [{"operation": "replace", "value": {"bad": True}}],
                                     "want_reply": True}])
        await wait_until(lambda: self.client.mapping_error is not None)
        self.assertFalse(self.client.assignment_ready)
        self.assertEqual(self.client.mapping, original)

    async def test_real_apsave_reload_restores_mapping_and_items_after_server_restart(self):
        await self.assigned()
        await self.give_unlock()
        fingerprint = self.client.mapping_hash
        saved = Path(self.directory.name) / "assignment.apsave"
        # Exercise AP's actual save encoder/loader; disable only its periodic background thread.
        self.host.saving = True
        self.host.save_filename = str(saved)
        self.assertTrue(self.host.save(now=True))
        self.host.exit_event.set()
        port = self.listener.sockets[0].getsockname()[1]
        previous = self.client.server
        self.listener.close()
        await self.listener.wait_closed()
        restored = Context("127.0.0.1", port, None, "test-password", 1, 10, True)
        restored.load(str(self.seed))
        restored.save_filename = str(saved)
        with patch.object(restored, "_start_async_saving"):
            restored.init_save(True)
        self.host = restored
        self.host.server = websockets.serve(partial(server, ctx=self.host), "127.0.0.1", port)
        self.listener = await self.host.server
        await wait_until(lambda: self.client.server is not None and self.client.server is not previous
                         and self.client.assignment_ready)
        self.assertEqual(self.client.mapping_hash, fingerprint)
        self.assertEqual(self.client.song_unlocks, 1)
        self.assertEqual(self.host.stored_data[self.client.mapping_key], self.client.mapping)
        self.assertEqual(digest(self.host.stored_data[self.client.mapping_key]), fingerprint)

    async def test_tuning_filter_persists_across_reconnect_and_changed_catalog_blocks_without_reroll(self):
        data = self.host.slot_data[1]
        data['schema_version'] = 2
        data['tuning_filter'] = 'standard_only'
        records = [row.to_dict() for row in make_catalog().records]
        for index, row in enumerate(records):
            row['tuning'] = [0]*6 if index < 10 else [-2,0,0,0,0,0]
        self.client.catalog = Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':records})
        await self.assigned()
        original = self.client.mapping
        fingerprint = digest(original)
        self.assertTrue(all(row['tuning']==[0]*6 for row in original['assignments']))
        await self.client.disconnect()
        await wait_until(lambda: not self.host.clients[0][1])
        await self.assigned()
        self.assertEqual(digest(self.client.mapping),fingerprint)
        assigned_id = original['assignments'][0]['persistent_id']
        for row in records:
            if row['persistent_id'] == assigned_id:
                row['tuning'] = [-2,0,0,0,0,0]
        await self.reload_catalog(Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':records}))
        self.assertFalse(self.client.assignment_ready)
        self.assertEqual(self.host.stored_data[self.client.mapping_key], original)
        self.assertEqual(digest(self.client.mapping),fingerprint)

    async def test_old_catalog_cannot_write_restricted_room_mapping(self):
        self.host.slot_data[1]['tuning_filter'] = 'standard_only'
        await self.join()
        await wait_until(lambda: self.client.mapping_error is not None)
        self.assertIn('rescan',self.client.mapping_error)
        self.assertNotIn(self.client.mapping_key,self.host.stored_data)

    async def test_legacy_room_rejoins_without_slot_data_or_mapping_migration(self):
        data = self.host.slot_data[1]
        data['schema_version'] = 1
        data.pop('tuning_filter',None)
        data.pop('allowed_paths',None)
        data.pop('allowed_variants',None)
        await self.assigned()
        original = self.client.mapping
        self.assertTrue(all('tuning' not in row for row in original['assignments']))
        self.assertNotIn('tuning_filter',self.client.slot_data)
        await self.client.disconnect()
        await wait_until(lambda: not self.host.clients[0][1])
        await self.assigned()
        self.assertEqual(self.client.mapping,original)

    async def test_primary_lead_filter_restores_and_changed_variant_does_not_reroll(self):
        data = self.host.slot_data[1]
        data['allowed_paths'] = ['lead']
        data['allowed_variants'] = ['primary']
        records = [row.to_dict() for row in make_catalog(30).records]
        for index,row in enumerate(records):
            if index>=10 and index<20:
                row.update(route_mask=2,path_lead=0,path_rhythm=1)
            elif index>=20:
                row['represent']=0
        self.client.catalog = Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':records})
        await self.assigned()
        original = self.client.mapping
        self.assertTrue(all(row['route']=='Lead' and row['variant']=='primary' for row in original['assignments']))
        await self.client.disconnect()
        await wait_until(lambda: not self.host.clients[0][1])
        await self.assigned()
        self.assertEqual(self.client.mapping,original)
        selected=original['assignments'][0]['persistent_id']
        for row in records:
            if row['persistent_id']==selected: row['represent']=0
        await self.reload_catalog(Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':records}))
        self.assertFalse(self.client.assignment_ready)
        self.assertEqual(self.host.stored_data[self.client.mapping_key],original)

    async def test_insufficient_primary_lead_pool_does_not_save_partial_mapping(self):
        self.host.slot_data[1]['allowed_paths']=['lead']
        self.host.slot_data[1]['allowed_variants']=['primary']
        records=[row.to_dict() for row in make_catalog().records]
        for row in records[2:]: row['represent']=0
        self.client.catalog=Catalog.from_dict({'schema_version':1,'complete':True,'arrangements':records})
        await self.join()
        await wait_until(lambda:self.client.mapping_error is not None)
        self.assertIn('Need 10',self.client.mapping_error)
        self.assertNotIn(self.client.mapping_key,self.host.stored_data)

    async def test_existing_schema_two_room_reconnects_without_new_filter_defaults(self):
        self.host.slot_data[1]['schema_version']=2
        self.host.slot_data[1].pop('allowed_paths')
        self.host.slot_data[1].pop('allowed_variants')
        await self.assigned()
        original=self.client.mapping
        self.assertNotIn('allowed_variants',original)
        self.assertNotIn('allowed_paths',self.client.slot_data)
        await self.client.disconnect()
        await wait_until(lambda:not self.host.clients[0][1])
        await self.assigned()
        self.assertEqual(self.client.mapping,original)
