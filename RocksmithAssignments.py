"""Deterministic first-join proposals and validation of immutable room mappings.

Standard library plus the local catalog only; generation never imports this module.
"""

from copy import deepcopy
import hashlib
import json

from RocksmithCatalog import Catalog, normalize_id

SCHEMA = 1
ALGORITHM = "sha256-v1"


class AssignmentError(ValueError):
    pass


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode("utf-8")).hexdigest()


def validate_identity(identity: tuple) -> None:
    seed, team, slot = identity
    if (not isinstance(seed, str) or not 1 <= len(seed) <= 512
            or type(team) is not int or team < 0 or type(slot) is not int or slot < 1):
        raise AssignmentError("An authenticated seed, team and player slot are required.")


def storage_key(identity: tuple) -> str:
    validate_identity(identity)
    seed, team, slot = identity
    return f"rocksmith:arrangements:v{SCHEMA}:{digest(seed)}:{team}:{slot}"


def identity_record(identity: tuple) -> dict:
    validate_identity(identity)
    return dict(zip(("seed_name", "team", "slot"), identity))


def build_mapping(catalog: Catalog, slot_data: dict, identity: tuple) -> dict:
    if not catalog.complete:
        raise AssignmentError("The catalog is incomplete. Fix the scan errors before assigning arrangements.")
    excluded_songs = set(slot_data["excluded_song_keys"])
    excluded_ids = {value.upper() for value in slot_data["excluded_arrangement_ids"]}
    eligible = []
    ambiguous = []
    for key in sorted({record.persistent_id for record in catalog.records}):
        if key in excluded_ids:
            continue
        result = catalog.resolve(key)
        if result.matches and all(record.song_key in excluded_songs for record in result.matches):
            continue
        if result.status == "ambiguous":
            ambiguous.append(key)
        elif result.status == "resolved":
            eligible.append(result.matches[0])
    if ambiguous:
        raise AssignmentError(f"Catalog contains {len(ambiguous)} ambiguous IDs. Fix or exclude them: "
                              + ", ".join(ambiguous[:5]))
    count = len(slot_data["checks"])
    if len(eligible) < count:
        raise AssignmentError(f"Need {count} eligible arrangements; found {len(eligible)} after exclusions. "
                              "No partial assignment was saved.")
    # Hash ranking is stable across input ordering and Python RNG implementations.
    eligible.sort(key=lambda record: (digest([ALGORITHM, slot_data["assignment_seed"], record.persistent_id]),
                                      record.persistent_id))
    result = {
        "schema_version": SCHEMA, "algorithm": ALGORITHM,
        "identity": identity_record(identity), "slot_data_sha256": digest(slot_data),
        "assignments": [
            {"location_id": check["location_id"], "persistent_id": record.persistent_id,
             "song_key": record.song_key, "artist": record.artist, "title": record.title,
             "route": record.route, "variant": record.variant}
            for check, record in zip(slot_data["checks"], eligible[:count])
        ],
    }
    return validate_mapping(result, slot_data, identity)


def validate_mapping(value: object, slot_data: dict, identity: tuple) -> dict:
    """Validate a server value independently of the current local catalog/pool."""
    if (not isinstance(value, dict) or type(value.get("schema_version")) is not int
            or value["schema_version"] != SCHEMA or value.get("algorithm") != ALGORITHM):
        raise AssignmentError("Stored arrangement mapping has an unsupported schema or algorithm.")
    expected_identity = identity_record(identity)
    stored_identity = value.get("identity")
    if (not isinstance(stored_identity, dict) or type(stored_identity.get("team")) is not int
            or type(stored_identity.get("slot")) is not int or stored_identity != expected_identity
            or value.get("slot_data_sha256") != digest(slot_data)):
        raise AssignmentError("Stored mapping does not match this seed/team/slot or its slot data.")
    assignments = value.get("assignments")
    if not isinstance(assignments, list) or len(assignments) != len(slot_data["checks"]):
        raise AssignmentError("Stored mapping does not cover every generated check.")
    seen = set()
    excluded_ids = {item.upper() for item in slot_data["excluded_arrangement_ids"]}
    for row, check in zip(assignments, slot_data["checks"]):
        if (not isinstance(row, dict) or type(row.get("location_id")) is not int
                or row["location_id"] != check["location_id"]):
            raise AssignmentError("Stored mapping contains an invalid or reordered check.")
        key = normalize_id(row.get("persistent_id"))
        if key is None or row["persistent_id"] != key or key in seen or key in excluded_ids:
            raise AssignmentError("Stored mapping contains an invalid, repeated or excluded arrangement ID.")
        seen.add(key)
        if (any(not isinstance(row.get(field), str) or not row[field].strip() or len(row[field]) > 1024
                for field in ("song_key", "artist", "title"))
                or row["song_key"] in slot_data["excluded_song_keys"]
                or row.get("route") not in {"Lead", "Rhythm", "Bass"}
                or row.get("variant") not in {"primary", "alternate", "bonus", "unknown"}):
            raise AssignmentError("Stored mapping contains excluded or invalid song/arrangement metadata.")
    try:
        digest(value)
    except (ValueError, TypeError) as error:
        raise AssignmentError("Stored mapping contains invalid JSON values.") from error
    return deepcopy(value)


def local_issues(mapping: dict, catalog: Catalog | None) -> dict[int, str]:
    """Library changes block affected rows; they never select replacement arrangements."""
    issues = {}
    for row in mapping["assignments"]:
        if catalog is None:
            reason = "Catalog required"
        else:
            result = catalog.resolve(row["persistent_id"])
            if result.status != "resolved":
                reason = f"Catalog: {result.status}"
            elif result.matches[0].song_key != row["song_key"] or result.matches[0].route != row["route"]:
                reason = "Arrangement identity changed in local catalog"
            else:
                continue
        issues[row["location_id"]] = reason
    return issues
