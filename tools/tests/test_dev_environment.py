"""Offline checks for dependency integrity, extraction boundaries, and setup readiness."""

import hashlib
import io
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dev_environment as environment


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        for name, path in (("DEV", self.directory), ("VENV", self.directory / "venv"),
                           ("READY", self.directory / "environment.json")):
            self.patch_value(name, path)
        self.pin = environment.read_pin()

    def patch_value(self, name, value):
        replacement = patch.object(environment, name, value)
        replacement.start()
        self.addCleanup(replacement.stop)

    def make_source(self):
        source = environment.source_path(self.pin)
        (source / "worlds").mkdir(parents=True)
        (source / "worlds" / "AutoWorld.py").write_text("", encoding="utf-8")
        (source / "requirements.txt").write_text("", encoding="utf-8")
        (source / ".rocksmith-source.json").write_text(json.dumps(self.pin), encoding="utf-8")
        return source

    def make_archive(self, member, attributes=0):
        archive = self.directory / "source.zip"
        with zipfile.ZipFile(archive, "w") as output:
            entry = zipfile.ZipInfo(member)
            entry.external_attr = attributes
            output.writestr(entry, "contents")
        return archive

    def test_invalid_pins_are_rejected(self):
        for key, value in (("commit", "main"), ("archive_sha256", ""), ("python", "3.14"),
                           ("repository", "https://example.com/other")):
            with self.subTest(key=key):
                file = self.directory / "pin.json"
                file.write_text(json.dumps({**self.pin, key: value}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    environment.read_pin(file)

    def test_cached_archive_is_verified_and_reused_offline(self):
        content = b"verified archive bytes"
        self.pin["archive_sha256"] = hashlib.sha256(content).hexdigest()
        cached = self.directory / "downloads" / f"archipelago-{self.pin['commit']}.zip"
        cached.parent.mkdir()
        cached.write_bytes(content)
        with patch.object(environment, "urlopen") as request:
            self.assertEqual(environment.download_archive(self.pin), cached)
            request.assert_not_called()

    def test_bad_download_does_not_replace_cache_or_leave_partial(self):
        cached = self.directory / "downloads" / f"archipelago-{self.pin['commit']}.zip"
        cached.parent.mkdir()
        cached.write_bytes(b"bad old cache")
        with patch.object(environment, "urlopen", return_value=io.BytesIO(b"wrong response")):
            with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                environment.download_archive(self.pin)
        self.assertEqual(cached.read_bytes(), b"bad old cache")
        self.assertFalse(list(cached.parent.glob("*.part")))

    def test_failed_request_leaves_no_partial(self):
        with patch.object(environment, "urlopen", side_effect=OSError("offline")):
            with self.assertRaisesRegex(OSError, "offline"):
                environment.download_archive(self.pin)
        self.assertFalse(list((self.directory / "downloads").iterdir()))

    def test_archive_rejects_unsafe_members_before_writing(self):
        prefix = f"Archipelago-{self.pin['commit']}"
        for index, member in enumerate(("../escape.txt", f"{prefix}/../escape.txt", "/absolute.txt",
                                        f"{prefix}/C:/escape.txt", "wrong-root/file")):
            with self.subTest(member=member):
                archive = self.make_archive(member)
                destination = self.directory / f"extracted-{index}"
                with self.assertRaisesRegex(RuntimeError, "Unsafe"):
                    environment.extract_archive(archive, destination, self.pin["commit"])
                self.assertFalse(destination.exists())

    def test_archive_rejects_symlinks(self):
        archive = self.make_archive(f"Archipelago-{self.pin['commit']}/link", (stat.S_IFLNK | 0o777) << 16)
        with self.assertRaisesRegex(RuntimeError, "Unsafe"):
            environment.extract_archive(archive, self.directory / "extracted", self.pin["commit"])

    def test_valid_archive_prepares_source_and_can_be_reused(self):
        archive = self.directory / "valid.zip"
        prefix = f"Archipelago-{self.pin['commit']}"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr(f"{prefix}/worlds/AutoWorld.py", "")
            output.writestr(f"{prefix}/requirements.txt", "")
        with patch.object(environment, "download_archive", return_value=archive) as download:
            source = environment.prepare_source(self.pin)
            self.assertEqual(environment.prepare_source(self.pin), source)
            download.assert_called_once()
        self.assertEqual(environment.read_record(source / ".rocksmith-source.json"), self.pin)
        self.assertFalse(list(self.directory.glob("extract-*")))

    def test_stale_or_missing_readiness_is_rejected(self):
        self.make_source()
        python = environment.python_path()
        python.parent.mkdir(parents=True)
        python.touch()
        for record in (None, {"pin": {**self.pin, "commit": "0" * 40}}):
            with self.subTest(record=record):
                if record:
                    environment.READY.write_text(json.dumps(record), encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "not ready"):
                    environment.managed_source()
        environment.READY.write_text(json.dumps({"pin": self.pin}), encoding="utf-8")
        self.assertEqual(environment.managed_source(), environment.source_path(self.pin))

    def test_failed_install_invalidates_previous_readiness(self):
        self.make_source()
        python = environment.python_path()
        python.parent.mkdir(parents=True)
        python.touch()
        environment.READY.write_text(json.dumps({"pin": self.pin}), encoding="utf-8")
        with patch.object(environment.subprocess, "check_output", return_value="3.13\n"), \
                patch.object(environment, "install_requirements", side_effect=subprocess.CalledProcessError(1, "pip")):
            with self.assertRaises(subprocess.CalledProcessError):
                environment.setup()
        self.assertFalse(environment.READY.exists())

    def test_pip_failure_stops_before_readiness_check(self):
        source = self.make_source()
        with patch.object(environment.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "pip")) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                environment.install_requirements(source, environment.python_path())
        self.assertEqual(run.call_count, 1)
        self.assertTrue(run.call_args.kwargs["check"])

    def test_hashed_world_requirements_are_installed_separately(self):
        source = self.make_source()
        world = source / "worlds" / "example"
        world.mkdir()
        requirements = world / "requirements.txt"
        requirements.write_text("example==1.0 --hash=sha256:abc\n", encoding="utf-8")
        with patch.object(environment.subprocess, "run") as run:
            environment.install_requirements(source, environment.python_path())
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(len(commands), 4)  # setuptools, core, one world, pip check
        self.assertIn("setuptools>=75,<81", commands[0])
        self.assertEqual(commands[1][-1], str(source / "requirements.txt"))
        self.assertEqual(commands[2][-1], str(requirements))
        self.assertEqual(commands[3][-1], "check")
        self.assertTrue(all(call.kwargs["check"] for call in run.call_args_list))


if __name__ == "__main__":
    unittest.main()
