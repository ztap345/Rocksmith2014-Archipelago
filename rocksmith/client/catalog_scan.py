"""Async wrapper for the existing read-only manifest exporter; no AP/game imports."""

import asyncio
from importlib.resources import as_file, files
from collections import deque
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .catalog import Catalog, CatalogError

ROOT = Path(__file__).resolve().parent
PARSER_DIRECTORY = ROOT.parents[2] / "RSMods" / "GUI" / "Lib"  # Loose-source prototype fallback only.
PARSER_LIBRARIES = ("Rocksmith2014PsarcLib.dll", "Newtonsoft.Json.dll")


class CatalogScanError(ValueError):
    pass


def scan_paths(game_directory, output_path, parser_directory):
    game, output = (Path(path).resolve() for path in (game_directory, output_path))
    if parser_directory is None:
        installed = game / "RSMods"
        parser_directory = installed
        if ROOT.is_dir() and not all((installed / name).is_file() for name in PARSER_LIBRARIES):
            parser_directory = PARSER_DIRECTORY
    parser = Path(parser_directory).resolve()
    if not (game / "Rocksmith2014.exe").is_file() or not (game / "songs.psarc").is_file():
        raise CatalogScanError("Choose the Rocksmith folder containing Rocksmith2014.exe and songs.psarc.")
    if output.suffix.lower() != ".json" or output.is_relative_to(game):
        raise CatalogScanError("Save the catalog as JSON outside the Rocksmith folder.")
    if not all((parser / name).is_file() for name in PARSER_LIBRARIES):
        raise CatalogScanError("Scanner libraries are missing. Load an existing catalog or install the RSMods launcher libraries in the game's RSMods folder.")
    return game, output, parser


async def scan_catalog(game_directory, output_path, progress=None,
                       *, parser_directory=None):
    # APWorlds are ZIPs. Keep the extracted PowerShell resource alive until the child
    # has exited, including cancellation; never write resources beside the APWorld.
    with as_file(files(__package__).joinpath("ExportRocksmithCatalog.ps1")) as exporter:
        return await _scan_catalog(game_directory, output_path, progress, parser_directory, exporter)


async def _scan_catalog(game_directory, output_path, progress, parser_directory, exporter):
    game, output, parser = await asyncio.to_thread(scan_paths, game_directory, output_path, parser_directory)
    powershell = shutil.which("pwsh")
    if not powershell:
        raise CatalogScanError("PowerShell 7 (pwsh) is required to scan. You can still load an existing catalog JSON.")
    output.parent.mkdir(parents=True, exist_ok=True)
    # The exporter may write an incomplete file on exit 2. Never publish that over
    # a known-good cache. This private directory also contains cancellation debris.
    with TemporaryDirectory(prefix=".catalog-scan-", dir=output.parent) as directory:
        temporary = Path(directory) / "catalog.json"
        process = await asyncio.create_subprocess_exec(
            powershell, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(exporter),
            "-GameDirectory", str(game), "-OutputPath", str(temporary), "-ParserDirectory", str(parser),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        tail = deque(maxlen=8)
        try:
            async with asyncio.timeout(600):
                async for raw in process.stdout:
                    line = raw.decode("utf-8", errors="replace").strip()
                    if line:
                        tail.append(line)
                        if progress:
                            progress(line)
                code = await process.wait()
            if code == 2:
                raise CatalogScanError("Scan incomplete: an archive could not be read. Previous catalog kept; see the client log.")
            if code:
                raise CatalogScanError(f"Scanner failed (exit {code}). " + (tail[-1] if tail else "See the client log."))
            try:
                catalog = await asyncio.to_thread(Catalog.load, temporary)
            except (CatalogError, OSError) as error:
                raise CatalogScanError(f"Scanner output is invalid: {error}") from error
            if not catalog.complete:
                raise CatalogScanError("Scanner output is incomplete. Previous catalog kept.")
            # Same-directory atomic publication; no game file is written or replaced.
            temporary.replace(output)
        except TimeoutError as error:
            raise CatalogScanError("Scan timed out after ten minutes. Previous catalog kept.") from error
        finally:
            if process.returncode is None:
                try:
                    process.terminate()
                except ProcessLookupError:
                    pass
                await process.wait()
    return output
