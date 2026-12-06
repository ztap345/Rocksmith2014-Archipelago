"""Offline, process-local loading of the scanner's pinned wheel resources."""
import hashlib
from importlib.resources import files
import io
import json
from pathlib import Path, PurePosixPath
import struct
import sys
from tempfile import TemporaryDirectory
import uuid
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def bundle_manifest():
    raw = files(__package__).joinpath('scanner_vendor', 'manifest.json').read_bytes()
    return json.loads(raw), digest(raw)


def prepare_bundle(cache_root):
    if sys.platform != 'win32' or sys.version_info[:2] != (3, 13) or struct.calcsize('P') != 8:
        raise RuntimeError('Catalog scanning requires Windows x64 Python 3.13. Existing catalogs can still be loaded.')
    manifest, identity = bundle_manifest()
    root = Path(cache_root).resolve() / 'scanner'
    root.mkdir(parents=True, exist_ok=True)
    destination = root / identity

    def valid(path):
        try:
            return all(digest((path / name).read_bytes()) == expected
                       for name, expected in manifest['files'].items())
        except OSError:
            return False

    if valid(destination):
        return destination
    with TemporaryDirectory(prefix='.extract-', dir=root) as temporary:
        stage = Path(temporary) / 'packages'
        stage.mkdir()
        for wheel in manifest['wheels']:
            payload = files(__package__).joinpath('scanner_vendor', wheel['filename']).read_bytes()
            if digest(payload) != wheel['sha256']:
                raise RuntimeError(f"Bundled scanner dependency is damaged: {wheel['filename']}")
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                for entry in archive.infolist():
                    name = PurePosixPath(entry.filename)
                    if (name.is_absolute() or '..' in name.parts or '\\' in entry.filename
                            or ':' in entry.filename or entry.file_size > 32 * 1024 * 1024):
                        raise RuntimeError('Unsafe scanner dependency resource')
                    if entry.is_dir():
                        continue
                    if entry.filename not in manifest['files']:
                        raise RuntimeError('Unexpected scanner dependency resource')
                    target = stage.joinpath(*name.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(entry))
        if not valid(stage):
            raise RuntimeError('Scanner dependency extraction failed validation')
        if valid(destination):
            return destination
        if destination.exists():
            destination.rename(root / f'{identity}.damaged-{uuid.uuid4().hex}')
        try:
            stage.rename(destination)
        except OSError:
            if not valid(destination):
                raise
    return destination


def activate_bundle(directory):
    """Only the scanner worker changes its import path."""
    directory = Path(directory).resolve()
    for name in ('rsrtools', 'Crypto', 'pydantic', 'pydantic_core', 'simplejson', 'tomli_w',
                 'typing_extensions', 'typing_inspection', 'annotated_types'):
        loaded = sys.modules.get(name)
        if loaded is not None:
            origin = getattr(loaded, '__file__', None)
            # Frozen AP preloads this pure-Python helper. Reuse only the exact
            # pinned version; never replace an existing module in sys.modules.
            if name == 'typing_extensions':
                from importlib.metadata import version
                if version('typing_extensions') == '4.15.0':
                    continue
            if not origin or not Path(origin).resolve().is_relative_to(directory):
                raise RuntimeError(f'Scanner dependency already loaded from another location: {name}')
    sys.path.insert(0, str(directory))
