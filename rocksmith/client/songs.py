"""Read-only song presentation; authorization and progression stay in the client."""

from dataclasses import dataclass

from .assignments import local_issues
from ..progressive import access_name, enabled as progressive, item_name as progressive_name
from ..accuracy import star_checks, percent_text
from .tuning import chart_tuning, search_text


@dataclass(frozen=True)
class AccuracyStar:
    tier: int
    threshold_bps: int
    location: int
    check: str


@dataclass(frozen=True)
class SongRow:
    index: int
    location: int
    name: str
    title: str
    artist: str
    arrangement: str
    access: str
    check: str
    goal: str
    access_item: str
    issue: str
    persistent_id: str
    stars: tuple[AccuracyStar, ...] = ()
    path_details: str = ''
    path_tunings: tuple[tuple[str, str], ...] = ()


def song_rows(ctx):
    if not ctx.mapping or not ctx.slot_data:
        return ()
    issues = local_issues(ctx.mapping, ctx.catalog)
    pending = ctx.gameplay.pending_checks() if ctx.gameplay else set()
    unlocked = ctx.unlocked_song_locations
    goals = set(ctx.slot_data.get('goal_locations', []))
    modern = ctx.slot_data['schema_version'] >= 4
    rows = []
    for index, (check, assignment) in enumerate(zip(ctx.slot_data['checks'], ctx.mapping['assignments']), 1):
        location = assignment['location_id']
        access = ('Waiting for server' if not ctx.mapping_confirmed else
                  'Syncing items' if not ctx.items_synced else
                  'Unlocked' if location in unlocked else 'Locked')
        clearance = ('Completed' if location in ctx.checked_locations else
                     'Pending AP confirmation' if location in pending else 'Not completed')
        if modern:
            item = access_name(ctx.slot_data, index) if check['required_item_id'] is not None else 'Starting song'
        else:
            count = check['required_song_unlocks']
            item = f'{count} Song Unlocks' if count else 'Starting song'
        # Legacy rooms do not define a required-song subset; do not invent one.
        goal = ('Goal song' if location in goals else 'Optional') if modern else 'Legacy goal'
        stars = tuple(AccuracyStar(tier, star['threshold_bps'], star['location_id'],
                                  'Completed' if star['location_id'] in ctx.checked_locations else
                                  'Pending AP confirmation' if star['location_id'] in pending else 'Not completed')
                      for tier, star in enumerate(star_checks(ctx.slot_data, index), 1))
        arrangement = f"{assignment['variant'].title()} {assignment['route']} · {chart_tuning(assignment, ctx.catalog)}"
        path_details = ''
        path_tunings = ()
        if 'charts' in assignment:
            from .path_assignments import path_presentation
            arrangement, path_details = path_presentation(assignment, ctx.slot_data, index, ctx.song_paths(index),
                                                         location in unlocked, ctx.catalog)
            if progressive(ctx.slot_data):
                item = progressive_name(index) + (' (starting stage already open)' if check['required_item_id'] is None else '')
            path_tunings = tuple((path.title(), ' / '.join(dict.fromkeys(
                chart_tuning(chart, ctx.catalog) for chart in assignment['charts'] if chart['route'].lower() == path)))
                for path in ctx.slot_data['allowed_paths'])
        rows.append(SongRow(index, location, check['name'], assignment['title'] or 'Unknown song',
                            assignment['artist'] or 'Unknown artist',
                            arrangement, access, clearance, goal, item, issues.get(location, ''),
                            assignment['persistent_id'], stars, path_details, path_tunings))
    return tuple(rows)


def visible_rows(rows, query='', access='All access', completion='All checks', goal='All songs', sort='Ready first'):
    words = query.replace('♭', 'b').replace('♯', '#').casefold().split()
    result = []
    for row in rows:
        tunings = ' '.join(label for _, label in row.path_tunings)
        text = search_text(' '.join((row.title, row.artist, row.arrangement, row.name, row.access_item, tunings)))
        if not all(word in text for word in words):
            continue
        if access != 'All access' and row.access != access:
            continue
        complete = row.check == 'Completed' and all(star.check == 'Completed' for star in row.stars)
        if completion == 'Incomplete' and complete:
            continue
        if completion == 'Completed' and not complete:
            continue
        if (completion == 'Pending' and row.check != 'Pending AP confirmation'
                and not any(star.check == 'Pending AP confirmation' for star in row.stars)):
            continue
        if goal == 'Goal songs' and row.goal != 'Goal song':
            continue
        if goal == 'Optional songs' and row.goal != 'Optional':
            continue
        result.append(row)
    keys = {
        'Ready first': lambda row: (not (row.access == 'Unlocked' and not row.issue and
                                        (row.check == 'Not completed' or any(star.check == 'Not completed' for star in row.stars))),
                                    row.goal != 'Goal song', row.index),
        'Goal first': lambda row: (row.goal != 'Goal song', row.index),
        'Check order': lambda row: row.index,
        'Song A–Z': lambda row: (row.title.casefold(), row.artist.casefold(), row.index),
        'Artist A–Z': lambda row: (row.artist.casefold(), row.title.casefold(), row.index),
    }
    return tuple(sorted(result, key=keys[sort]))


def song_details(row):
    return (f'{row.title}\n{row.artist}\n{row.arrangement}\n\n'
            f'{row.name}\nAccess: {row.access}\nCheck: {row.check}\nGoal: {row.goal}\n'
            f'Access item: {row.access_item}\n'
            + ('\nTunings:\n' + '\n'.join(f'{path}: {tuning or "No assigned chart"}'
                                         for path, tuning in row.path_tunings) + '\n' if row.path_tunings else '')
            + (f'\nPaths and charts:\n{row.path_details}\n' if row.path_details else '')
            + (f'\nUnavailable locally: {row.issue}\n' if row.issue else '')
            + (('\nAccuracy stars (eligible completed attempts):\n' + '\n'.join(
                f'Star {star.tier}: {percent_text(star.threshold_bps)} — {star.check}' for star in row.stars)) if row.stars else '')
            + f'\n\nArrangement ID: {row.persistent_id}\nAP location ID: {row.location}')
