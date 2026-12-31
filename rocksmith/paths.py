"""Per-song path items and access, shared by generation and the external client."""
from .policies import PATHS, validate_selection
from .progression import MAX_SONGS

PATH_ORDER = ('lead', 'rhythm', 'bass')
PATH_ITEM_IDS = {(song, path): 0x52530400 + song * 4 + index
                 for song in range(1, MAX_SONGS + 1) for index, path in enumerate(PATH_ORDER)}


def path_item_name(song, path):
    return f'Song {song:02d} {path.title()} Unlock'


def enabled(data):
    return data['schema_version'] >= 7 and data['path_unlocks']


def unlocked_paths(data, song, received_ids):
    from .progressive import enabled as progressive, stage, stages
    if progressive(data):
        return {path for group in stages(data)[:stage(data, song, received_ids)] for path in group}
    if not enabled(data):
        return set(data.get('allowed_paths', PATHS))
    owned = set(received_ids)
    return {path for path in data['allowed_paths']
            if path in data['starting_paths'] or PATH_ITEM_IDS[song, path] in owned}


def validate_paths(data):
    if data['schema_version'] >= 9:
        if type(data.get('progressive_path_unlocks')) is not bool:
            raise ValueError('Invalid progressive_path_unlocks flag.')
        if data['progressive_path_unlocks'] and data.get('path_unlocks') is not True:
            raise ValueError('Progressive Path Unlocks requires path_unlocks: true.')
    elif 'progressive_path_unlocks' in data:
        raise ValueError('Progressive path unlocks require slot-data schema 9.')
    if data['schema_version'] < 7:
        if any(key in data for key in ('path_unlocks', 'starting_paths', 'allow_alternates')):
            raise ValueError('Path options and allow_alternates require slot-data schema 7.')
        return
    if type(data.get('path_unlocks')) is not bool:
        raise ValueError('Invalid path_unlocks flag.')
    value = data.get('starting_paths')
    if (not isinstance(value, list) or any(not isinstance(item, str) for item in value)
            or len(value) != len(set(value))):
        raise ValueError('Invalid starting_paths list.')
    starting = validate_selection(value, PATHS, 'starting_paths')
    if not starting <= set(data['allowed_paths']):
        raise ValueError('Starting Paths must be a subset of Allowed Paths.')
    if enabled(data):
        count = len(data['checks'])
        items = count * len(set(data['allowed_paths']) - starting)
        filler = sum(check['required_item_id'] is None for check in data['checks']) + count * len(data['accuracy_thresholds_bps'])
        if items > filler:
            raise ValueError(f'Path unlocks need {items} item slots; only {filler} Practice filler slots are available. '
                             'Increase accuracy_stars, increase starting_paths, or choose path_unlock_mode: single_chart.')
