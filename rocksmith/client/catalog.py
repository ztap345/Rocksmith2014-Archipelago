"""Local Rocksmith metadata lookup for the external client; generation does not use it.

Scan metadata from the client's Catalog tab, then run:
    python rocksmith/client/catalog.py summary <catalog.json>
    python rocksmith/client/catalog.py resolve <catalog.json> <arrangement-id> [...]

This module uses only the standard library. It does not import worlds, register a
game, connect to a server, scan archives, or award checks. Labels are derived
from manifest fields; exact numbered/bonus UI wording remains unverified.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
from typing import Any


SCHEMA_VERSION = 1
MAX_CATALOG_BYTES = 64 * 1024 * 1024
ID_PATTERN = re.compile(r"[0-9A-Fa-f]{32}\Z")
TUNING_FILTERS = {"all", "standard_only", "standard_and_drop_only"}


class CatalogError(ValueError):
    """Invalid or unsupported catalog data."""


def normalize_id(value: object) -> str | None:
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        return None
    return value.upper()


def _text(row: dict[str, Any], name: str, required: bool = False) -> str | None:
    value = row.get(name)
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{name} must be a nonempty string")
    return value


def _integer(row: dict[str, Any], name: str, choices: set[int] | None = None) -> int | None:
    value = row.get(name)
    if value is None:
        return None
    if type(value) is not int or value < 0 or (choices is not None and value not in choices):
        raise CatalogError(f"{name} has an invalid integer value")
    return value


def parse_tuning(value):
    """Six offsets relative to Rocksmith's standard string pitches; absent stays unknown."""
    if value is None:
        return None
    if (not isinstance(value, (list, tuple)) or len(value) != 6
            or any(item is not None and type(item) is not int for item in value)):
        raise CatalogError("tuning must contain six integer/null string offsets or be null")
    return tuple(value)


def tuning_family(tuning, route):
    if tuning is None or route not in {"Lead", "Rhythm", "Bass"}:
        return "unknown"
    active = tuning[:4] if route == "Bass" else tuning
    if any(value is None for value in active):
        return "unknown"
    if len(set(active)) == 1:
        return "standard"
    if len(set(active[1:])) == 1 and active[0] == active[1] - 2:
        return "drop"
    return "other"


def tuning_allowed(family, policy):
    return (policy == "all" or family == "standard"
            or (policy == "standard_and_drop_only" and family == "drop"))


@dataclass(frozen=True)
class Arrangement:
    persistent_id: str
    archive: str
    song_key: str | None
    song_event: str | None
    title: str | None
    artist: str | None
    arrangement_name: str | None
    arrangement_type: int | None
    route_mask: int | None
    path_lead: int | None
    path_rhythm: int | None
    path_bass: int | None
    represent: int | None
    bonus: int | None
    shipping: bool | None
    song_partition: int | None
    arrangement_sort: int | None
    song_length_s: float | None
    tuning: tuple[int | None, ...] | None = None
    cent_offset: float | None = None

    @classmethod
    def from_dict(cls, row: object) -> Arrangement:
        if not isinstance(row, dict):
            raise CatalogError("arrangement must be an object")
        persistent_id = normalize_id(row.get("persistent_id"))
        if persistent_id is None:
            raise CatalogError("persistent_id must contain exactly 32 hexadecimal characters")
        shipping = row.get("shipping")
        if shipping is not None and type(shipping) is not bool:
            raise CatalogError("shipping must be boolean or null")
        duration = row.get("song_length_s")
        if duration is not None:
            if type(duration) not in (int, float):
                raise CatalogError("song_length_s must be finite and nonnegative or null")
            try:
                duration = float(duration)
            except OverflowError as error:
                raise CatalogError("song_length_s is too large") from error
            if not math.isfinite(duration) or duration < 0:
                raise CatalogError("song_length_s must be finite and nonnegative or null")
        cent_offset = row.get("cent_offset")
        if cent_offset is not None:
            if type(cent_offset) not in (int, float):
                raise CatalogError("cent_offset must be finite or null")
            try:
                cent_offset = float(cent_offset)
            except OverflowError as error:
                raise CatalogError("cent_offset is too large") from error
            if not math.isfinite(cent_offset):
                raise CatalogError("cent_offset must be finite or null")
        return cls(
            persistent_id=persistent_id,
            archive=_text(row, "archive", required=True),
            **{name: _text(row, name) for name in (
                "song_key", "song_event", "title", "artist", "arrangement_name")},
            **{name: _integer(row, name) for name in (
                "arrangement_type", "route_mask", "song_partition", "arrangement_sort")},
            **{name: _integer(row, name, {0, 1}) for name in (
                "path_lead", "path_rhythm", "path_bass", "represent", "bonus")},
            shipping=shipping,
            song_length_s=duration,
            tuning=parse_tuning(row.get("tuning")),
            cent_offset=cent_offset,
        )

    @property
    def route(self) -> str | None:
        route = {1: "Lead", 2: "Rhythm", 4: "Bass"}.get(self.route_mask)
        if route is None:
            return None
        # Missing flags remain unknown; explicitly conflicting flags are rejected.
        for bit, flag in ((1, self.path_lead), (2, self.path_rhythm), (4, self.path_bass)):
            if flag is not None and flag != int(self.route_mask == bit):
                return None
        return route

    @property
    def variant(self) -> str:
        if self.bonus == 1:
            return "bonus"
        if self.represent == 0:
            return "alternate"
        if self.represent == 1 and self.bonus == 0:
            return "primary"
        return "unknown"

    @property
    def tuning_family(self) -> str:
        return tuning_family(self.tuning, self.route)

    @property
    def unsupported_reason(self) -> str | None:
        if (self.arrangement_name or "").casefold() == "vocals":
            return "non_instrument"
        if self.shipping is False:
            return "non_shipping"
        if self.route is None:
            return "unknown_or_conflicting_route"
        if not self.song_key or not self.title or not self.artist:
            return "missing_song_metadata"
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            **asdict(self), "tuning": list(self.tuning) if self.tuning is not None else None,
            "tuning_family": self.tuning_family, "route": self.route, "variant": self.variant,
            "playable": self.unsupported_reason is None,
            "unsupported_reason": self.unsupported_reason,
            "label_source": "manifest_fields", "numbered_label": None,
        }


