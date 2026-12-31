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
    from .progressive import access_id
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
                or (required is not None and (type(required) is not int or required != access_id(data, index)))):
            raise ValueError("Invalid song-specific unlock requirement.")
    if not any(check["required_item_id"] is None for check in checks):
        raise ValueError("At least one starting song is required.")
    locations = {check["location_id"] for check in checks}
    goals = data.get("goal_locations")
    if (not isinstance(goals, list) or not goals or any(type(value) is not int for value in goals)
            or len(set(goals)) != len(goals) or not set(goals) <= locations):
        raise ValueError("Invalid goal-song set.")
    if data['schema_version'] >= 6:
        count = data.get('goal_song_count')
        if type(count) is not int or count != len(goals) or 'goal_mode' in data:
            raise ValueError('Invalid goal-song count or obsolete goal mode in slot data.')
        if type(data.get('goal_requires_all_accuracy_stars')) is not bool:
            raise ValueError('Invalid accuracy-star goal requirement in slot data.')
    else:
        mode = data.get("goal_mode")
        if mode not in ("all_songs", "random_subset") or (mode == "all_songs" and set(goals) != locations):
            raise ValueError("Invalid goal mode or all-songs goal set.")
        if 'goal_song_count' in data or 'goal_requires_all_accuracy_stars' in data:
            raise ValueError('Goal configuration requires slot-data schema 6.')
    if type(data.get("goal_location_id")) is not int or data["goal_location_id"] != ENCORE_LOCATION_ID:
        raise ValueError("Invalid encore location.")


def goal_checks(data, location=None):
    """Required completion/star IDs; the client verifies AP clearance and gameplay evidence."""
    from .accuracy import star_checks

    goals = set(data.get('goal_locations', []))
    if location is not None:
        goals &= {location}
    result = set(goals)
    if data['schema_version'] >= 6 and data['goal_requires_all_accuracy_stars']:
        for index, check in enumerate(data['checks'], 1):
            if check['location_id'] in goals:
                result.update(star['location_id'] for star in star_checks(data, index))
    return result
