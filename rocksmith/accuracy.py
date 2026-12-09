"""Stable accuracy locations and integer percentage thresholds shared by world/client."""

import math

from .progression import MAX_SONGS

MAX_STARS = 5
STAR_LOCATION_IDS = {(song, tier): 0x52531000 + song * 16 + tier
                     for song in range(1, MAX_SONGS + 1) for tier in range(1, MAX_STARS + 1)}


def star_name(song, tier):
    return f'Song {song:02d} — Accuracy Star {tier}'


def thresholds(count, low, high):
    if type(count) is not int or not 0 <= count <= MAX_STARS:
        raise ValueError(f'Accuracy Stars must be between 0 and {MAX_STARS}.')
    if any(type(value) is not int or not 0 <= value <= 100 for value in (low, high)):
        raise ValueError('Accuracy low/high percentages must be whole numbers from 0 to 100.')
    if not count:
        return []
    if count == 1:
        return [high * 100]
    if low >= high:
        raise ValueError('Accuracy Low Percent must be below Accuracy High Percent for multiple stars.')
    # Hundredths of a percent, rounded half up without floating-point boundaries.
    intervals = count - 1
    return [low * 100 + ((high - low) * 100 * tier + intervals // 2) // intervals
            for tier in range(count)]


def validate_accuracy(data):
    if data['schema_version'] < 5:
        if 'accuracy_thresholds_bps' in data:
            raise ValueError('Accuracy stars require slot-data schema 5.')
        return
    values = data.get('accuracy_thresholds_bps')
    if (not isinstance(values, list) or len(values) > MAX_STARS
            or any(type(value) is not int or not 0 <= value <= 10000 for value in values)
            or any(left >= right for left, right in zip(values, values[1:]))):
        raise ValueError('Invalid accuracy-star thresholds in slot data.')


def star_checks(data, song):
    return [{'location_id': STAR_LOCATION_IDS[song, tier], 'threshold_bps': threshold}
            for tier, threshold in enumerate(data.get('accuracy_thresholds_bps', []), 1)]


def unlocked_checks(data, unlocked_songs):
    result = set(unlocked_songs)
    for song, check in enumerate(data['checks'], 1):
        if check['location_id'] in unlocked_songs:
            result.update(star['location_id'] for star in star_checks(data, song))
    return result


def percent_text(basis_points):
    return f'{basis_points / 100:g}%'


def final_accuracy(data):
    """Validate the existing native final-counter contract; return reason, hits, total."""
    if data.get('accuracy_usable') is not True or data.get('counters_status') != 'available':
        return 'Final accuracy counters are unavailable or unusable', None, None
    age = data.get('counters_age_ms')
    # Matches RSMods GameplayTelemetryResult::counterFreshnessMs (protocol 1).
    if type(age) is not int or not 0 <= age <= 1000:
        return 'Final accuracy counters are stale', None, None
    hits, misses, total = (data.get(name) for name in ('notes_hit', 'notes_missed', 'notes_total'))
    if (any(type(value) is not int or not 0 <= value <= 2**31 - 1 for value in (hits, misses))
            or type(total) is not int or total <= 0 or total != hits + misses):
        return 'Invalid or zero judged-note counts', None, None
    reported = data.get('accuracy_percent')
    if (type(reported) not in (int, float) or not math.isfinite(reported) or not 0 <= reported <= 100
            or not math.isclose(reported, 100 * hits / total, rel_tol=1e-9, abs_tol=1e-6)):
        return 'Final accuracy percentage disagrees with note counts', None, None
    if data.get('counters_source') not in ('gameplay', 'pause', 'review'):
        return 'Invalid final-counter source', None, None
    return 'available', hits, total
