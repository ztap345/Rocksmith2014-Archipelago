"""Set up and use pinned Archipelago tooling without installing into its worlds folder."""

import argparse
import importlib
import json
import logging
from pathlib import Path
import sys
import subprocess
import unittest
import zipfile

import dev_environment

ROOT = Path(__file__).resolve().parents[1]


def load_world(archipelago: Path, archive: Path | None = None):
    archipelago = archipelago.resolve()
    if not (archipelago / "worlds" / "AutoWorld.py").is_file():
        raise ValueError(f"Not an Archipelago source checkout: {archipelago}")
    sys.path.insert(0, str(archipelago))
    # Resolve developer tooling and test helpers from this repository.
    sys.path.insert(0, str(ROOT))
    # Dev tools use the already prepared environment; never install dependencies.
    import ModuleUpdate
    ModuleUpdate.update_ran = True
    import settings
    settings.no_gui = True
    settings.skip_autosave = True
    import worlds
    from Utils import tuplize_version, version_tuple
    if "Rocksmith 2014" in worlds.AutoWorldRegister.world_types:
        raise RuntimeError("Rocksmith is already installed in this environment; use an uninstalled development checkout.")
    if archive:
        container = worlds.APWorldContainer(str(archive.resolve()))
        container.read()
        manifest = {key: value for key, value in container.get_manifest().items()
                    if key not in {"version", "compatible_version"}}
        source = worlds.WorldSource(str(archive.resolve()), is_zip=True, relative=False)
        worlds.add_apworld_spec(source, container)
    else:
        manifest = json.loads((ROOT / "rocksmith" / "archipelago.json").read_text(encoding="utf-8"))
        worlds.__path__.append(str(ROOT))
    if version_tuple < tuplize_version(manifest["minimum_ap_version"]):
        raise RuntimeError("This APWorld needs a newer Archipelago environment.")
    module = importlib.import_module("worlds.rocksmith")
    world = module.RocksmithWorld
    world.manifest = manifest
    world.world_version = tuplize_version(manifest["world_version"])
    worlds.network_data_package["games"][world.game] = world.get_data_package_data()
    return world


