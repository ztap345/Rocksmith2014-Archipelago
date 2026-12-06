"""Client cache, saved installation folder and persistent gameplay-ledger paths."""

from pathlib import Path

from Utils import cache_path, persistent_load, persistent_store
from platformdirs import user_data_dir


def default_catalog_path():
    return Path(cache_path("rocksmith", "catalog.json"))


def default_gameplay_path():
    """Durable pending checks must survive cache cleanup and APWorld replacement."""
    return Path(user_data_dir("Archipelago", False)) / "rocksmith" / "gameplay.sqlite3"


def startup_catalog_path(explicit=None, *, catalog_cache=None):
    """Explicit paths stay authoritative, including missing/invalid ones."""
    if explicit is not None:
        return Path(explicit)
    cache = Path(catalog_cache) if catalog_cache is not None else default_catalog_path()
    return cache if cache.is_file() else None


def load_install_directory():
    settings = persistent_load().get("rocksmith", {})
    value = settings.get("install_directory") if isinstance(settings, dict) else None
    return value if isinstance(value, str) else ""


def save_install_directory(value):
    """Remember a valid selection, retaining the previous preference on invalid input."""
    path = Path(value).expanduser().resolve()
    if not (path / "Rocksmith2014.exe").is_file() or not (path / "songs.psarc").is_file():
        return None
    persistent_store("rocksmith", "install_directory", str(path))
    return str(path)