@dataclass(frozen=True)
class Resolution:
    status: str
    persistent_id: str | None
    matches: tuple[Arrangement, ...] = ()
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "persistent_id": self.persistent_id,
                "reason": self.reason, "matches": [record.to_dict() for record in self.matches]}


class Catalog:
    def __init__(self, records: tuple[Arrangement, ...], complete: bool):
        self.records = records
        self.complete = complete
        index: dict[str, list[Arrangement]] = defaultdict(list)
        for record in records:
            index[record.persistent_id].append(record)
        self._index = {key: tuple(value) for key, value in index.items()}

    @classmethod
    def from_dict(cls, data: object) -> Catalog:
        if not isinstance(data, dict) or type(data.get("schema_version")) is not int:
            raise CatalogError("catalog must have an integer schema_version")
        if data["schema_version"] != SCHEMA_VERSION:
            raise CatalogError(f"unsupported schema_version: {data['schema_version']}")
        if type(data.get("complete")) is not bool:
            raise CatalogError("complete must be boolean")
        rows = data.get("arrangements")
        if not isinstance(rows, list):
            raise CatalogError("arrangements must be an array")
        records = []
        for number, row in enumerate(rows):
            try:
                records.append(Arrangement.from_dict(row))
            except CatalogError as error:
                raise CatalogError(f"arrangements[{number}]: {error}") from error
        return cls(tuple(records), data["complete"])

    @classmethod
    def load(cls, path: str | Path) -> Catalog:
        with Path(path).open("rb") as stream:
            content = stream.read(MAX_CATALOG_BYTES + 1)
        if len(content) > MAX_CATALOG_BYTES:
            raise CatalogError("catalog exceeds 64 MiB")
        try:
            data = json.loads(content.decode("utf-8-sig"))
        except (UnicodeError, ValueError) as error:
            raise CatalogError(f"invalid catalog JSON: {error}") from error
        return cls.from_dict(data)

    def resolve(self, persistent_id: object) -> Resolution:
        key = normalize_id(persistent_id)
        if key is None:
            return Resolution("invalid_id", None)
        records = self._index.get(key, ())
        if not self.complete:
            return Resolution("incomplete_catalog", key, records, "one or more archives failed to scan")
        if not records:
            return Resolution("unresolved", key)
        if len(records) > 1:
            return Resolution("ambiguous", key, records, "multiple manifest entries share this ID")
        reason = records[0].unsupported_reason
        return Resolution("unsupported" if reason else "resolved", key, records, reason)

    def summary(self) -> dict[str, Any]:
        resolutions = [self.resolve(key) for key in sorted(self._index)]
        return {
            "schema_version": SCHEMA_VERSION, "complete": self.complete,
            "arrangement_records": len(self.records), "distinct_ids": len(self._index),
            "id_status_counts": dict(Counter(result.status for result in resolutions)),
            "playable_routes": dict(Counter(result.matches[0].route for result in resolutions
                                           if result.status == "resolved")),
            "playable_tuning_families": dict(Counter(result.matches[0].tuning_family for result in resolutions
                                                    if result.status == "resolved")),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    summary = commands.add_parser("summary", help="validate a catalog and summarize its entries")
    summary.add_argument("catalog", type=Path)
    resolve = commands.add_parser("resolve", help="resolve live arrangement IDs without guessing")
    resolve.add_argument("catalog", type=Path)
    resolve.add_argument("ids", nargs="+")
    args = parser.parse_args(argv)
    try:
        catalog = Catalog.load(args.catalog)
        if args.command == "summary":
            output = catalog.summary()
            success = catalog.complete
        else:
            results = [catalog.resolve(key) for key in args.ids]
            output = {"schema_version": SCHEMA_VERSION, "complete": catalog.complete,
                      "results": [result.to_dict() for result in results]}
            success = all(result.status == "resolved" for result in results)
    except (CatalogError, OSError) as error:
        parser.exit(2, f"Catalog error: {error}\n")
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if success else 2


if __name__ == "__main__":
    raise SystemExit(main())
