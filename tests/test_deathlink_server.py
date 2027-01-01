"""Linked deaths over actual AP networking with telemetry receipts and recovery."""
import time
import asyncio
from unittest.mock import Mock

from worlds.rocksmith.client.client import RocksmithContext
from test_assignments import make_catalog
from test_client import wait_until
from test_gameplay import snapshot
from test_gameplay_server import GameplayServerTestBase
from test_accuracy import accuracy_data


class DeathLinkServerTests(GameplayServerTestBase):
    modern_progression = True
    player_yamls = {
        'Receiver.yaml': ('name: RocksmithPlayer\ngame: Rocksmith 2014\nRocksmith 2014:\n'
                         '  song_check_count: 1\n  accuracy_stars: 3\n  death_link: true\n'),
        'Sender.yaml': 'name: Sender\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 1\n',
    }

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.addAsyncCleanup(super().asyncTearDown)
        self.peer = RocksmithContext(password='test-password', catalog=make_catalog(3))
        self.addAsyncCleanup(self.peer.shutdown)
        self.peer.auth = self.peer.username = 'Sender'
        self.peer.on_deathlink = Mock()
        await self.peer.connect(self.address)
        await wait_until(lambda: self.peer.assignment_ready)
        await self.peer.update_death_link(True)
        await wait_until(lambda: 'DeathLink' in self.host.clients[0][1][0].tags
                         and 'DeathLink' in self.host.clients[0][2][0].tags)

    async def asyncTearDown(self):
        pass  # Registered cleanups also run when peer setup fails.

    async def send_death(self):
        await self.peer.send_death('Sender test death')
        await wait_until(lambda: self.client.last_death_link == self.peer.last_death_link)

    async def test_paused_death_reconnect_same_attempt_rejects_then_fresh_attempt_counts(self):
        pid = self.row()['persistent_id']
        await self.start_attempt(1, pid)
        await self.bridge.emit(snapshot(1, 301500, pid=pid, open=True, menu='LearnASong_Pause'))
        await wait_until(lambda: self.runtime.gate.active_attempt == ('native-a', 1))
        await self.send_death()
        self.assertEqual(self.runtime.store.claim('native-a', 1)['invalid'], 'DeathLink received')
        await self.client.disconnect()
        await self.join()
        await wait_until(lambda: self.client.assignment_ready)
        self.assertIn('DeathLink', self.client.tags)
        await self.finish(1, pid, 1, **accuracy_data(95))
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertFalse(self.runtime.store.goal_checks((self.client.mapping_key, self.client.gameplay_mapping_hash)))
        self.assertEqual(self.client.rerolls.balance, self.client.slot_data['reroll_starting_points'])
        await self.baseline(1)
        await self.start_attempt(2, pid)
        await self.finish(2, pid, 2, **accuracy_data(95))
        await wait_until(lambda: self.client.finished_game)
        self.assertEqual(len(self.runtime.store.result_checks('native-a', 2)), 4)
        self.peer.on_deathlink.assert_not_called()

    async def test_below_minimum_sends_once_no_rewards_then_equal_threshold_passes(self):
        pid = self.row()['persistent_id']
        await self.start_attempt(1, pid)
        await self.finish(1, pid, 1, **accuracy_data(59))
        await wait_until(lambda: self.peer.on_deathlink.call_count == 1)
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertFalse(self.runtime.store.result_checks('native-a', 1))
        self.assertEqual(self.client.rerolls.balance, self.client.slot_data['reroll_starting_points'])
        from test_gameplay import result
        self.runtime.observe(result(1, 1, pid, **accuracy_data(59)))
        await asyncio.sleep(0)
        self.assertEqual(self.peer.on_deathlink.call_count, 1)
        await self.baseline(1)
        await self.start_attempt(2, pid)
        await self.finish(2, pid, 2, **accuracy_data(60))
        await wait_until(lambda: self.client.finished_game)
        self.assertEqual(len(self.runtime.store.result_checks('native-a', 2)), 2)
        self.assertEqual(self.peer.on_deathlink.call_count, 1)

    async def test_menu_death_duplicate_does_not_poison_new_attempt_or_accepted_result(self):
        await self.send_death()  # Currently at song options.
        first = {'time': self.peer.last_death_link, 'source': 'Sender', 'cause': 'Sender test death'}
        pid = self.row()['persistent_id']
        await self.start_attempt(1, pid)
        # An older duplicate still must not affect a later attempt after a second event.
        self.client.on_deathlink({'time': time.time(), 'source': 'Other', 'cause': 'Other death'})
        await self.baseline(1)
        await self.start_attempt(2, pid)
        await self.peer.send_msgs([{'cmd': 'Bounce', 'tags': ['DeathLink'], 'data': first}])
        await self.peer.send_msgs([{'cmd': 'Get', 'keys': ['deathlink-test-barrier']}])
        await wait_until(lambda: 'deathlink-test-barrier' in self.peer.stored_data)
        await self.finish(2, pid, 1, **accuracy_data(95))
        await wait_until(lambda: self.client.finished_game)
        earned = self.runtime.store.result_checks('native-a', 1)
        await self.send_death()  # Already committed result is not revoked.
        self.assertEqual(self.runtime.store.result_checks('native-a', 1), earned)
        self.assertTrue(self.client.finished_game)
        self.peer.on_deathlink.assert_not_called()
