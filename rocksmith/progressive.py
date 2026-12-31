"""Per-song progressive stages, shared by generation, client access and presentation."""
from collections import Counter

from .progression import MAX_SONGS, SONG_UNLOCK_IDS, song_unlock_name

PROGRESSIVE_ITEM_IDS = {song: 0x52530600 + song for song in range(1, MAX_SONGS + 1)}


def item_name(song):
    return f'Song {song:02d} Progressive Unlock'


def enabled(data):
    return data['schema_version'] >= 9 and data.get('progressive_path_unlocks') is True


def stages(data):
    from .paths import PATH_ORDER
    starting = set(data['starting_paths'])
    return (tuple(path for path in PATH_ORDER if path in starting), *(
        (path,) for path in PATH_ORDER if path in data['allowed_paths'] and path not in starting))


def stage(data, song, received_ids):
    initial = int(data['checks'][song - 1]['required_item_id'] is None)
    return min(len(stages(data)), initial + Counter(received_ids)[PROGRESSIVE_ITEM_IDS[song]])


def access_name(data, song):
    return item_name(song) if enabled(data) else song_unlock_name(song)


def access_id(data, song):
    return PROGRESSIVE_ITEM_IDS[song] if enabled(data) else SONG_UNLOCK_IDS[song]
