"""Async, cancellable offline Python scanner with atomic catalog publication."""
import asyncio
from contextlib import ExitStack
from importlib.resources import as_file, files
import multiprocessing
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from .catalog import Catalog, CatalogError
from .scanner_bundle import prepare_bundle


class CatalogScanError(ValueError):
    pass


def scan_paths(game_directory, output_path):
    game, output = (Path(path).resolve() for path in (game_directory, output_path))
    if not (game / 'Rocksmith2014.exe').is_file() or not (game / 'songs.psarc').is_file():
        raise CatalogScanError('Choose the Rocksmith folder containing Rocksmith2014.exe and songs.psarc.')
    if output.suffix.lower() != '.json' or output.is_relative_to(game):
        raise CatalogScanError('Save the catalog as JSON outside the Rocksmith folder.')
    return game, output


async def run_worker(bundle, game, output, progress, *, deny_network=False):
    # A stdlib spawn target works both in frozen AP and when development loads an
    # APWorld dynamically. The child never needs to import worlds or the client UI.
    with ExitStack() as resources:
        reader = resources.enter_context(as_file(files(__package__).joinpath('catalog_reader.py')))
        loader = resources.enter_context(as_file(files(__package__).joinpath('scanner_bundle.py')))
        await _run_worker(reader, loader, bundle, game, output, progress, deny_network)


async def _run_worker(reader, loader, bundle, game, output, progress, deny_network):
    context = multiprocessing.get_context('spawn')
    receiver, sender = context.Pipe(duplex=False)
    job = (sender, str(bundle), str(game), str(output), str(loader), deny_network)
    process = context.Process(target=runpy.run_path, args=(str(reader),),
                              kwargs={'init_globals': {'_scan_job': job}}, name='Rocksmith Catalog Scanner')
    try:
        process.start()
        sender.close()
        while True:
            if receiver.poll():
                try:
                    kind, value = receiver.recv()
                except EOFError as error:
                    raise CatalogScanError('Scanner exited without a completion message.') from error
                if kind == 'progress':
                    if progress:
                        progress(value)
                elif kind == 'done':
                    if not value:
                        raise CatalogScanError('Scan incomplete: an archive could not be read. Previous catalog kept; see the client log.')
                    return
                else:
                    raise CatalogScanError(f'Scanner failed: {value}')
            elif not process.is_alive():
                raise CatalogScanError(f'Scanner exited unexpectedly (exit {process.exitcode}).')
            else:
                await asyncio.sleep(0.05)
    finally:
        sender.close()
        receiver.close()
        if process.pid is not None:
            if process.is_alive():
                process.terminate()
            await asyncio.to_thread(process.join)
            process.close()


async def scan_catalog(game_directory, output_path, progress=None, *, deny_network=False):
    game, output = await asyncio.to_thread(scan_paths, game_directory, output_path)
    from Utils import cache_path
    try:
        bundle = await asyncio.to_thread(prepare_bundle, cache_path('rocksmith'))
    except (OSError, ValueError, RuntimeError) as error:
        raise CatalogScanError(f'Scanner dependencies could not be prepared: {error}') from error
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.catalog-scan-', dir=output.parent) as directory:
        temporary = Path(directory) / 'catalog.json'
        try:
            async with asyncio.timeout(600):
                await run_worker(bundle, game, temporary, progress, deny_network=deny_network)
            try:
                catalog = await asyncio.to_thread(Catalog.load, temporary)
            except (CatalogError, OSError) as error:
                raise CatalogScanError(f'Scanner output is invalid: {error}') from error
            if not catalog.complete:
                raise CatalogScanError('Scanner output is incomplete. Previous catalog kept.')
            temporary.replace(output)
        except TimeoutError as error:
            raise CatalogScanError('Scan timed out after ten minutes. Previous catalog kept.') from error
    return output
