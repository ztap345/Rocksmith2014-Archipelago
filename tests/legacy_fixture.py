"""Generate old-room wire fixtures without retaining binary seed files in source."""
from copy import deepcopy
from pathlib import Path
import zipfile
import zlib
from Utils import restricted_dumps, restricted_loads
from worlds.rocksmith.progression import SONG_UNLOCK_IDS


def pre_progressive_slot_data(data):
    data = deepcopy(data)
    data.pop('death_link', None)
    if data['schema_version'] >= 9:
        data['schema_version'] = 8
        data.pop('progressive_path_unlocks')
        for index, check in enumerate(data['checks'], 1):
            if check['required_item_id'] is not None:
                check['required_item_id'] = SONG_UNLOCK_IDS[index]
    return data


def pre_path_slot_data(data):
    data = pre_progressive_slot_data(data)
    for key in ('reroll_starting_points', 'reroll_points_per_check', 'reroll_cost', 'reroll_partial_cost'):
        data.pop(key, None)
    if data['schema_version'] >= 7:
        data['schema_version'] = 6
        data['allowed_variants'] = ['primary', 'alternate'] if data.pop('allow_alternates') else ['primary']
        data.pop('path_unlocks')
        data.pop('starting_paths')
    return data


def linear_slot_data(data):
    data = pre_path_slot_data(data)
    data['schema_version'] = 3
    # The archived linear-room fixtures predate primary/alternate-only generation.
    data['allowed_variants'] = ['alternate', 'bonus', 'primary', 'unknown']
    for key in ('goal_mode', 'goal_locations', 'accuracy_thresholds_bps',
                'goal_song_count', 'goal_requires_all_accuracy_stars'):
        data.pop(key, None)
    for index, check in enumerate(data['checks']):
        check.pop('required_item_id', None)
        check['required_song_unlocks'] = index
    data['goal_location_id'] = data['checks'][-1]['location_id']
    return data


def linear_seed(path):
    with zipfile.ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}
    name = next(name for name in entries if name.endswith('.archipelago'))
    raw = entries[name]
    data = restricted_loads(zlib.decompress(raw[1:]))
    for slot, info in data['slot_info'].items():
        if info.game != 'Rocksmith 2014':
            continue
        config = data['slot_data'][slot] = linear_slot_data(data['slot_data'][slot])
        checks = config['checks']
        data['locations'][slot] = {check['location_id']: (0x52530001 if index == len(checks)-1 else 0x52530000, slot, 1)
                                   for index, check in enumerate(checks)}
    entries[name] = raw[:1] + zlib.compress(restricted_dumps(data), 9)
    temporary = Path(path).with_suffix('.legacy.zip')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, payload in entries.items():
            archive.writestr(name, payload)
    temporary.replace(path)
