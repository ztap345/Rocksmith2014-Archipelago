import asyncio
from copy import deepcopy
from functools import partial
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, patch

import CommonClient
from CommonClient import process_server_cmd
from MultiServer import Context, server, send_items_to, send_new_items
from NetUtils import NetworkItem, ClientStatus
from test.general import setup_multiworld
import websockets
from worlds.rocksmith import RocksmithWorld
from worlds.rocksmith.items import ITEM_NAME_TO_ID

from worlds.rocksmith.client.client import RocksmithContext, validate_address, validate_slot_data

ROOT = Path(__file__).resolve().parents[1]
from legacy_fixture import linear_seed, linear_slot_data


def slot_data():
    return linear_slot_data(setup_multiworld(RocksmithWorld, seed=12345).worlds[1].fill_slot_data())


async def wait_until(predicate, seconds=5):
    async with asyncio.timeout(seconds):
        while not predicate():
            await asyncio.sleep(0.01)


class SlotDataTests(unittest.TestCase):
    def test_generated_slot_data_validates_without_mutating_input(self):
        original = slot_data()
        validated = validate_slot_data(original)
        self.assertEqual(validated, original)
        validated["checks"][0]["name"] = "changed"
        self.assertEqual(original["checks"][0]["name"], "Song Check 01")

    def test_invalid_schema_and_check_definitions_fail_closed(self):
        original = slot_data()
        for field, value in (("schema_version", True), ("schema_version", 12), ("assignment_seed", "bad"),
                             ("tuning_filter", "drop_only"), ("tuning_filter", True),
                             ("checks", []), ("rr_invalidates_attempt", False), ("goal_location_id", 123),
                             ("excluded_song_keys", [1]), ("excluded_arrangement_ids", ["bad"])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_slot_data({**original, field: value})
        for field, value in (("location_id", True), ("location_id", 42), ("required_song_unlocks", 1),
                             ("name", "Other"), ("type", "time")):
            changed = deepcopy(original)
            changed["checks"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_slot_data(changed)

    def test_addresses_keep_credentials_out_of_logged_connection_urls(self):
        for address in ("127.0.0.1:38281", "wss://example.com:443", "archipelago://localhost:38281"):
            self.assertEqual(validate_address(address), address)
        for address in ("", "ws://", "http://example.com", "ws://user:secret@localhost:38281",
                        "localhost:0", "localhost:65536", "localhost:wrong"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                validate_address(address)


class ClientStateTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ctx = RocksmithContext()
        self.ctx.slot = 1
        self.ctx.auth = "RocksmithPlayer"
        self.ctx.on_package("Connected", {"slot_data": slot_data()})

    async def asyncTearDown(self):
        await self.ctx.shutdown()

    async def test_indexed_replays_do_not_multiply_unlocks(self):
        unlock = [ITEM_NAME_TO_ID["Song Unlock"], -1, 0, 1]
        packet = {"cmd": "ReceivedItems", "index": 0, "items": [unlock, unlock]}
        self.assertIsNone(self.ctx.available_checks)
        await process_server_cmd(self.ctx, packet)
        self.assertEqual(self.ctx.song_unlocks, 2)
        self.assertEqual(self.ctx.available_checks, 3)
        await process_server_cmd(self.ctx, packet)
        self.assertEqual(self.ctx.song_unlocks, 2)
        with patch.object(self.ctx, "send_msgs", new_callable=AsyncMock) as send:
            await process_server_cmd(self.ctx, {"cmd": "ReceivedItems", "index": 1, "items": [unlock]})
            send.assert_awaited_once_with([{"cmd": "Sync"}])
        self.assertEqual(self.ctx.song_unlocks, 2)

    async def test_unknown_items_and_goal_items_do_not_unlock_songs(self):
        await process_server_cmd(self.ctx, {"cmd": "ReceivedItems", "index": 0,
                                           "items": [[999, -1, 0, 0], [ITEM_NAME_TO_ID["Encore Clear"], -1, 0, 1]]})
        self.assertEqual(self.ctx.available_checks, 1)
        self.assertFalse(self.ctx.finished_game)
        self.assertFalse(self.ctx.locations_checked)

    async def test_disconnect_clears_visible_progress_until_resync(self):
        await process_server_cmd(self.ctx, {"cmd": "ReceivedItems", "index": 0,
                                           "items": [[ITEM_NAME_TO_ID["Song Unlock"], -1, 0, 1]]})
        self.ctx.reset_server_state()
        self.assertIsNone(self.ctx.slot_data)
        self.assertIsNone(self.ctx.available_checks)
        self.assertEqual(self.ctx.song_unlocks, 0)
        self.assertFalse(self.ctx.items_synced)

    async def test_incompatible_slot_data_disables_progress(self):
        self.ctx.on_package("Connected", {"slot_data": {"schema_version": 99}})
        self.ctx.items_synced = True
        self.assertIsNone(self.ctx.available_checks)
        self.assertIn("Incompatible slot data", self.ctx.status_text())


class APServerTestBase(unittest.IsolatedAsyncioTestCase):
    """Real AP server + real CommonClient, with no game or graphical window."""

    @classmethod
    def setUpClass(cls):
        cls.directory = TemporaryDirectory()
        try:
            players = ROOT / "examples"
            if getattr(cls, "player_yamls", None) or getattr(cls, "player_yaml", None):
                players = Path(cls.directory.name) / "Players"
                players.mkdir()
                yamls = getattr(cls, "player_yamls", None) or {"Rocksmith.yaml": cls.player_yaml}
                for name, content in yamls.items():
                    (players / name).write_text(content, encoding="utf-8")
            result = subprocess.run([
                sys.executable, str(ROOT / "tools" / "dev.py"), "--archipelago",
                str(Path(CommonClient.__file__).parent), "generate", "--players", str(players),
                "--output", cls.directory.name,
            ], capture_output=True, text=True, timeout=60)
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
            cls.seed = next(Path(cls.directory.name).glob("AP_*.zip"))
            if not getattr(cls, 'modern_progression', False):
                linear_seed(cls.seed)
        except BaseException:
            cls.directory.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    async def asyncSetUp(self):
        self.host = Context("127.0.0.1", 0, None, "test-password", 1, 10, True)
        self.host.load(str(self.seed))
        self.host.init_save(False)
        self.host.server = websockets.serve(partial(server, ctx=self.host), "127.0.0.1", 0)
        self.listener = await self.host.server
        self.address = f"127.0.0.1:{self.listener.sockets[0].getsockname()[1]}"
        self.client = RocksmithContext(password="test-password")
        self.client.username = "RocksmithPlayer"
        self.client.starting_reconnect_delay = 0.05
        self.client.current_reconnect_delay = 0.05

    async def asyncTearDown(self):
        await self.client.shutdown()
        self.host.exit_event.set()
        self.listener.close()
        await self.listener.wait_closed()

    async def join(self):
        await self.client.connect(self.address)
        await wait_until(lambda: self.client.available_checks is not None)

    async def give_unlock(self):
        send_items_to(self.host, 0, 1, NetworkItem(ITEM_NAME_TO_ID["Song Unlock"], -1, 0, 1))
        send_new_items(self.host)
        await wait_until(lambda: self.client.song_unlocks == 1)


class ServerConnectionTests(APServerTestBase):
    async def test_authentication_slot_data_item_delivery_and_sync(self):
        await self.join()
        self.assertEqual(self.client.auth, "RocksmithPlayer")
        self.assertEqual(self.client.available_checks, 1)
        self.assertEqual(self.client.slot_data, json.loads(json.dumps(self.host.slot_data[1])))
        await self.give_unlock()
        history = asyncio.Event()
        original = self.client.on_package

        def observe(cmd, args):
            original(cmd, args)
            if cmd == "ReceivedItems":
                history.set()

        with patch.object(self.client, "on_package", side_effect=observe):
            await self.client.send_msgs([{"cmd": "Sync"}])
            await asyncio.wait_for(history.wait(), 3)
        self.assertEqual(self.client.song_unlocks, 1)
        self.assertEqual(self.client.available_checks, 2)
        self.assertFalse(self.host.location_checks[0, 1])
        self.assertNotEqual(self.host.client_game_state[0, 1], ClientStatus.CLIENT_GOAL)

    async def test_automatic_reconnect_restores_history_without_duplicate_unlocks(self):
        await self.join()
        await self.give_unlock()
        previous = self.client.server
        await previous.socket.close()
        await wait_until(lambda: self.client.server is not None and self.client.server is not previous
                         and self.client.available_checks is not None)
        self.assertEqual(self.client.song_unlocks, 1)
        self.assertEqual(self.client.available_checks, 2)

    async def test_new_client_restores_items_from_server_history(self):
        await self.join()
        await self.give_unlock()
        await self.client.shutdown()
        self.client = RocksmithContext(password="test-password")
        self.client.username = "RocksmithPlayer"
        await self.join()
        self.assertEqual(self.client.song_unlocks, 1)
        self.assertEqual(self.client.available_checks, 2)

    async def test_wrong_slot_is_refused(self):
        self.client.username = "MissingSlot"
        await self.client.connect(self.address)
        await asyncio.wait_for(self.client.server_task, 4)
        self.assertIsNone(self.client.slot)
        self.assertTrue(self.client.disconnected_intentionally)
        self.assertEqual(self.client.input_requests, 0)
        self.assertIsNone(self.client.autoreconnect_task)

    async def answer_prompt(self, phase, response):
        await wait_until(lambda: self.client.input_requests == 1 and self.client.connection_phase == phase)
        # Same handoff as CommonClient.console_loop and GameManager.on_message.
        self.client.input_requests -= 1
        self.client.input_queue.put_nowait(response)

    async def test_standard_terminal_prompts_authenticate_password_and_slot(self):
        self.client.username = None
        self.client.password = None
        await self.client.connect(self.address)
        await self.answer_prompt("Awaiting room password", "test-password")
        await self.answer_prompt("Awaiting slot name", "RocksmithPlayer")
        await wait_until(lambda: self.client.available_checks == 1)
        self.assertEqual(self.client.auth, "RocksmithPlayer")

    async def test_room_without_password_prompts_only_for_slot(self):
        self.host.password = None
        self.client.username = None
        self.client.password = None
        await self.client.connect(self.address)
        await self.answer_prompt("Awaiting slot name", "RocksmithPlayer")
        await wait_until(lambda: self.client.available_checks == 1)
        self.assertEqual(self.client.input_requests, 0)

    async def test_wrong_password_prompts_for_retry_on_same_connection(self):
        self.client.password = "wrong-password"
        await self.client.connect(self.address)
        await self.answer_prompt("Awaiting room password", "test-password")
        await wait_until(lambda: self.client.available_checks == 1)
        self.assertEqual(self.client.input_requests, 0)

    async def test_disconnect_during_prompt_does_not_hang(self):
        self.client.password = None
        await self.client.connect(self.address)
        await wait_until(lambda: self.client.input_requests == 1)
        await asyncio.wait_for(self.client.disconnect(), 3)
        self.assertIsNone(self.client.server)
        self.assertEqual(self.client.input_requests, 0)
        self.assertIsNone(self.client.autoreconnect_task)

    async def test_shutdown_during_prompt_does_not_hang(self):
        self.client.password = None
        await self.client.connect(self.address)
        await wait_until(lambda: self.client.input_requests == 1)
        await asyncio.wait_for(self.client.shutdown(), 3)
        self.assertIsNone(self.client.server)
        self.assertEqual(self.client.input_requests, 0)

    async def test_server_with_unsupported_slot_schema_connects_but_disables_progress(self):
        self.host.slot_data[1]["schema_version"] = 99
        await self.client.connect(self.address)
        await wait_until(lambda: self.client.slot_error is not None)
        self.assertIsNone(self.client.available_checks)
        self.assertIn("Incompatible slot data", self.client.status_text())
