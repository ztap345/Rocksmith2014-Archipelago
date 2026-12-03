"""Archipelago connection prototype. Launch with: python tools/dev.py client."""

import asyncio
from copy import deepcopy
import logging
import re
from urllib.parse import urlsplit

from CommonClient import ClientCommandProcessor, CommonContext
from Utils import async_start
from worlds.rocksmith.items import GAME, ITEM_NAME_TO_ID
from worlds.rocksmith.locations import LOCATION_NAME_TO_ID, MAX_SONG_CHECKS

logger = logging.getLogger("Client")


def validate_slot_data(data: object) -> dict:
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("Unsupported Rocksmith slot-data schema; expected version 1.")
    seed = data.get("assignment_seed")
    if not isinstance(seed, str) or not re.fullmatch(r"[0-9a-fA-F]{32}", seed):
        raise ValueError("Slot data is missing a valid assignment seed.")
    checks = data.get("checks")
    if not isinstance(checks, list) or not 1 <= len(checks) <= MAX_SONG_CHECKS:
        raise ValueError("Slot data must contain 1–50 completion checks.")
    for index, check in enumerate(checks, 1):
        name = f"Song Check {index:02d}"
        if (not isinstance(check, dict) or check.get("name") != name
                or type(check.get("location_id")) is not int or check["location_id"] != LOCATION_NAME_TO_ID[name]
                or check.get("type") != "completion" or type(check.get("required_song_unlocks")) is not int
                or check["required_song_unlocks"] != index - 1):
            raise ValueError(f"Invalid completion-check definition at position {index}.")
    if (type(data.get("goal_location_id")) is not int
            or data["goal_location_id"] != checks[-1]["location_id"]
            or data.get("rr_invalidates_attempt") is not True):
        raise ValueError("Slot data has an incompatible goal or Riff Repeater policy.")
    for field in ("excluded_song_keys", "excluded_arrangement_ids"):
        values = data.get(field)
        if not isinstance(values, list) or any(not isinstance(value, str) or not value or value.strip() != value
                                              for value in values):
            raise ValueError(f"Invalid {field} in slot data.")
        if field == "excluded_arrangement_ids" and any(not re.fullmatch(r"[0-9a-fA-F]{32}", value) for value in values):
            raise ValueError("Invalid arrangement exclusion ID in slot data.")
    return deepcopy(data)


def validate_address(address: str) -> str:
    address = address.strip()
    parsed = urlsplit(address if "://" in address else "ws://" + address)
    if parsed.scheme not in {"ws", "wss", "archipelago"} or not parsed.hostname or parsed.fragment:
        raise ValueError("Enter a server address such as 127.0.0.1:38281.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Enter only the server address here; use the client prompts for slot name and password.")
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("Server port must be between 1 and 65535.")
    return address


class RocksmithCommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show connection, slot-data and synchronized item status."""
        self.output(self.ctx.status_text())
        return True


class RocksmithContext(CommonContext):
    game = GAME
    items_handling = 0b111  # local, remote and starting items
    want_slot_data = True
    command_processor = RocksmithCommandProcessor

    def __init__(self, server_address=None, password=None):
        super().__init__(server_address, password)
        self.slot_data: dict | None = None
        self.slot_error: str | None = None
        self.items_synced = False
        self.connection_phase = "Disconnected"

    async def server_auth(self, password_requested=False):
        if password_requested and not self.password:
            self.connection_phase = "Awaiting room password"
            await super().server_auth(password_requested)
            if self.disconnected_intentionally:
                return
        if not self.auth:
            self.connection_phase = "Awaiting slot name"
        await self.get_username()
        if self.disconnected_intentionally:
            return
        self.connection_phase = "Authenticating"
        await self.send_connect()

    def _release_pending_prompts(self):
        while self.input_requests > 0:
            self.input_queue.put_nowait("")
            self.input_requests -= 1

    async def disconnect(self, allow_autoreconnect=False):
        if not allow_autoreconnect:
            self.disconnected_intentionally = True
            self._release_pending_prompts()
        await super().disconnect(allow_autoreconnect)

    async def shutdown(self):
        self.disconnected_intentionally = True
        self._release_pending_prompts()
        await super().shutdown()

    async def connect(self, address=None):
        address = validate_address(address or self.server_address or "")
        await super().connect(address)
        self.connection_phase = "Connecting"

    def reset_server_state(self):
        super().reset_server_state()
        self.slot_data = None
        self.slot_error = None
        self.items_synced = False
        self.connection_phase = "Disconnected"

    def reset_session_state(self):
        super().reset_session_state()
        self.slot_data = None
        self.slot_error = None
        self.items_synced = False

    def on_package(self, cmd, args):
        # CommonClient processes authentication, indexed item packets and room updates first.
        if cmd == "Connected":
            self.connection_phase = "Connected"
            self.items_synced = False
            try:
                self.slot_data = validate_slot_data(args.get("slot_data"))
                self.slot_error = None
                logger.info("Rocksmith slot data loaded: schema 1, %d completion checks.", len(self.slot_data["checks"]))
            except ValueError as error:
                self.slot_data = None
                self.slot_error = str(error)
                logger.error("Rocksmith slot data rejected: %s", error)
            if self.server:
                # AP omits ReceivedItems for an empty history. This read-only round trip
                # follows the initial history packets, so an empty slot can become ready too.
                async_start(self.send_msgs([{"cmd": "Get", "keys": [f"_read_slot_data_{self.slot}"]}]))
        elif cmd == "ReceivedItems":
            if args["index"] == 0:
                self.items_synced = True
            logger.info("Item history: %d items; Song Unlocks: %d.", len(self.items_received), self.song_unlocks)
        elif cmd == "Retrieved" and self.slot is not None:
            if f"_read_slot_data_{self.slot}" in args.get("keys", {}):
                self.items_synced = True

    @property
    def song_unlocks(self):
        # Derive from CommonClient's authoritative indexed history, never increment per packet.
        return sum(item.item == ITEM_NAME_TO_ID["Song Unlock"] for item in self.items_received)

    @property
    def available_checks(self):
        if self.slot is None or self.slot_data is None or not self.items_synced:
            return None
        return min(len(self.slot_data["checks"]), 1 + self.song_unlocks)

    def status_text(self):
        if self.slot is None:
            if self.input_requests:
                return f"{self.connection_phase}. Enter your response at the client prompt."
            return f"{self.connection_phase}. Connect with your Rocksmith player slot."
        if self.slot_error:
            return f"Connected as {self.auth} | Incompatible slot data: {self.slot_error}"
        count = len(self.slot_data["checks"]) if self.slot_data else 0
        items = (f"Song Unlocks: {self.song_unlocks} | Generic checks unlocked: {self.available_checks}/{count}"
                 if self.items_synced else "Synchronizing received-item history…")
        return (f"Connected as {self.auth} | Seed: {self.server_seed_name}\n"
                f"Slot data: schema 1 | {items}\n"
                "Song assignment and gameplay check reporting are not connected yet.")

    def make_gui(self):
        from RocksmithClientUI import RocksmithManager
        return RocksmithManager


async def run_client(args):
    ctx = RocksmithContext(password=args.password)
    ctx.username = args.slot
    try:
        # Do not put credentials in the initial address passed to CommonClient.server_loop.
        if args.connect:
            await ctx.connect(args.connect)
        if not args.nogui:
            ctx.run_gui()
            ctx.ui_task.add_done_callback(lambda task: ctx.exit_event.set())
        ctx.run_cli()
        await ctx.exit_event.wait()
    finally:
        await ctx.shutdown()


def launch(args):
    from Utils import init_logging
    init_logging("RocksmithClient", exception_logger="Client")
    asyncio.run(run_client(args))
