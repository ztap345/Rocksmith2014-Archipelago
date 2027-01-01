import json
import asyncio
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

if "worlds.rocksmith" in sys.modules:
    from worlds.rocksmith.client.telemetry import EventStore, ProtocolError, Session, connection as receive_connection, decode_line
else:  # Keep the independent diagnostic receiver tests runnable with only Python.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rocksmith"))
    from client.telemetry import EventStore, ProtocolError, Session, connection as receive_connection, decode_line


def frame(kind, **fields):
    return {"type": kind, "protocol": 1, "session_id": "session-a", **fields}


def hello():
    return frame("hello", read_only=True, last_event_id=1, acknowledged_through=0)


class TestTelemetryProtocol(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.path = Path(self.directory.name) / "events.sqlite3"
        self.store = EventStore(self.path)
        self.session = Session(self.store)
        self.session.consume(hello())

    def tearDown(self):
        self.store.close()
        self.directory.cleanup()

    def test_result_committed_before_ack_and_deduplicated_after_restart(self):
        result = frame("result", event_id=1, data={"attempt_id": 3, "completion_candidate": False})
        ack, inserted = self.session.consume(result)
        self.assertTrue(inserted)
        self.assertEqual(ack["event_id"], 1)
        self.assertEqual(self.store.connection.execute("SELECT count(*) FROM results").fetchone()[0], 1)
        self.store.close()
        self.store = EventStore(self.path)
        self.session = Session(self.store)
        self.session.consume(hello())
        ack, inserted = self.session.consume(result)
        self.assertFalse(inserted)
        self.assertEqual(ack["event_id"], 1)

    def test_reused_event_identity_with_different_payload_is_rejected(self):
        self.session.consume(frame("result", event_id=1, data={"value": 1}))
        self.session = Session(self.store)
        self.session.consume(hello())
        with self.assertRaises(ProtocolError):
            self.session.consume(frame("result", event_id=1, data={"value": 2}))

    def test_new_game_session_has_independent_event_ids(self):
        self.session.consume(frame("result", event_id=1, data={"value": 1}))
        new_session = Session(self.store)
        new_session.consume({**hello(), "session_id": "session-b"})
        new_session.consume({**frame("result", event_id=1, data={"value": 2}), "session_id": "session-b"})
        self.assertEqual(self.store.connection.execute("SELECT count(*) FROM results").fetchone()[0], 2)

    def test_storage_failure_does_not_produce_ack(self):
        with patch.object(self.store, "record_result", side_effect=sqlite3.OperationalError("disk error")):
            with self.assertRaises(sqlite3.OperationalError):
                self.session.consume(frame("result", event_id=1, data={}))

    def test_gap_is_explicit_and_persisted(self):
        ack, _ = self.session.consume(frame("gap", from_event_id=1, through_event_id=45))
        self.assertIsNone(ack)
        self.assertEqual(self.store.connection.execute("SELECT first_id,last_id FROM gaps").fetchone(), (1, 45))

    def test_invalid_frames_and_changed_session_are_rejected(self):
        for data in (b"{}\n", b"{bad}\n", b"x" * 65537, b"{}", b'\xff\n',
                     json.dumps({**hello(), "protocol": True}).encode() + b"\n",
                     json.dumps(frame("snapshot", snapshot_id=1, data={"value": float("nan")})).encode() + b"\n"):
            with self.subTest(data=data[:30]), self.assertRaises(ProtocolError):
                decode_line(data)
        for message in (frame("snapshot", snapshot_id=True, data={}),
                        frame("snapshot", snapshot_id=1, data={"identity": []}),
                        frame("result", event_id=-1, data={}), frame("command", data={}),
                        {**frame("snapshot", snapshot_id=1, data={}), "session_id": "other"}):
            with self.subTest(message=message), self.assertRaises(ProtocolError):
                self.session.consume(message)

    def test_snapshot_is_not_a_result_receipt(self):
        self.session.consume(frame("snapshot", snapshot_id=1, data={"last_result": {"attempt_id": 1}}))
        self.assertEqual(self.store.connection.execute("SELECT count(*) FROM results").fetchone()[0], 0)

    def test_missing_result_requires_an_explicit_gap(self):
        with self.assertRaises(ProtocolError):
            self.session.consume(frame("result", event_id=2, data={}))
        self.session.consume(frame("gap", from_event_id=1, through_event_id=1))
        ack, _ = self.session.consume(frame("result", event_id=2, data={}))
        self.assertEqual(ack["event_id"], 2)


HARNESS = os.environ.get("RSMODS_BRIDGE_TEST_EXE")


class Harness:
    def __init__(self, port=None):
        if port is None:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", 0))
                port = probe.getsockname()[1]
        self.port = port
        self.directory = TemporaryDirectory()
        self.error_path = Path(self.directory.name) / "native.log"
        self.errors = self.error_path.open("w", encoding="utf-8")
        self.process = subprocess.Popen([HARNESS, str(port)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=self.errors, text=True)
        if self.process.stdout.readline().strip() != "READY":
            raise RuntimeError("native harness did not start")

    def command(self, command):
        self.process.stdin.write(command + "\n")
        self.process.stdin.flush()
        if command != "stop":
            reply = self.process.stdout.readline().strip() if command.startswith("hud") else None
            if self.process.stdout.readline().strip() != "DONE":
                raise RuntimeError("native harness command failed")
            return reply

    def connect(self):
        deadline = time.monotonic() + 3
        while True:
            try:
                connection = socket.create_connection(("127.0.0.1", self.port), timeout=1)
                connection.settimeout(2)
                return connection
            except OSError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.02)

    def stop(self):
        try:
            if self.process.poll() is None:
                self.command("stop")
                self.process.wait(timeout=2)
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait(timeout=2)
            self.process.stdin.close()
            self.process.stdout.close()
            self.errors.close()
            self.directory.cleanup()


def send(connection, message):
    connection.sendall(json.dumps(message).encode() + b"\n")


def read(stream):
    return decode_line(stream.readline())


def negotiate(connection):
    send(connection, {"type": "hello", "protocol": 1})
    stream = connection.makefile("rb")
    greeting = read(stream)
    snapshot = read(stream)
    if greeting["type"] != "hello" or snapshot["type"] != "snapshot":
        raise AssertionError("expected hello and initial snapshot")
    return stream, greeting


@unittest.skipUnless(HARNESS, "set RSMODS_BRIDGE_TEST_EXE to run actual native transport tests")
class TestNativeTelemetryBridge(unittest.TestCase):
    def setUp(self):
        self.harness = Harness()

    def tearDown(self):
        self.harness.stop()

    def wait_for_hud(self, expected):
        deadline = time.monotonic() + 2
        while (actual := self.harness.command("hud")) != expected:
            if time.monotonic() >= deadline:
                self.fail(f"Expected HUD status {expected!r}, got {actual!r}")
            time.sleep(0.01)

    def test_hud_status_is_scoped_to_sent_snapshot_and_connection(self):
        self.harness.command("attempt")
        with self.harness.connect() as connection, connection.makefile("rb") as stream:
            send(connection, {"type": "hello", "protocol": 1, "capabilities": ["attempt_status_v1"]})
            hello, current, result = read(stream), read(stream), read(stream)
            self.assertEqual(hello["capabilities"], ["attempt_status_v1"])
            session = hello["session_id"]
            status = {"type": "attempt_status", "protocol": 1, "session_id": session,
                      "attempt_id": 1, "snapshot_id": current["snapshot_id"],
                      "state": "valid", "reason": "none", "ap_connected": False}
            send(connection, status)
            self.wait_for_hud("20=AP Eligible|30=Server offline|")
            self.assertEqual(self.harness.command("hud-rr"), "20=AP Invalid|30=Riff Repeater opened|")
            self.assertEqual(self.harness.command("hud-review"), "")
            self.harness.command("restart")
            restarted = read(stream)
            self.assertEqual(self.harness.command("hud"), "20=AP Checking|")
            send(connection, status)
            # A result ACK acts as a barrier for the preceding rejected status.
            send(connection, {"type": "ack", "protocol": 1, "session_id": session,
                              "event_id": result["event_id"]})
            self.harness.command("result")
            self.assertEqual(read(stream)["event_id"], 2)
            self.assertEqual(self.harness.command("hud"), "20=AP Checking|")

            send(connection, {**status, "attempt_id": 2, "snapshot_id": restarted["snapshot_id"]})
            self.wait_for_hud("20=AP Eligible|30=Server offline|")
            send(connection, {**status, "attempt_id": 2, "snapshot_id": restarted["snapshot_id"],
                              "ap_connected": True})
            send(connection, {"type": "ack", "protocol": 1, "session_id": session, "event_id": 2})
            self.harness.command("result")
            self.assertEqual(read(stream)["event_id"], 3)
            send(connection, {"type": "ack", "protocol": 1, "session_id": session, "event_id": 3})
            self.assertEqual(self.harness.command("hud"), "20=AP Eligible|30=Server offline|")
            self.assertEqual(self.harness.command("hud-expired"), "20=AP Unavailable|")
        self.wait_for_hud("20=AP Unavailable|30=Client disconnected|")
        with self.harness.connect() as connection:
            stream, hello = negotiate(connection)
            self.assertNotIn("capabilities", hello)
            self.assertEqual(self.harness.command("hud"), "")
            stream.close()

    def test_deathlink_status_displays_existing_native_reason(self):
        self.harness.command('attempt')
        with self.harness.connect() as connection, connection.makefile('rb') as stream:
            send(connection, {'type': 'hello', 'protocol': 1, 'capabilities': ['attempt_status_v1']})
            hello, current, _ = read(stream), read(stream), read(stream)
            send(connection, {'type': 'attempt_status', 'protocol': 1, 'session_id': hello['session_id'],
                              'attempt_id': 1, 'snapshot_id': current['snapshot_id'],
                              'state': 'invalid', 'reason': 'deathlink', 'ap_connected': True})
            self.wait_for_hud('20=AP Invalid|30=DeathLink received|')

    def test_gap_clears_eligibility_and_rejects_in_flight_status(self):
        self.harness.command("attempt")
        with self.harness.connect() as connection, connection.makefile("rb") as stream:
            send(connection, {"type": "hello", "protocol": 1, "capabilities": ["attempt_status_v1"]})
            hello, current, result = read(stream), read(stream), read(stream)
            base = {"protocol": 1, "session_id": hello["session_id"]}
            status = {**base, "type": "attempt_status", "attempt_id": 1, "state": "valid",
                      "reason": "none", "ap_connected": True}
            send(connection, {**status, "snapshot_id": current["snapshot_id"]})
            self.wait_for_hud("20=AP Eligible|")
            self.harness.command("attempt")
            in_flight = read(stream)
            self.harness.command("burst")
            send(connection, {**base, "type": "ack", "event_id": result["event_id"]})
            self.assertEqual(read(stream)["type"], "gap")
            retained = read(stream)
            self.assertEqual(self.harness.command("hud"), "20=AP Invalid|30=Result history lost|")
            send(connection, {**status, "snapshot_id": in_flight["snapshot_id"]})
            send(connection, {**base, "type": "ack", "event_id": retained["event_id"]})
            self.assertEqual(read(stream)["event_id"], retained["event_id"] + 1)
            self.assertEqual(self.harness.command("hud"), "20=AP Invalid|30=Result history lost|")
            self.harness.command("restart")
            restarted = read(stream)
            send(connection, {**status, "snapshot_id": restarted["snapshot_id"], "attempt_id": 2})
            self.wait_for_hud("20=AP Eligible|")

    def test_unacknowledged_result_replays_and_acknowledged_result_does_not(self):
        with self.harness.connect() as connection:
            stream, greeting = negotiate(connection)
            result = read(stream)
            self.assertEqual(result["event_id"], 1)
            stream.close()  # Deliberately disconnect before acknowledging.
        with self.harness.connect() as connection:
            stream, again = negotiate(connection)
            self.assertEqual(again["session_id"], greeting["session_id"])
            replay = read(stream)
            self.assertEqual(replay, result)
            send(connection, {"type": "ack", "protocol": 1, "session_id": again["session_id"], "event_id": 1})
            self.harness.command("result")
            self.assertEqual(read(stream)["event_id"], 2)
            send(connection, {"type": "ack", "protocol": 1, "session_id": again["session_id"], "event_id": 2})
            time.sleep(0.05)
            stream.close()
        with self.harness.connect() as connection:
            stream, final = negotiate(connection)
            self.assertEqual(final["acknowledged_through"], 2)
            self.harness.command("result")
            self.assertEqual(read(stream)["event_id"], 3)
            stream.close()

    def test_bounded_journal_announces_overflow(self):
        self.harness.command("burst")
        with self.harness.connect() as connection:
            stream, greeting = negotiate(connection)
            self.assertEqual(greeting["result_capacity"], 256)
            self.assertEqual(greeting["oldest_event_id"], 46)
            gap = read(stream)
            self.assertEqual((gap["type"], gap["from_event_id"], gap["through_event_id"]), ("gap", 1, 45))
            self.assertEqual(read(stream)["event_id"], 46)
            stream.close()

    def test_fragmented_hello_and_invalid_gameplay_command(self):
        with self.harness.connect() as connection:
            line = b'{"type":"hello","protocol":1}\n'
            for part in (line[:4], line[4:15], line[15:]):
                connection.sendall(part)
            stream = connection.makefile("rb")
            self.assertEqual(read(stream)["type"], "hello")
            self.assertEqual(read(stream)["type"], "snapshot")
            self.assertEqual(read(stream)["type"], "result")
            send(connection, {"type": "restart_song", "protocol": 1})
            self.assertEqual(stream.readline(), b"")
            stream.close()

    def test_bad_session_ack_disconnects_without_consuming_result(self):
        with self.harness.connect() as connection:
            stream, _ = negotiate(connection)
            self.assertEqual(read(stream)["event_id"], 1)
            send(connection, {"type": "ack", "protocol": 1, "session_id": "wrong", "event_id": 1})
            self.assertEqual(stream.readline(), b"")
            stream.close()
        with self.harness.connect() as connection:
            stream, _ = negotiate(connection)
            self.assertEqual(read(stream)["event_id"], 1)
            stream.close()

    def test_invalid_protocol_and_oversized_input_leave_listener_usable(self):
        for payload in (b"{bad}\n", b'{"type":"hello","protocol":2}\n', b"x" * 5000):
            with self.harness.connect() as connection:
                connection.sendall(payload)
                try:
                    self.assertEqual(connection.recv(1), b"")
                except ConnectionResetError:
                    pass
        with self.harness.connect() as connection:
            stream, _ = negotiate(connection)
            self.assertEqual(read(stream)["event_id"], 1)
            stream.close()

    def test_occupied_port_does_not_replace_existing_listener(self):
        with self.harness.connect():
            pass
        second = Harness(port=self.harness.port)
        try:
            deadline = time.monotonic() + 2
            while "bind_or_listen" not in second.error_path.read_text(encoding="utf-8"):
                if time.monotonic() >= deadline:
                    self.fail("second listener did not report occupied port")
                time.sleep(0.02)
            with self.harness.connect() as connection:
                stream, _ = negotiate(connection)
                self.assertEqual(read(stream)["event_id"], 1)
                stream.close()
        finally:
            second.stop()

    def test_missing_handshake_times_out(self):
        with self.harness.connect() as connection:
            connection.settimeout(7)
            self.assertEqual(connection.recv(1), b"")
        with self.harness.connect() as connection:
            stream, _ = negotiate(connection)
            self.assertEqual(read(stream)["event_id"], 1)
            stream.close()

    def test_stop_does_not_wait_for_a_slow_reader(self):
        with self.harness.connect() as connection:
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024)
            send(connection, {"type": "hello", "protocol": 1})
            self.harness.command("pressure")  # Do not read server frames.
            started = time.monotonic()
            self.harness.command("stop")
            self.harness.process.wait(timeout=2)
            self.assertLess(time.monotonic() - started, 1.5)

    def test_python_receiver_sends_hud_status_and_acknowledges_native_result(self):
        def attempt_status(message):
            return {"type": "attempt_status", "protocol": 1, "session_id": message["session_id"],
                    "attempt_id": message["data"]["attempt"]["id"], "snapshot_id": message["snapshot_id"],
                    "state": "valid", "reason": "none", "ap_connected": True}

        async def receive(store):
            reader, writer = await asyncio.open_connection("127.0.0.1", self.harness.port, limit=65536)
            task = asyncio.create_task(receive_connection(reader, writer, store, attempt_status=attempt_status))
            try:
                async with asyncio.timeout(3):
                    while store.connection.execute("SELECT count(*) FROM results").fetchone()[0] != 1:
                        await asyncio.sleep(0.01)
                    self.wait_for_hud("20=AP Eligible|")
                    await asyncio.sleep(0.1)
            finally:
                writer.close()
                await writer.wait_closed()
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        # Wait for asynchronous listener startup before asyncio opens a connection.
        with self.harness.connect():
            pass
        self.harness.command("attempt")
        with TemporaryDirectory() as directory:
            store = EventStore(Path(directory) / "events.sqlite3")
            try:
                with redirect_stdout(StringIO()):
                    asyncio.run(receive(store))
                self.assertEqual(store.connection.execute("SELECT event_id FROM results").fetchone()[0], 1)
            finally:
                store.close()
        with self.harness.connect() as connection:
            stream, greeting = negotiate(connection)
            self.assertEqual(greeting["acknowledged_through"], 1)
            stream.close()
