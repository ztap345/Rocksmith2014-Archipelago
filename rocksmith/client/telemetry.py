"""Read-only Rocksmith TCP diagnostic receiver. No Archipelago server connection.

Run with Python 3.13, optionally supplying --catalog.
Results are committed to a local SQLite store before they are acknowledged.
Snapshots are ephemeral; result deduplication keys are (session_id, event_id).
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

if __package__:
    from .catalog import Catalog, CatalogError
else:  # Keep the diagnostic receiver usable directly with the standard library.
    from catalog import Catalog, CatalogError

PROTOCOL = 1
ATTEMPT_STATUS_CAPABILITY = "attempt_status_v1"
DEFAULT_PORT = 53513
MAX_LINE = 65536
DEFAULT_STORE = Path("logs") / "rocksmith-ipc.sqlite3"


class ProtocolError(ValueError):
    pass


def _id(value: object, allow_zero: bool = False) -> bool:
    return type(value) is int and (0 if allow_zero else 1) <= value <= 2**63 - 1


def decode_line(line: bytes) -> dict[str, Any]:
    if len(line) > MAX_LINE or not line.endswith(b"\n"):
        raise ProtocolError("invalid message size or missing newline")
    try:
        value = json.loads(line.decode("utf-8"), parse_constant=lambda token: _bad_constant(token))
    except (UnicodeError, ValueError) as error:
        raise ProtocolError(f"invalid JSON frame: {error}") from error
    if not isinstance(value, dict) or type(value.get("protocol")) is not int or value["protocol"] != PROTOCOL:
        raise ProtocolError("unsupported protocol")
    if not isinstance(value.get("session_id"), str) or not 1 <= len(value["session_id"]) <= 128:
        raise ProtocolError("missing session identity")
    return value


def _bad_constant(token: str) -> None:
    raise ValueError(f"non-finite JSON constant: {token}")


class EventStore:
    """Durable diagnostic receipt, independent of future AP location reporting."""
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.execute("PRAGMA synchronous=FULL")
        self.connection.execute("CREATE TABLE IF NOT EXISTS results "
                                "(session_id TEXT NOT NULL, event_id INTEGER NOT NULL, payload TEXT NOT NULL, "
                                "received_utc TEXT NOT NULL, PRIMARY KEY(session_id, event_id))")
        self.connection.execute("CREATE TABLE IF NOT EXISTS gaps "
                                "(session_id TEXT NOT NULL, first_id INTEGER NOT NULL, last_id INTEGER NOT NULL, "
                                "received_utc TEXT NOT NULL, PRIMARY KEY(session_id, first_id, last_id))")
        self.connection.commit()

    def record_result(self, message: dict[str, Any]) -> bool:
        key = message["session_id"], message["event_id"]
        payload = json.dumps(message, sort_keys=True, ensure_ascii=True, allow_nan=False)
        existing = self.connection.execute("SELECT payload FROM results WHERE session_id=? AND event_id=?", key).fetchone()
        if existing:
            if existing[0] != payload:
                raise ProtocolError("result identity reused with different data")
            return False
        with self.connection:
            self.connection.execute("INSERT INTO results VALUES (?, ?, ?, ?)",
                                    (*key, payload, datetime.now(timezone.utc).isoformat()))
        return True

    def record_gap(self, message: dict[str, Any]) -> None:
        with self.connection:
            self.connection.execute("INSERT OR IGNORE INTO gaps VALUES (?, ?, ?, ?)",
                                    (message["session_id"], message["from_event_id"], message["through_event_id"],
                                     datetime.now(timezone.utc).isoformat()))

    def close(self) -> None:
        self.connection.close()


class Session:
    def __init__(self, store: EventStore):
        self.store = store
        self.session_id: str | None = None
        self.next_event_id = 1

    def consume(self, message: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
        kind = message.get("type")
        if self.session_id is None:
            if kind != "hello" or message.get("read_only") is not True:
                raise ProtocolError("expected read-only server hello")
            if not all(_id(message.get(key), allow_zero=True) for key in ("last_event_id", "acknowledged_through")):
                raise ProtocolError("invalid server journal state")
            if message["acknowledged_through"] > message["last_event_id"]:
                raise ProtocolError("acknowledgment exceeds journal")
            self.session_id = message["session_id"]
            self.next_event_id = message["acknowledged_through"] + 1
            return None, True
        if message["session_id"] != self.session_id:
            raise ProtocolError("session changed without reconnect")
        if kind == "snapshot":
            if not _id(message.get("snapshot_id"), allow_zero=True) or not isinstance(message.get("data"), dict):
                raise ProtocolError("invalid snapshot")
            for field in ("attempt", "identity", "timer", "hooks"):
                if field in message["data"] and not isinstance(message["data"][field], dict):
                    raise ProtocolError(f"invalid snapshot {field}")
            return None, True
        if kind == "result":
            if not _id(message.get("event_id")) or not isinstance(message.get("data"), dict):
                raise ProtocolError("invalid result")
            if message["event_id"] != self.next_event_id:
                raise ProtocolError("result sequence skipped without an explicit gap")
            # SQLite commit completes before the ACK is returned to the writer.
            inserted = self.store.record_result(message)
            self.next_event_id = message["event_id"] + 1
            return {"type": "ack", "protocol": PROTOCOL, "session_id": self.session_id,
                    "event_id": message["event_id"]}, inserted
        if kind == "gap":
            if not _id(message.get("from_event_id")) or not _id(message.get("through_event_id")) or \
                    message["from_event_id"] > message["through_event_id"] or \
                    message["from_event_id"] != self.next_event_id:
                raise ProtocolError("invalid journal gap")
            self.store.record_gap(message)
            self.next_event_id = message["through_event_id"] + 1
            return None, True
        raise ProtocolError(f"unexpected server message: {kind}")


def resolved_data(data: dict[str, Any], catalog: Catalog | None) -> dict[str, Any] | None:
    if catalog is None:
        return None
    key = data.get("arrangement_id_candidate")
    if key is None:
        key = data.get("identity", {}).get("arrangement_id")
    return catalog.resolve(key).to_dict()


async def connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, store: EventStore,
                     catalog: Catalog | None = None, verbose: bool = False, observer=None,
                     diagnostic: bool = True, attempt_status=None) -> None:
    session = Session(store)
    hello = {"type": "hello", "protocol": PROTOCOL, "client": "rocksmith-diagnostic"}
    if attempt_status is not None:
        hello.update(client="rocksmith-archipelago", capabilities=[ATTEMPT_STATUS_CAPABILITY])
    writer.write(json.dumps(hello).encode() + b"\n")
    await asyncio.wait_for(writer.drain(), timeout=5)
    hud_negotiated = False
    last_display = 0.0
    last_state = None
    while True:
        try:
            line = await asyncio.wait_for(reader.readline(), timeout=10)
        except ValueError as error:
            raise ProtocolError("frame exceeds receiver limit") from error
        if not line:
            return
        message = decode_line(line)
        acknowledgment, inserted = session.consume(message)
        kind = message["type"]
        if kind == "hello":
            capabilities = message.get("capabilities")
            hud_negotiated = (attempt_status is not None and isinstance(capabilities, list)
                              and ATTEMPT_STATUS_CAPABILITY in capabilities)
        if observer:
            # Gameplay decisions/outbox must be durable before acknowledging a result.
            # Call on replay too: a crash may have committed the raw receipt before the decision.
            observer(message)
        if acknowledgment:
            writer.write(json.dumps(acknowledgment).encode() + b"\n")
            await asyncio.wait_for(writer.drain(), timeout=5)
        if hud_negotiated and kind == "snapshot":
            status = attempt_status(message)
            if status is not None:
                writer.write(json.dumps(status).encode() + b"\n")
                await asyncio.wait_for(writer.drain(), timeout=5)
        if not diagnostic:
            continue
        if kind == "hello":
            print(f"[ipc] connected session={session.session_id} acknowledged={message['acknowledged_through']}", flush=True)
        elif kind == "gap":
            print(f"[ipc] RESULT GAP: {message['from_event_id']} through {message['through_event_id']} were not retained", flush=True)
        elif kind == "result":
            view = {**message, "new_receipt": inserted, "catalog": resolved_data(message["data"], catalog)}
            print("[result] " + json.dumps(view, ensure_ascii=True), flush=True)
        elif kind == "snapshot":
            data = message["data"]
            attempt = data.get("attempt", {})
            state = (data.get("menu"), attempt.get("id"), attempt.get("eligible"), data.get("rr_active"))
            now = asyncio.get_running_loop().time()
            if verbose or state != last_state or now - last_display >= 1:
                if verbose:
                    print("[snapshot] " + json.dumps(message, ensure_ascii=True), flush=True)
                else:
                    label = ""
                    resolved = resolved_data(data, catalog)
                    if resolved and resolved["status"] == "resolved":
                        record = resolved["matches"][0]
                        label = f" | {record['artist']} - {record['title']} | {record['variant']} {record['route']}"
                    print(f"[snapshot] {data.get('menu', data.get('status'))} attempt={attempt.get('id')} "
                          f"eligible={attempt.get('eligible')} active_ms={attempt.get('active_ms')} "
                          f"rr={data.get('rr_active')}{label}", flush=True)
                last_display, last_state = now, state


async def run(port: int, store: EventStore, catalog: Catalog | None, verbose: bool,
              observer=None, diagnostic: bool = True, status=None, attempt_status=None) -> None:
    last_error = None
    while True:
        writer = None
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port, limit=MAX_LINE), timeout=5)
            last_error = None
            await connection(reader, writer, store, catalog, verbose, observer, diagnostic, attempt_status)
            if diagnostic:
                print("[ipc] disconnected; waiting to reconnect", flush=True)
        except (OSError, TimeoutError, ProtocolError, sqlite3.Error) as error:
            text = str(error)
            if text != last_error:
                if diagnostic:
                    print(f"[ipc] {text}; retrying 127.0.0.1:{port}", flush=True)
                if status:
                    status(f"Waiting for Rocksmith on 127.0.0.1:{port}: {text}")
            last_error = text
        finally:
            if writer:
                if status:
                    status("Disconnected from Rocksmith; waiting to reconnect")
                writer.close()
                try:
                    await asyncio.wait_for(writer.wait_closed(), timeout=1)
                except (OSError, TimeoutError):
                    pass
        await asyncio.sleep(1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--event-store", type=Path, default=DEFAULT_STORE)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        catalog = Catalog.load(args.catalog) if args.catalog else None
        store = EventStore(args.event_store)
    except (OSError, CatalogError, sqlite3.Error) as error:
        parser.error(str(error))
    print(f"[ipc] receiver=127.0.0.1:{args.port} event_store={args.event_store}", flush=True)
    try:
        asyncio.run(run(args.port, store, catalog, args.verbose))
    except KeyboardInterrupt:
        print("[ipc] receiver stopped", flush=True)
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
