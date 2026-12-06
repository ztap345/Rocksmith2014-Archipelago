"""Small shared YAML/slot-data policies; no catalog, client or AP imports."""

PATHS = frozenset({"lead", "rhythm", "bass"})
VARIANTS = frozenset({"primary", "alternate", "bonus", "unknown"})


def validate_selection(value, choices, name):
    if (not isinstance(value, (list, tuple, set, frozenset)) or not value
            or any(not isinstance(item, str) for item in value)):
        raise ValueError(f"{name} must be a nonempty selection of {', '.join(sorted(choices))}.")
    result = frozenset(value)
    if not result <= choices:
        raise ValueError(f"Invalid {name}; choose from {', '.join(sorted(choices))}.")
    return result


def arrangement_filters(slot_data):
    result = []
    for name, choices in (("allowed_paths", PATHS), ("allowed_variants", VARIANTS)):
        if name not in slot_data and slot_data["schema_version"] < 3:
            selected = choices
        else:
            value = slot_data.get(name)
            if not isinstance(value, list):
                raise ValueError(f"Slot data must contain an {name} list.")
            selected = validate_selection(value, choices, name)
        if slot_data["schema_version"] < 3 and selected != choices:
            raise ValueError("Path and variant filters require slot-data schema 3.")
        result.append(selected)
    return tuple(result)
