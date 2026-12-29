"""Read-only tuning names from the catalog's standard-relative string offsets."""
from .catalog import CatalogError, parse_tuning, tuning_family

NOTES = ('C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B')
STANDARD = (4, 9, 2, 7, 11, 4)  # Low to high: E A D G B E.


def tuning_name(tuning, route):
    try:
        tuning = parse_tuning(tuning)
    except CatalogError:
        return 'Unknown tuning'
    family = tuning_family(tuning, route)
    if family == 'unknown':
        return 'Unknown tuning'
    active = tuning[:4] if route == 'Bass' else tuning
    notes = [NOTES[(pitch + offset) % 12] for pitch, offset in zip(STANDARD, active)]
    if family in ('standard', 'drop'):
        name = f'{notes[0]} Standard' if family == 'standard' else f'Drop {notes[0]}'
        shift = active[0] if family == 'standard' else active[1]
        return name + (f' ({shift:+d} st)' if abs(shift) >= 12 else '')
    # Do not guess a conventional name for custom tunings; preserve exact offsets too.
    return ' '.join(notes) + (' (' + ', '.join(f'{v:+d}' for v in active) + ' st)'
                             if any(abs(v) >= 12 for v in active) else '')


def chart_tuning(chart, catalog=None):
    tuning = chart.get('tuning')
    if tuning is None and catalog is not None:
        # Older single-chart maps did not always persist tuning. Resolve by exact ID.
        result = catalog.resolve(chart['persistent_id'])
        if result.status == 'resolved':
            tuning = result.matches[0].tuning
    return tuning_name(tuning, chart['route'])


def search_text(text):
    """Accept flat/sharp glyphs and either common enharmonic spelling in searches."""
    text = text.replace('♭', 'b').replace('♯', '#').casefold()
    pairs = (('c#', 'db'), ('eb', 'd#'), ('f#', 'gb'), ('ab', 'g#'), ('bb', 'a#'))
    # Only expand note tokens, never substrings of song/artist names.
    tokens = text.replace('/', ' ').replace('·', ' ').split()
    aliases = [alias for first, second in pairs for token, alias in ((first, second), (second, first))
               if token in tokens]
    return text + ' ' + ' '.join(aliases)
