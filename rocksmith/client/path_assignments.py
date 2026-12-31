"""Immutable song/package groups for path unlocks; legacy mappings stay untouched."""
from collections import defaultdict
from copy import deepcopy

from .assignments import AssignmentError, digest, identity_record, _validate_single_mapping
from .catalog import parse_tuning, tuning_allowed, tuning_family, normalize_id, CatalogError
from ..policies import arrangement_filters
from ..paths import PATH_ORDER, path_item_name
from .tuning import chart_tuning
from ..progressive import enabled as progressive, stages, item_name as progressive_name

ALGORITHM = 'sha256-paths-v1'


def chart_record(record):
    return {'persistent_id': record.persistent_id, 'route': record.route, 'variant': record.variant,
            'tuning': list(record.tuning) if record.tuning is not None else None}


def build_path_mapping(catalog, data, identity):
    if not catalog.complete:
        raise AssignmentError('The catalog is incomplete. Fix scan errors before assigning songs.')
    paths, variants = arrangement_filters(data)
    groups = defaultdict(list)
    for pid in sorted({record.persistent_id for record in catalog.records}):
        if pid in data['excluded_arrangement_ids']:
            continue
        resolution = catalog.resolve(pid)
        if resolution.matches and all(r.song_key in data['excluded_song_keys'] for r in resolution.matches):
            continue
        if resolution.status == 'ambiguous':
            raise AssignmentError(f'Catalog contains ambiguous ID {pid}; repair or exclude it.')
        if resolution.status != 'resolved':
            continue
        record = resolution.matches[0]
        if (record.route.lower() in paths and record.variant in variants
                and tuning_allowed(record.tuning_family, data['tuning_filter'])):
            groups[record.archive, record.song_key].append(record)
    groups = {key: records for key, records in groups.items()
              if any(r.variant == 'primary' and r.route.lower() in data['starting_paths'] for r in records)}
    count = len(data['checks'])
    if len(groups) < count:
        raise AssignmentError(f'Need {count} eligible song packages with a primary starting path; found {len(groups)}. '
                              'Check paths, tuning and exclusions. No partial assignment was saved.')
    ranked = sorted(groups, key=lambda key: (digest([ALGORITHM, data['assignment_seed'], *key]), key))
    assignments = []
    for check, key in zip(data['checks'], ranked):
        records = sorted(groups[key], key=lambda r: (PATH_ORDER.index(r.route.lower()), r.variant != 'primary', r.persistent_id))
        anchor = next(r for r in records if r.variant == 'primary' and r.route.lower() in data['starting_paths'])
        assignments.append({'location_id': check['location_id'], 'song_key': anchor.song_key,
                            'artist': anchor.artist, 'title': anchor.title, 'archive': anchor.archive,
                            **chart_record(anchor), 'charts': [chart_record(r) for r in records]})
    mapping = {'schema_version': 2, 'algorithm': ALGORITHM, 'identity': identity_record(identity),
               'slot_data_sha256': digest(data), 'allowed_variants': sorted(variants),
               'starting_paths': data['starting_paths'], 'assignments': assignments}
    return validate_path_mapping(mapping, data, identity)


