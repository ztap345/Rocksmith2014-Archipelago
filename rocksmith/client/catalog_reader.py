"""Manifest-only export through the unmodified rsrtools Welder reader."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re

FIELDS = {
    'song_key': 'SongKey', 'song_event': 'SongEvent', 'title': 'SongName',
    'artist': 'ArtistName', 'arrangement_name': 'ArrangementName',
    'arrangement_type': 'ArrangementType', 'shipping': 'Shipping',
    'song_partition': 'SongPartition', 'arrangement_sort': 'ArrangementSort',
    'song_length_s': 'SongLength', 'cent_offset': 'CentOffset',
}
PROPERTIES = {'route_mask': 'routeMask', 'path_lead': 'pathLead', 'path_rhythm': 'pathRhythm',
              'path_bass': 'pathBass', 'represent': 'represent', 'bonus': 'bonusArr'}
MAX_MANIFEST_BYTES = 16 * 1024 * 1024


def field(mapping, name):
    if not isinstance(mapping, dict):
        return None
    return next((value for key, value in mapping.items() if key.casefold() == name.casefold()), None)


def manifest_records(document, archive, manifest):
    entries = field(document, 'Entries')
    if not isinstance(entries, dict):
        return
    for entry_id, entry in entries.items():
        attributes = field(entry, 'Attributes')
        if not isinstance(attributes, dict) or field(attributes, 'SongKey') is None:
            continue
        persistent_id = field(attributes, 'PersistentID')
        if persistent_id is None:
            persistent_id = entry_id
        if (not isinstance(persistent_id, str) or not re.fullmatch('[0-9A-Fa-f]{32}', persistent_id)
                or entry_id.casefold() != persistent_id.casefold()):
            raise ValueError(f'Invalid or inconsistent arrangement ID in {manifest}')
        row = {'archive': archive, 'manifest': manifest, 'persistent_id': persistent_id.upper()}
        row.update({key: field(attributes, name) for key, name in FIELDS.items()})
        properties = field(attributes, 'ArrangementProperties')
        row.update({key: field(properties, name) for key, name in PROPERTIES.items()})
        tuning = field(attributes, 'Tuning')
        row['tuning'] = [field(tuning, f'string{index}') for index in range(6)] if isinstance(tuning, dict) else None
        yield row


def export_catalog(game_directory, output_path, progress, bundle_id):
    from rsrtools.files.welder import Welder
    game = Path(game_directory)
    archives = [game / 'songs.psarc']
    if (game / 'dlc').is_dir():
        archives.extend(path for path in (game / 'dlc').rglob('*')
                        if path.is_file() and path.name.lower().endswith('_p.psarc'))
    archives = sorted(set(archives), key=lambda path: str(path).casefold())
    records, sources, errors = [], [], []
    for number, archive in enumerate(archives, 1):
        relative = archive.relative_to(game).as_posix()
        if number == 1 or number % 25 == 0 or number == len(archives):
            progress(f'[{number}/{len(archives)}] {relative}')
        stat = archive.stat()
        source = {'archive': relative, 'bytes': stat.st_size,
                  'last_write_utc': datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                  'sha256': None, 'package_author': 'Ubisoft', 'status': 'ok', 'arrangement_records': 0}
        try:
            with Welder(archive, 'r') as package:
                for index in package:
                    name = package.arc_name(index)
                    if not (name.lower().startswith('manifests/') and name.lower().endswith('.json')):
                        if name.lower() != 'toolkit.version':
                            continue
                        if package._toc_entries[index].length > MAX_MANIFEST_BYTES:
                            continue
                        try:
                            text = package.arc_data(index).decode('utf-8-sig')
                            match = re.search(r'^Package Author\s*:(.*)$', text, re.MULTILINE | re.IGNORECASE)
                            # Match the existing parser, including its leading space.
                            source['package_author'] = match.group(1).rstrip('\r') if match else 'Ubisoft'
                        except Exception:
                            # Optional toolkit metadata must not invalidate a song.
                            source['package_author'] = None
                        continue
                    # No public size API: pin this TOC access and enforce the old
                    # scanner's limit before inflating any manifest.
                    if package._toc_entries[index].length > MAX_MANIFEST_BYTES:
                        raise ValueError(f'Manifest exceeds 16 MiB: {name}')
                    document = json.loads(package.arc_data(index).decode('utf-8-sig'))
                    rows = list(manifest_records(document, relative, name))
                    records.extend(rows)
                    source['arrangement_records'] += len(rows)
        except Exception as error:
            source['status'] = 'error'
            errors.append({'archive': relative, 'error': str(error)})
            progress(f'Warning: {relative}: {error}')
        sources.append(source)
    result = {'schema_version': 1, 'complete': not errors,
              'generated_at_utc': datetime.now(timezone.utc).isoformat(),
              'source': {'game_directory': str(game), 'parser': 'rsrtools 1.1.0 Welder',
                         'parser_sha256': bundle_id, 'selection': 'installed_pc_archives',
                         'archives': sources, 'errors': errors},
              'arrangements': sorted(records, key=lambda row: (row['archive'].casefold(), row['persistent_id']))}
    Path(output_path).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    progress(f'Exported {len(records)} entries from {len(archives)} archives')
    return not errors


def scan_worker(connection, bundle, game, output, loader, deny_network=False):
    """Spawn-compatible entry point; no AP networking or UI imports."""
    try:
        if deny_network:
            import sys
            def offline(event, args):
                if event.startswith('socket.'):
                    raise RuntimeError('Network access forbidden during offline scanner validation')
            sys.addaudithook(offline)
            import socket
            try:
                socket.socket()
            except RuntimeError:
                connection.send(('progress', 'Offline validation: worker socket access blocked'))
            else:
                raise RuntimeError('Offline validation guard failed')
        import runpy
        runpy.run_path(loader)['activate_bundle'](bundle)
        complete = export_catalog(game, output, lambda text: connection.send(('progress', text)), Path(bundle).name)
        if deny_network:
            import sys
            for module_name in ('rsrtools', 'Crypto.Cipher.AES', 'pydantic_core._pydantic_core'):
                origin = Path(sys.modules[module_name].__file__).resolve()
                if not origin.is_relative_to(Path(bundle).resolve()):
                    raise RuntimeError(f'Scanner dependency escaped private bundle: {module_name}')
            connection.send(('progress', 'Offline validation: reader, AES and Pydantic native core loaded from private bundle'))
        connection.send(('done', complete))
    except Exception as error:
        connection.send(('error', f'{type(error).__name__}: {error}'))
    finally:
        connection.close()


if '_scan_job' in globals():
    scan_worker(*_scan_job)
