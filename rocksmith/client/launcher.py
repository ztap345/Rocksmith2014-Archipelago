"""Standard Archipelago client entry point for source and installed APWorlds."""

from pathlib import Path

from CommonClient import get_base_parser, handle_url_arg


def parse_args(args):
    parser = get_base_parser("Rocksmith 2014 Archipelago Client")
    parser.set_defaults(nogui=False)
    parser.add_argument("--slot", "--name", dest="slot", help="Player slot name (or answer the client prompt)")
    parser.add_argument("--catalog", type=Path, help="Explicit catalog JSON; otherwise use the Archipelago cache")
    parser.add_argument("--telemetry-port", type=int, default=53513, help="RSMods loopback TCP port (default 53513)")
    parser.add_argument("--gameplay-store", type=Path, help="Override the persistent gameplay check ledger")
    parser.add_argument("--no-telemetry", action="store_true", help="Run without connecting to Rocksmith")
    parser.add_argument("url", nargs="?", help="Archipelago connection URL")
    parsed = parser.parse_args(args)
    if not 1 <= parsed.telemetry_port <= 65535:
        parser.error("--telemetry-port must be between 1 and 65535.")
    if parsed.url:
        parsed.name = parsed.slot
        handle_url_arg(parsed, parser)
        parsed.slot = parsed.name
        # CommonClient's URL helper includes user info in connect. Keep credentials out
        # of the address used by this client's connection validator and status output.
        from urllib.parse import urlunsplit
        parsed.connect = urlunsplit(("ws", parsed.url.netloc.rsplit("@", 1)[-1], "", "", ""))
    return parsed


def launch_client(*args: str) -> None:
    from .client import launch
    launch(parse_args(args))