def validate_path_mapping(value, data, identity):
    if not isinstance(value, dict) or type(value.get('schema_version')) is not int or value['schema_version'] != 2 or value.get('algorithm') != ALGORITHM:
        raise AssignmentError('Stored path mapping has an unsupported schema or algorithm.')
    if value.get('starting_paths') != data['starting_paths']:
        raise AssignmentError('Stored path mapping does not match starting paths.')
    # Reuse the established identity, metadata, JSON and anchor validation without changing old rooms.
    _validate_single_mapping({**value, 'schema_version': 1, 'algorithm': 'sha256-v1'}, data, identity)
    paths, variants = arrangement_filters(data)
    packages, seen = set(), set()
    for row in value['assignments']:
        archive = row.get('archive')
        if not isinstance(archive, str) or not archive.strip() or len(archive) > 1024:
            raise AssignmentError('Stored path mapping has invalid package metadata.')
        package = (archive, row['song_key'])
        if package in packages:
            raise AssignmentError('Stored path mapping repeats a song package.')
        packages.add(package)
        charts = row.get('charts')
        if not isinstance(charts, list) or not charts or any(not isinstance(chart, dict) for chart in charts):
            raise AssignmentError('Stored path mapping has no valid chart list.')
        anchor = None
        for chart in charts:
            if set(chart) != {'persistent_id', 'route', 'variant', 'tuning'}:
                raise AssignmentError('Stored chart contains unexpected or missing fields.')
            pid = normalize_id(chart.get('persistent_id'))
            if pid is None or pid != chart['persistent_id'] or pid in seen or pid in data['excluded_arrangement_ids']:
                raise AssignmentError('Stored path mapping has an invalid, repeated or excluded chart.')
            seen.add(pid)
            route = chart.get('route')
            if not isinstance(route, str) or route not in ('Lead', 'Rhythm', 'Bass') or route.lower() not in paths or chart.get('variant') not in variants:
                raise AssignmentError('Stored chart violates path or alternate policy.')
            if 'tuning' not in chart:
                raise AssignmentError('Stored chart is missing tuning metadata.')
            try:
                tuning = parse_tuning(chart['tuning'])
            except CatalogError as error:
                raise AssignmentError(f'Invalid stored chart tuning: {error}') from error
            if not tuning_allowed(tuning_family(tuning, route), data['tuning_filter']):
                raise AssignmentError('Stored chart violates tuning policy.')
            if pid == row['persistent_id']:
                anchor = chart
        if (anchor is None or anchor['variant'] != 'primary' or anchor['route'].lower() not in data['starting_paths']
                or any(anchor[field] != row[field] for field in ('route', 'variant', 'tuning'))):
            raise AssignmentError('Stored path mapping has no matching primary starting chart.')
    return deepcopy(value)


def chart_issue(row, chart, catalog):
    if catalog is None:
        return 'Catalog required'
    resolution = catalog.resolve(chart['persistent_id'])
    if resolution.status != 'resolved':
        return f'Catalog: {resolution.status}'
    record = resolution.matches[0]
    if (record.archive != row['archive'] or record.song_key != row['song_key']
            or record.route != chart['route'] or record.variant != chart['variant']):
        return 'Chart identity changed in local catalog'
    if record.tuning != (tuple(chart['tuning']) if chart['tuning'] is not None else None):
        return 'Chart tuning changed; rescan the catalog'
    return None


def available_charts(row, catalog):
    return [{**{key: value for key, value in row.items() if key != 'charts'}, **chart}
            for chart in row['charts'] if not chart_issue(row, chart, catalog)]


def path_local_issues(mapping, catalog):
    return {row['location_id']: 'Catalog required' if catalog is None else 'No assigned charts available locally'
            for row in mapping['assignments'] if not available_charts(row, catalog)}


def path_presentation(row, data, song, owned_paths, song_open, catalog):
    available = available_charts(row, catalog)
    summary, details = [], []
    if progressive(data):
        order = stages(data)
        current = sum(set(group) <= set(owned_paths) for group in order) if song_open else 0
        following = ' + '.join(path.title() for path in order[current]) if current < len(order) else 'All paths unlocked'
        details.append(f'Progressive stages: {current}/{len(order)}. Next: {following}.')
        details.append(f'Item: {progressive_name(song)}')
    for path in PATH_ORDER:
        if path not in data['allowed_paths']:
            continue
        charts = [chart for chart in available if chart['route'].lower() == path]
        state = ('Unavailable' if not charts else 'Song locked' if not song_open else
                 'Unlocked' if path in owned_paths else 'Locked')
        summary.append(f'{path.title()}: {state}')
        if progressive(data):
            number = next(index for index, group in enumerate(stages(data), 1) if path in group)
            item = f'{progressive_name(song)} — stage {number}'
        else:
            item = 'Starting path' if path in data['starting_paths'] else path_item_name(song, path)
        details.append(f'{path.title()}: {state} — {item}')
        for chart in row['charts']:
            if chart['route'].lower() == path:
                issue = chart_issue(row, chart, catalog)
                details.append(f"  {chart['variant'].title()} {chart['route']} · {chart_tuning(chart, catalog)} — {chart['persistent_id']}"
                               + (f' — {issue}' if issue else ''))
        if not charts:
            details.append('  No eligible assigned chart is available for this path.')
    return '\n'.join(summary), '\n'.join(details)
