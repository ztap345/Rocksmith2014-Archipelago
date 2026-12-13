"""Generate old-room wire fixtures without retaining binary seed files in source."""
from copy import deepcopy
from pathlib import Path
import zipfile
import zlib
from Utils import restricted_dumps, restricted_loads


def linear_slot_data(data):
    data = deepcopy(data)
    data['schema_version'] = 3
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
