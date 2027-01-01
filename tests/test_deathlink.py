"""Received deaths invalidate only a current claim; results/awards stay immutable."""
from copy import deepcopy
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from CommonClient import process_server_cmd
from test.general import setup_multiworld
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.client.client import RocksmithContext, validate_slot_data
from worlds.rocksmith.client.gameplay import GameplayRuntime, GameplayStore
from test_gameplay import SCOPE, ROWS, PID, hello, snapshot, result
from test_accuracy import accuracy_data


class DeathLinkAttemptTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'deathlink.sqlite3'
        chart = SimpleNamespace(song_length_s=1.5)
        self.ctx = SimpleNamespace(server=SimpleNamespace(socket=SimpleNamespace(open=True)), slot=1,
            mapping_key=SCOPE[0], mapping_hash=SCOPE[1], gameplay_mapping_hash=SCOPE[1],
            mapping={'assignments': ROWS}, unlocked_song_locations={101},
            catalog=SimpleNamespace(resolve=lambda _: SimpleNamespace(status='resolved', matches=[chart])))
        self.runtime = GameplayRuntime(self.ctx, self.path)
        self.addCleanup(lambda: self.runtime.store.close())
        allowed = [{**ROWS[0], 'accuracy_stars': [{'location_id': 201, 'threshold_bps': 6000}],
                    'goal_accuracy_stars': [{'location_id': 201, 'threshold_bps': 6000}]}]
        self.runtime.gate.authorization = lambda: (SCOPE, allowed)
        self.allowed = allowed
        self.runtime.observe({**hello(), 'capabilities': ['attempt_status_v1']})
        self.runtime.observe(snapshot())

    def arm(self, attempt=1, menu='LearnASong_Game'):
        message = snapshot(attempt, 1000 * attempt, open=True, menu=menu)
        self.runtime.observe(message)
        return message

    def test_playing_and_paused_death_blocks_all_rewards_and_updates_hud(self):
        for attempt, menu in ((1, 'LearnASong_Game'), (2, 'LearnASong_Pause')):
            with self.subTest(menu=menu):
                message = self.arm(attempt, menu)
                self.assertTrue(self.runtime.receive_deathlink())
                self.assertFalse(self.runtime.receive_deathlink())
                hud = self.runtime.attempt_status(message)
                self.assertEqual((hud['state'], hud['reason']), ('invalid', 'deathlink'))
                self.runtime.observe(result(attempt, attempt, **accuracy_data(95)))
                self.assertFalse(self.runtime.store.result_checks('native-a', attempt))
                self.assertFalse(self.runtime.store.goal_checks(SCOPE))
                self.assertEqual(self.runtime.store.claim('native-a', attempt)['invalid'], 'DeathLink received')
                self.runtime.observe(snapshot(attempt, 3000 * attempt))

    def test_menu_deaths_do_not_bank_and_fresh_attempt_restores_eligibility(self):
        self.assertFalse(self.runtime.receive_deathlink())
        self.arm()
        self.assertTrue(self.runtime.receive_deathlink())
        self.runtime.observe(snapshot(1, 1500))
        self.assertFalse(self.runtime.receive_deathlink())
        message = self.arm(2)
        self.assertEqual(self.runtime.attempt_status(message)['state'], 'valid')
        self.runtime.observe(result(1, 2, **accuracy_data(95)))
        self.assertEqual(self.runtime.store.result_checks('native-a', 1), {101, 201})

    def test_results_first_stale_snapshot_and_late_old_result_do_not_poison_next_attempt(self):
        self.arm()
        finished = result(1, 1, **accuracy_data(95))
        self.runtime.observe(finished)
        self.assertFalse(self.runtime.receive_deathlink())
        self.arm()  # A stale open snapshot for a settled attempt cannot reopen it.
        self.assertFalse(self.runtime.receive_deathlink())
        self.arm(2)
        self.runtime.observe(finished)  # Prior result replay must not close attempt two.
        self.assertTrue(self.runtime.receive_deathlink())
        self.assertEqual(self.runtime.store.result_checks('native-a', 1), {101, 201})
        self.runtime.observe(finished)
        self.assertEqual(self.runtime.store.result_checks('native-a', 1), {101, 201})

    def test_persisted_death_survives_store_reopen_and_telemetry_reconnect(self):
        self.arm()
        self.runtime.receive_deathlink()
        self.runtime.store.close()
        self.runtime.store = GameplayStore(self.path)
        self.runtime.gate.store = self.runtime.store
        self.runtime.observe({**hello(), 'capabilities': ['attempt_status_v1']})
        message = self.arm()
        self.assertEqual(self.runtime.attempt_status(message)['reason'], 'deathlink')
        self.runtime.observe(result(**accuracy_data(95)))
        self.assertFalse(self.runtime.store.checks(SCOPE))
        self.assertFalse(self.runtime.store.goal_checks(SCOPE))

    def test_other_room_or_unclaimed_attempt_is_not_invalidated(self):
        self.arm()
        self.ctx.mapping_key = 'other-room'
        self.assertFalse(self.runtime.receive_deathlink())
        self.ctx.mapping_key = SCOPE[0]
        self.runtime.gate.active_attempt = ('native-a', 99)
        self.assertFalse(self.runtime.receive_deathlink())
        self.assertIsNone(self.runtime.store.claim('native-a', 1)['invalid'])

    def test_below_minimum_fails_but_equal_and_above_pass_without_revoking_checks(self):
        self.allowed[0]['death_link_minimum_bps'] = 6000
        for attempt, hits, expected in ((1, 59, set()), (2, 60, {101, 201}), (3, 61, {101, 201})):
            self.arm(attempt)
            self.runtime.gate.observe(result(attempt, attempt, **accuracy_data(hits)))
            self.assertEqual(self.runtime.store.checks(SCOPE), expected)
            self.assertEqual(self.runtime.store.goal_checks(SCOPE), expected)
            decision = self.runtime.store.connection.execute(
                'SELECT reason FROM completion_decisions WHERE session=? AND event=?', ('native-a', attempt)).fetchone()[0]
            self.assertEqual(decision, 'Accuracy below DeathLink minimum' if hits < 60 else 'accepted')
            self.runtime.observe(snapshot(attempt, 3000 * attempt))

    def test_unusable_accuracy_fails_without_triggering_a_death_and_invalid_attempts_never_echo(self):
        self.allowed[0]['death_link_minimum_bps'] = 6000
        self.arm()
        decision = self.runtime.gate.observe(result(**accuracy_data(59, accuracy_usable=False)))
        self.assertEqual(decision[0], 'DeathLink minimum accuracy could not be verified')
        self.assertFalse(self.runtime.store.checks(SCOPE))
        self.runtime.observe(snapshot(1, 1500))
        self.arm(2)
        self.runtime.receive_deathlink()
        decision = self.runtime.gate.observe(result(2, 2, **accuracy_data(0)))
        self.assertEqual(decision[0], 'DeathLink received')

    def test_authorization_freezes_threshold_only_when_link_and_stars_are_enabled(self):
        self.ctx.assignment_ready = True
        self.ctx.checked_locations = set()
        for enabled, stars, expected in ((False, 3, None), (True, 0, None), (True, 3, 6000)):
            self.ctx.slot_data = setup_multiworld(RocksmithWorld, seed=12380, options={
                'song_check_count': 1, 'death_link': enabled, 'accuracy_stars': stars,
            }).worlds[1].fill_slot_data()
            _, allowed = self.runtime.authorization()
            self.assertEqual(allowed[0]['death_link_minimum_bps'], expected)


class DeathLinkClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ctx = RocksmithContext()
        self.ctx.slot_data = setup_multiworld(RocksmithWorld, seed=12380,
                                             options={'death_link': True}).worlds[1].fill_slot_data()
        self.ctx.gameplay = SimpleNamespace(receive_deathlink=Mock(return_value=True), wakeup=asyncio.Event())

    async def asyncTearDown(self):
        self.ctx.gameplay = None
        await self.ctx.shutdown()

    async def test_enabled_disabled_old_room_and_invalid_options(self):
        data = self.ctx.slot_data
        self.assertTrue(validate_slot_data(data)['death_link'])
        for value in (None, 1, 'true'):
            with self.assertRaises(ValueError):
                validate_slot_data({**data, 'death_link': value})
        missing = deepcopy(data)
        missing.pop('death_link')
        with self.assertRaises(ValueError):
            validate_slot_data(missing)
        old = {**missing, 'schema_version': 10}
        validate_slot_data(old)
        self.ctx.slot_data = old
        self.ctx.on_deathlink({'source': 'Peer', 'time': 10})
        self.ctx.slot_data = {**data, 'death_link': False}
        self.ctx.on_deathlink({'source': 'Peer', 'time': 11})
        self.ctx.gameplay.receive_deathlink.assert_not_called()

    async def test_duplicate_out_of_order_and_malformed_events_never_echo(self):
        self.ctx.send_death = Mock(side_effect=AssertionError('Receive-only must not echo'))
        for message in ({}, {'source': 'Peer', 'time': True}, {'source': 'Peer', 'time': float('nan')},
                        {'source': '', 'time': 10}, {'source': 'Peer', 'time': 10, 'cause': 1}):
            self.ctx.on_deathlink(message)
        self.ctx.gameplay.receive_deathlink.assert_not_called()
        first = {'source': 'Peer', 'time': 20, 'cause': 'Peer died'}
        self.ctx.on_deathlink(first)
        self.ctx.on_deathlink({'source': 'Peer', 'time': 21})
        self.ctx.on_deathlink(first)
        self.assertEqual(self.ctx.gameplay.receive_deathlink.call_count, 2)
        self.ctx.send_death.assert_not_called()
        await process_server_cmd(self.ctx, {'cmd': 'Bounced', 'tags': ['DeathLink'], 'data': first})
        self.assertEqual(self.ctx.gameplay.receive_deathlink.call_count, 2)
