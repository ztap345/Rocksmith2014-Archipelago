"""Stable song keys and access rules shared by generation and the client."""

MAX_SONGS = 50
LEGACY_UNLOCK_ID = 0x52530000
ENCORE_LOCATION_NAME = "Encore"
ENCORE_LOCATION_ID = 0x525301FF
SONG_UNLOCK_IDS = {index: 0x52530200 + index for index in range(1, MAX_SONGS + 1)}


def song_unlock_name(index):
    return f"Song {index:02d} Unlock"


def unlocked_locations(slot_data, received_ids):
    received_ids = list(received_ids)
    if slot_data["schema_version"] < 4:
        count = received_ids.count(LEGACY_UNLOCK_ID)
        return {check["location_id"] for check in slot_data["checks"]
                if check["required_song_unlocks"] <= count}
    owned = set(received_ids)
    return {check["location_id"] for check in slot_data["checks"]
            if check["required_item_id"] is None or check["required_item_id"] in owned}


def validate_progression(data):
    checks = data["checks"]
    if data["schema_version"] < 4:
        for index, check in enumerate(checks):
            if type(check.get("required_song_unlocks")) is not int or check["required_song_unlocks"] != index:
                raise ValueError("Invalid linear song-unlock requirement.")
        if data.get("goal_location_id") != checks[-1]["location_id"]:
            raise ValueError("Invalid linear goal location.")
        return
    for index, check in enumerate(checks, 1):
        required = check.get("required_item_id")
        if ("required_item_id" not in check or "required_song_unlocks" in check
                or (required is not None and (type(required) is not int or required != SONG_UNLOCK_IDS[index]))):
            raise ValueError("Invalid song-specific unlock requirement.")
    if not any(check["required_item_id"] is None for check in checks):
        raise ValueError("At least one starting song is required.")
    locations = {check["location_id"] for check in checks}
    goals = data.get("goal_locations")
    if (not isinstance(goals, list) or not goals or any(type(value) is not int for value in goals)
            or len(set(goals)) != len(goals) or not set(goals) <= locations):
        raise ValueError("Invalid goal-song set.")
    mode = data.get("goal_mode")
    if mode not in ("all_songs", "random_subset") or (mode == "all_songs" and set(goals) != locations):
        raise ValueError("Invalid goal mode or all-songs goal set.")
    if type(data.get("goal_location_id")) is not int or data["goal_location_id"] != ENCORE_LOCATION_ID:
        raise ValueError("Invalid encore location.")
