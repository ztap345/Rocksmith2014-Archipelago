"""Deterministic first-join proposals and validation of immutable room mappings.

Standard library plus the local catalog only; generation never imports this module.
"""

from copy import deepcopy
import hashlib
import json

from .catalog import Catalog, CatalogError, TUNING_FILTERS, normalize_id, parse_tuning, tuning_allowed, tuning_family
from ..policies import VARIANTS, arrangement_filters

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


def _tuning_policy(slot_data):
    policy = slot_data.get("tuning_filter", "all" if slot_data["schema_version"] == 1 else None)
    if (not isinstance(policy, str) or policy not in TUNING_FILTERS
            or (slot_data["schema_version"] == 1 and policy != "all")):
        raise AssignmentError("Invalid tuning filter or incompatible slot-data schema.")
    return policy


def _arrangement_policy(slot_data):
    try:
        return arrangement_filters(slot_data)
    except ValueError as error:
        raise AssignmentError(str(error)) from error


def build_mapping(catalog: Catalog, slot_data: dict, identity: tuple) -> dict:
    if slot_data['schema_version'] >= 7 and slot_data['path_unlocks']:
        from .path_assignments import build_path_mapping
        return build_path_mapping(catalog, slot_data, identity)
    if not catalog.complete:
        raise AssignmentError("The catalog is incomplete. Fix the scan errors before assigning arrangements.")
    excluded_songs = set(slot_data["excluded_song_keys"])
    excluded_ids = {value.upper() for value in slot_data["excluded_arrangement_ids"]}
    policy = _tuning_policy(slot_data)
    paths, variants = _arrangement_policy(slot_data)
    eligible = []
    ambiguous = []
    unknown_tunings = 0
    for key in sorted({record.persistent_id for record in catalog.records}):
        if key in excluded_ids:
            continue
        result = catalog.resolve(key)
        if result.matches and all(record.song_key in excluded_songs for record in result.matches):
            continue
        if result.status == "ambiguous":
            ambiguous.append(key)
        elif result.status == "resolved":
            record = result.matches[0]
            if record.route.casefold() not in paths or record.variant not in variants:
                continue
            unknown_tunings += record.tuning_family == "unknown"
            if tuning_allowed(record.tuning_family, policy):
                eligible.append(record)
    if ambiguous:
        raise AssignmentError(f"Catalog contains {len(ambiguous)} ambiguous IDs. Fix or exclude them: "
                              + ", ".join(ambiguous[:5]))
    count = len(slot_data["checks"])
    if len(eligible) < count:
        rescan = (f" {unknown_tunings} arrangements have unknown tuning; rescan older catalogs."
                  if policy != "all" and unknown_tunings else "")
        raise AssignmentError(f"Need {count} eligible arrangements; found {len(eligible)} after exclusions "
                              f"and tuning filter '{policy}', paths {', '.join(sorted(paths))}, "
                              f"variants {', '.join(sorted(variants))}.{rescan} "
                              "No partial assignment was saved.")
    # Hash ranking is stable across input ordering and Python RNG implementations.
    eligible.sort(key=lambda record: (digest([ALGORITHM, slot_data["assignment_seed"], record.persistent_id]),
                                      record.persistent_id))
    result = {
        "schema_version": SCHEMA, "algorithm": ALGORITHM,
        "identity": identity_record(identity), "slot_data_sha256": digest(slot_data),
        **({"allowed_variants": sorted(variants)} if slot_data["schema_version"] >= 3 else {}),
        "assignments": [
            {"location_id": check["location_id"], "persistent_id": record.persistent_id,
             "song_key": record.song_key, "artist": record.artist, "title": record.title,
             **({'archive': record.archive} if slot_data['schema_version'] >= 8 else {}),
             "route": record.route, "variant": record.variant,
             **({"tuning": list(record.tuning) if policy != "all" and record.tuning is not None else None}
                if slot_data["schema_version"] >= 2 else {})}
            for check, record in zip(slot_data["checks"], eligible[:count])
        ],
    }
    return validate_mapping(result, slot_data, identity)