def build_archive(destination: Path) -> None:
    from worlds.Files import APWorldContainer
    manifest = json.loads((ROOT / "rocksmith" / "archipelago.json").read_text(encoding="utf-8"))
    container = APWorldContainer()
    container.game = manifest["game"]
    # AP supplies its container format fields, as in the Build APWorlds component.
    manifest.update(container.get_manifest())
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as output:
        for path in sorted((ROOT / "rocksmith").rglob("*")):
            vendor = (path.is_relative_to(ROOT / "rocksmith" / "client" / "scanner_vendor")
                      and path.suffix in {".whl", ".json", ".md"})
            if not path.is_file() or (path.suffix not in {".py"} and not vendor):
                continue
            output.write(path, path.relative_to(ROOT).as_posix())
        output.writestr("rocksmith/archipelago.json", json.dumps(manifest, indent=2) + "\n")
    print(f"Built {destination}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archipelago", type=Path, help="Override managed AP source; uses the calling interpreter")
    parser.add_argument("--apworld", type=Path, help="Load a built rocksmith.apworld instead of loose source")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup", help="Download pinned AP source and prepare .dev/venv (Python 3.13)")
    commands.add_parser("test")
    client = commands.add_parser("client", help="Open the Rocksmith Archipelago client")
    client.add_argument("--connect", help="AP server address (not the RSMods telemetry port)")
    client.add_argument("--slot", help="Player slot name")
    client.add_argument("--password", help="Server password (or answer the standard client prompt)")
    client.add_argument("--nogui", action="store_true", help="Use only the command-line interface")
    client.add_argument("--catalog", type=Path, help="Explicit catalog JSON; otherwise load catalog.json from the Archipelago rocksmith cache")
    client.add_argument("--telemetry-port", type=int, default=53513, help="RSMods loopback TCP port (default 53513)")
    client.add_argument("--gameplay-store", type=Path,
                        help="Durable observed-attempt and accepted-check ledger")
    client.add_argument("--no-telemetry", action="store_true", help="Connection/assignment-only client; disable gameplay reporting")
    server = commands.add_parser("server", help="Run AP's local server; remaining arguments go to MultiServer")
    server.add_argument("server_args", nargs=argparse.REMAINDER)
    fixture = commands.add_parser("gameplay-fixture", help="Prepare an ignored one-arrangement gameplay test")
    fixture.add_argument("--catalog", type=Path, required=True)
    fixture.add_argument("--arrangement-id", required=True)
    fixture.add_argument("--output", type=Path, default=ROOT / "build" / "gameplay-test")
    build = commands.add_parser("build")
    build.add_argument("--output", type=Path, default=ROOT / "dist" / "rocksmith.apworld")
    generate = commands.add_parser("generate")
    generate.add_argument("--players", type=Path, default=ROOT / "examples")
    generate.add_argument("--output", type=Path, default=ROOT / "build" / "generation")
    generate.add_argument("--seed", type=int, default=12345)
    args = parser.parse_args()
    if args.command == "client" and not 1 <= args.telemetry_port <= 65535:
        parser.error("--telemetry-port must be between 1 and 65535.")
    if args.command == "setup":
        if args.archipelago or args.apworld:
            parser.error("Setup prepares the managed environment; omit --archipelago and --apworld.")
        dev_environment.setup()
        return
    if args.archipelago is None:
        args.archipelago = dev_environment.managed_source()
        if not dev_environment.use_managed_python():
            result = subprocess.run([str(dev_environment.python_path()), str(Path(__file__).resolve()), *sys.argv[1:]])
            raise SystemExit(result.returncode)
    load_world(args.archipelago, args.apworld)
    if args.command == "test":
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
        suite.addTests(unittest.TestLoader().discover(str(ROOT / "tools" / "tests")))
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise SystemExit(1)
    elif args.command == "build":
        if args.apworld:
            parser.error("Build from source without --apworld.")
        if args.output.name != "rocksmith.apworld":
            parser.error("The output filename must be rocksmith.apworld.")
        build_archive(args.output.resolve())
    elif args.command == "gameplay-fixture":
        from worlds.rocksmith.client.catalog import Catalog
        resolution = Catalog.load(args.catalog).resolve(args.arrangement_id)
        if resolution.status != "resolved":
            parser.error(f"Test arrangement is not uniquely playable: {resolution.status}")
        output = args.output.resolve()
        players = output / "Players"
        players.mkdir(parents=True, exist_ok=True)
        (players / "RocksmithGameplayTest.yaml").write_text(
            "name: RocksmithTest\ngame: Rocksmith 2014\nRocksmith 2014:\n  song_check_count: 1\n", encoding="utf-8")
        (output / "catalog.json").write_text(json.dumps({"schema_version": 1, "complete": True,
            "arrangements": [resolution.matches[0].to_dict()]}, indent=2) + "\n", encoding="utf-8")
        print(f"Prepared one-check test for {resolution.matches[0].artist} — {resolution.matches[0].title}; {output}")
    elif args.command == "client":
        from worlds.rocksmith.client.client import launch
        launch(args)
    elif args.command == "server":
        import asyncio
        from MultiServer import main as host, parse_args
        sys.argv = ["MultiServer.py", *args.server_args]
        asyncio.run(host(parse_args()))
    else:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        from Generate import main as roll, mystery_argparse
        from Main import main as generate_seed
        options, seed = roll(mystery_argparse([
            "--player_files_path", str(args.players.resolve()),
            "--outputpath", str(args.output.resolve()), "--seed", str(args.seed), "--spoiler", "1",
        ]))
        multiworld = generate_seed(options, seed)
        print(f"Generated {multiworld.players} player(s) in {args.output.resolve()}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Error: {error}") from None
