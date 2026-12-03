"""Manage a pinned AP source snapshot and isolated development environment."""

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / ".dev"
VENV = DEV / "venv"
READY = DEV / "environment.json"


def read_pin(path: Path = ROOT / "archipelago-dev.json") -> dict:
    pin = json.loads(path.read_text(encoding="utf-8"))
    if (pin.get("repository") != "https://github.com/ArchipelagoMW/Archipelago"
            or not re.fullmatch(r"[0-9a-f]{40}", pin.get("commit", ""))
            or not re.fullmatch(r"[0-9a-f]{64}", pin.get("archive_sha256", ""))
            or pin.get("python") != "3.13"):
        raise ValueError(f"Invalid Archipelago development pin: {path}")
    return pin


def source_path(pin: dict) -> Path:
    return DEV / f"archipelago-{pin['commit']}"


def python_path() -> Path:
    return VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def file_digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read_record(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def validate_source(pin: dict) -> Path:
    source = source_path(pin)
    if (read_record(source / ".rocksmith-source.json") != pin
            or not (source / "worlds" / "AutoWorld.py").is_file()
            or not (source / "requirements.txt").is_file()):
        raise RuntimeError("Pinned Archipelago source is missing or does not match the pin. Run tools/dev.py setup.")
    return source


def download_archive(pin: dict) -> Path:
    cache = DEV / "downloads"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / f"archipelago-{pin['commit']}.zip"
    if archive.is_file() and file_digest(archive) == pin["archive_sha256"]:
        return archive
    url = f"https://codeload.github.com/ArchipelagoMW/Archipelago/zip/{pin['commit']}"
    print(f"Downloading Archipelago {pin['commit']}...", flush=True)
    with tempfile.NamedTemporaryFile(dir=cache, suffix=".part", delete=False) as output:
        temporary = Path(output.name)
        try:
            with urlopen(url, timeout=60) as response:
                shutil.copyfileobj(response, output)
        except BaseException:
            output.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        if file_digest(temporary) != pin["archive_sha256"]:
            raise RuntimeError("Archipelago download SHA-256 does not match archipelago-dev.json.")
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    return archive


def extract_archive(archive: Path, destination: Path, commit: str) -> None:
    """Validate every member before extracting into a newly created staging directory."""
    prefix = f"Archipelago-{commit}"
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        for entry in entries:
            path = PurePosixPath(entry.filename)
            if (not path.parts or path.parts[0] != prefix or path.is_absolute()
                    or ".." in path.parts or "\\" in entry.filename or ":" in entry.filename
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise RuntimeError(f"Unsafe Archipelago archive member: {entry.filename}")
        source.extractall(destination)


def prepare_source(pin: dict) -> Path:
    source = source_path(pin)
    if source.exists():
        return validate_source(pin)
    archive = download_archive(pin)
    # The temporary directory is generated within .dev and owns only extraction scratch data.
    with tempfile.TemporaryDirectory(prefix="extract-", dir=DEV) as temporary:
        staging = Path(temporary).resolve()
        if staging.parent != DEV.resolve():
            raise RuntimeError("Extraction staging directory escaped the development directory.")
        extract_archive(archive, staging, pin["commit"])
        unpacked = staging / f"Archipelago-{pin['commit']}"
        if (not (unpacked / "worlds" / "AutoWorld.py").is_file()
                or not (unpacked / "requirements.txt").is_file()):
            raise RuntimeError("Archipelago archive is missing the expected world API or requirements.")
        (unpacked / ".rocksmith-source.json").write_text(json.dumps(pin, indent=2) + "\n", encoding="utf-8")
        unpacked.rename(source)
    return validate_source(pin)


def install_requirements(source: Path, python: Path) -> None:
    # Match ModuleUpdate's core + bundled-world dependency discovery, failing on any pip error.
    core = source / "requirements.txt"
    requirements = [core] + sorted(
        path / "requirements.txt" for path in (source / "worlds").iterdir()
        if path.is_dir() and not path.name.startswith(".") and (path / "requirements.txt").is_file())
    pip = [str(python), "-m", "pip", "install"]
    # Some world files enable hash checking. Keep them separate, as ModuleUpdate does,
    # rather than imposing hash mode on unrelated requirements or its setuptools helper.
    subprocess.run([*pip, "setuptools>=75,<81"], cwd=source, check=True)
    for requirement in requirements:
        subprocess.run([*pip, "--constraint", str(core), "--requirement", str(requirement)],
                       cwd=source, check=True)
    subprocess.run([str(python), "-m", "pip", "check"], cwd=source, check=True)


def setup() -> None:
    pin = read_pin()
    actual = f"{sys.version_info.major}.{sys.version_info.minor}"
    if actual != pin["python"]:
        raise RuntimeError(f"Setup requires Python {pin['python']}; this interpreter is {actual}.")
    DEV.mkdir(parents=True, exist_ok=True)
    source = prepare_source(pin)
    # Invalidate readiness before making changes; interrupted or failed installs must not look ready.
    READY.unlink(missing_ok=True)
    python = python_path()
    if not python.is_file():
        print(f"Creating isolated environment in {VENV}...", flush=True)
        venv.EnvBuilder(with_pip=True).create(VENV)
    version = subprocess.check_output([str(python), "-c",
                                      "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"],
                                     text=True).strip()
    if version != pin["python"]:
        raise RuntimeError(f"Existing .dev/venv uses Python {version}; recreate it with Python {pin['python']}.")
    install_requirements(source, python)
    READY.write_text(json.dumps({"pin": pin}, indent=2) + "\n", encoding="utf-8")
    print(f"Ready: Archipelago {pin['commit']}\nRun: python tools/dev.py test", flush=True)


def managed_source() -> Path:
    pin = read_pin()
    if read_record(READY) != {"pin": pin} or not python_path().is_file():
        raise RuntimeError("Development environment is not ready for this pin. Run Python 3.13: tools/dev.py setup.")
    return validate_source(pin)


def use_managed_python() -> bool:
    """True only inside this venv; comparing resolved executables fails with POSIX symlinks."""
    return Path(sys.prefix).resolve() == VENV.resolve()