def validate_mapping(value: object, slot_data: dict, identity: tuple) -> dict:
    """Validate a server value independently of the current local catalog/pool."""
    if slot_data['schema_version'] >= 7 and slot_data['path_unlocks']:
        from .path_assignments import validate_path_mapping
        return validate_path_mapping(value, slot_data, identity)
    return _validate_single_mapping(value, slot_data, identity)


def _validate_single_mapping(value, slot_data, identity):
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
    policy = _tuning_policy(slot_data)
    paths, variants = _arrangement_policy(slot_data)
    if slot_data["schema_version"] >= 3 and value.get("allowed_variants") != sorted(variants):
        raise AssignmentError("Stored mapping does not match the room's variant policy.")
    for row, check in zip(assignments, slot_data["checks"]):
        if (not isinstance(row, dict) or type(row.get("location_id")) is not int
                or row["location_id"] != check["location_id"]):
            raise AssignmentError("Stored mapping contains an invalid or reordered check.")
        key = normalize_id(row.get("persistent_id"))
        if key is None or row["persistent_id"] != key or key in seen or key in excluded_ids:
            raise AssignmentError("Stored mapping contains an invalid, repeated or excluded arrangement ID.")
        seen.add(key)
        if slot_data['schema_version'] >= 8 and (not isinstance(row.get('archive'), str)
                                                or not row['archive'].strip() or len(row['archive']) > 1024):
            raise AssignmentError('Stored mapping contains invalid package metadata.')
        if (any(not isinstance(row.get(field), str) or not row[field].strip() or len(row[field]) > 1024
                for field in ("song_key", "artist", "title"))
                or row["song_key"] in slot_data["excluded_song_keys"]
                or row.get("route") not in {"Lead", "Rhythm", "Bass"}
                or row.get("variant") not in {"primary", "alternate", "bonus", "unknown"}):
            raise AssignmentError("Stored mapping contains excluded or invalid song/arrangement metadata.")
        if row["route"].casefold() not in paths or row["variant"] not in variants:
            raise AssignmentError("Stored mapping violates the room's path or variant filters.")
        if slot_data["schema_version"] >= 2:
            if "tuning" not in row:
                raise AssignmentError("Stored mapping is missing tuning metadata.")
            try:
                tuning = parse_tuning(row["tuning"])
            except CatalogError as error:
                raise AssignmentError(f"Stored mapping contains invalid tuning: {error}") from error
            if not tuning_allowed(tuning_family(tuning, row["route"]), policy):
                raise AssignmentError("Stored mapping violates the room's tuning filter.")
    try:
        digest(value)
    except (ValueError, TypeError) as error:
        raise AssignmentError("Stored mapping contains invalid JSON values.") from error
    return deepcopy(value)


def local_issues(mapping: dict, catalog: Catalog | None) -> dict[int, str]:
    """Library changes block affected rows; they never select replacement arrangements."""
    if mapping.get('schema_version') == 2:
        from .path_assignments import path_local_issues
        return path_local_issues(mapping, catalog)
    issues = {}
    for row in mapping["assignments"]:
        if catalog is None:
            reason = "Catalog required"
        else:
            result = catalog.resolve(row["persistent_id"])
            if result.status != "resolved":
                reason = f"Catalog: {result.status}"
            elif (result.matches[0].song_key != row["song_key"] or result.matches[0].route != row["route"]
                  or ('archive' in row and result.matches[0].archive != row['archive'])):
                reason = "Arrangement identity changed in local catalog"
            elif row.get("tuning") is not None and result.matches[0].tuning != tuple(row["tuning"]):
                reason = "Arrangement tuning changed or is missing; rescan the local catalog"
            elif result.matches[0].variant not in mapping.get("allowed_variants", VARIANTS):
                reason = "Arrangement variant changed or is unknown in the local catalog"
            else:
                continue
        issues[row["location_id"]] = reason
    return issues
