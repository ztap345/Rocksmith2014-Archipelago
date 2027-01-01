"""Real AP/TCP re-roll accounting, races and restart recovery."""
import asyncio
from copy import deepcopy
from functools import partial
from pathlib import Path
from unittest.mock import patch
import websockets

from MultiServer import Context, register_location_checks, server
from worlds.rocksmith.client.client import RocksmithContext
from worlds.rocksmith.client.rerolls import checks_for_song
from test_accuracy import accuracy_data
from test_client import wait_until
from test_gameplay import snapshot
from test_gameplay_server import GameplayServerTestBase
from test_paths import path_catalog


class RerollServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yaml = ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                   '  song_check_count: 2\n  starting_song_count: 2\n  accuracy_stars: 3\n'
                   '  path_unlock_mode: separate\n  allowed_paths: [lead, rhythm, bass]\n'
                   '  reroll_starting_points: 5\n  reroll_points_per_check: 2\n'
                   '  reroll_cost: 2\n  reroll_partial_cost: 4\n')

    def gameplay_catalog(self):
        return path_catalog(5)

    async def command(self, words, client=None):
        lines = []
        await (client or self.client).rerolls.command(words, lines.append)
        return '\n'.join(lines)

    async def buy(self, number=1, client=None):
        await self.command(str(number), client)
        return await self.command(f'{number} confirm', client)

    async def baseline(self, attempt):
        await self.bridge.emit(snapshot(attempt, attempt * 300000, open=False))
        await wait_until(lambda: self.runtime.gate.previous_scope ==
                         (self.client.mapping_key, self.client.gameplay_mapping_hash)
                         and self.runtime.gate.previous_id == attempt)

    async def test_purchase_invalidates_old_attempt_and_keeps_stable_ledger(self):
        old = deepcopy(self.row())
        scope = self.runtime.authorization()[0]
        await self.start_attempt(1, old['persistent_id'])
        self.assertIn('Cost: 2', await self.command('1'))
        self.assertEqual(self.row(), old)  # Preview does not buy or reveal a replacement.
        self.assertIn('Points remaining: 3', await self.command('1 confirm'))
        self.assertNotEqual(self.row()['song_key'], old['song_key'])
        self.assertEqual(self.runtime.authorization()[0], scope)
        await self.finish(1, old['persistent_id'], 1, **accuracy_data(100))
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertIn('Preview is missing', await self.command('1 confirm'))
        await self.baseline(1)
        await self.start_attempt(2, self.row()['persistent_id'])
        await self.finish(2, self.row()['persistent_id'], 2, **accuracy_data(75))
        await wait_until(lambda: self.row()['location_id'] in self.client.checked_locations)
        await self.client.rerolls.sync_earnings()
        self.assertEqual(self.client.rerolls.balance, 9)  # Completion + two stars, once each.
        self.assertEqual(len(self.runtime.store.checks(scope)), 3)

    async def test_partial_carries_checks_and_replay_cannot_farm_points(self):
        pid = self.row()['persistent_id']
        await self.start_attempt(1, pid)
        await self.finish(1, pid, 1, **accuracy_data(75))
        await wait_until(lambda: self.row()['location_id'] in self.client.checked_locations)
        await self.client.rerolls.sync_earnings()
        before = set(self.client.checked_locations)
        self.assertEqual(self.client.rerolls.balance, 11)
        await wait_until(lambda: self.row()['location_id'] in self.client.goals.checks)
        goal_proof = set(self.client.goals.checks)
        self.assertIn('Cost: 4', await self.command('1'))
        await self.command('1 confirm')
        self.assertEqual(self.client.checked_locations, before)
        self.assertEqual(self.client.rerolls.balance, 7)
        self.assertEqual(self.client.goals.checks, goal_proof)
        await self.baseline(1)
        await self.start_attempt(2, self.row()['persistent_id'])
        await self.finish(2, self.row()['persistent_id'], 2, **accuracy_data(75))
        await self.client.rerolls.sync_earnings()
        self.assertEqual(self.client.rerolls.balance, 7)
        await self.baseline(2)
        await self.start_attempt(3, self.row()['persistent_id'])
        await self.finish(3, self.row()['persistent_id'], 3, **accuracy_data(95))
        checks = checks_for_song(self.client.slot_data, 1)
        await wait_until(lambda: checks <= self.client.checked_locations)
        await self.client.rerolls.sync_earnings()
        self.assertEqual(self.client.rerolls.balance, 9)
        self.assertIn('fully cleared', await self.buy())

    async def test_collection_earns_nothing_and_pending_other_song_survives_purchase(self):
        collected = checks_for_song(self.client.slot_data, 2)
        register_location_checks(self.host, 0, 1, collected)
        await wait_until(lambda: collected <= self.client.checked_locations)
        await self.client.rerolls.sync_earnings()
        self.assertEqual(self.client.rerolls.balance, 5)
        self.assertIn('fully cleared', await self.command('2'))
        self.assertIn('Points remaining: 3', await self.buy())
        self.assertTrue(collected <= self.client.checked_locations)

    async def test_pending_target_blocks_and_other_receipts_are_not_lost(self):
        # Suppress network reporting so the local durable receipts remain pending.
        with patch.object(self.client, 'check_locations', return_value=set()):
            pid = self.row(1)['persistent_id']
            await self.start_attempt(1, pid)
            await self.finish(1, pid, 1, **accuracy_data(75))
            pending = self.runtime.pending_checks()
            self.assertEqual(len(pending), 3)
            self.assertIn('pending AP checks', await self.command('2'))
            self.assertIn('Points remaining', await self.buy(1))
            self.assertEqual(self.runtime.pending_checks(), pending)
        await self.runtime.flush()
        await wait_until(lambda: pending <= self.client.checked_locations)

    async def test_concurrent_clients_purchase_one_revision_and_recover_lost_reply(self):
        other = RocksmithContext(password='test-password', catalog=self.gameplay_catalog())
        other.username = 'RocksmithPlayer'
        # Both contexts use CommonClient's machine identifier for this slot.
        try:
            await other.connect(self.address)
            await wait_until(lambda: other.assignment_ready)
            await self.command('1')
            await self.command('1', other)
            original = self.client.rerolls.request
            async def lose_reply(message):
                value = await original(message)
                if message['cmd'] == 'Set' and ':purchase:' in message['key']:
                    raise TimeoutError()
                return value
            with patch.object(self.client.rerolls, 'request', side_effect=lose_reply):
                await asyncio.gather(self.command('1 confirm'), self.command('1 confirm', other))
            await self.client.disconnect()
            await self.join()
            await wait_until(lambda: self.client.assignment_ready and other.rerolls.revision == 1)
            self.assertEqual(self.client.rerolls.revision, 1)
            self.assertEqual(self.client.rerolls.balance, 3)
            self.assertEqual(other.mapping, self.client.mapping)
            self.assertEqual(other.rerolls.balance, 3)
        finally:
            await other.shutdown()

    async def test_server_save_reload_restores_purchase_balance_and_mapping(self):
        pid = self.row()['persistent_id']
        await self.start_attempt(1, pid)
        await self.finish(1, pid, 1, **accuracy_data(75))
        await wait_until(lambda: self.row()['location_id'] in self.client.checked_locations)
        await self.buy()
        expected = deepcopy(self.client.mapping)
        saved = Path(self.directory.name) / 'rerolls.apsave'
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
        self.assertEqual(self.client.mapping, expected)
        await self.client.rerolls.sync_earnings()
        self.assertEqual(self.client.rerolls.balance, 7)
        self.assertEqual(self.client.rerolls.revision, 1)

    async def test_other_active_song_can_finish_and_insufficient_funds_do_not_buy(self):
        pid = self.row(1)['persistent_id']
        await self.start_attempt(1, pid)
        await self.buy(1)
        self.assertIsNone(self.runtime.store.claim('native-a', 1)['invalid'])
        await self.finish(1, pid, 1, **accuracy_data(75))
        await wait_until(lambda: self.row(1)['location_id'] in self.client.checked_locations)
        # Spend down without playing or duplicating checks on the replacements.
        await self.buy(1)
        await self.buy(1)
        await self.buy(1)
        await self.buy(1)
        revision = self.client.rerolls.revision
        self.assertEqual(self.client.rerolls.balance, 1)
        self.assertIn('Not enough', await self.buy(1))
        self.assertEqual(self.client.rerolls.revision, revision)

    async def test_schema_seven_room_keeps_immutable_mapping_and_has_no_rerolls(self):
        await self.client.disconnect()
        self.host.stored_data.clear()  # A schema-7 room, rather than an edited schema-8 save.
        data = self.host.slot_data[1]
        data['schema_version'] = 7
        data.pop('death_link')
        data.pop('progressive_path_unlocks')
        for field in ('reroll_starting_points', 'reroll_points_per_check', 'reroll_cost', 'reroll_partial_cost'):
            data.pop(field)
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertIn('newly generated room', await self.command('1'))
        self.assertEqual(self.client.mapping['schema_version'], 2)

    async def test_purchase_history_replay_preserves_attempt_started_after_purchase(self):
        await self.buy()
        await self.baseline(0)
        pid = self.row()['persistent_id']
        await self.start_attempt(1, pid)
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertIsNone(self.runtime.store.claim('native-a', 1)['invalid'])
        await self.finish(1, pid, 1, **accuracy_data(75))
        await wait_until(lambda: self.row()['location_id'] in self.client.checked_locations)
        await self.client.rerolls.sync_earnings()
        self.assertEqual(self.client.rerolls.balance, 9)
