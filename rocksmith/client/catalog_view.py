"""Read-only Catalog tab summaries; scanning and loading stay in RocksmithContext."""


def catalog_summary(catalog):
    if catalog is None:
        return ('No catalog loaded', 'Scan your installed songs or load a catalog file.',
                'folder-music-outline', 'info')
    counts = catalog.summary()
    songs = len({row.song_key for row in catalog.records if row.song_key})
    detail = (f"{songs:,} songs · {counts['id_status_counts'].get('resolved', 0):,} playable arrangements "
              f"· {len(catalog.records):,} arrangement records")
    if not catalog.complete:
        return ('Incomplete catalog', detail + '\nRescan or load a complete catalog.',
                'alert-circle-outline', 'warning')
    return ('Catalog loaded', detail, 'check-circle-outline', 'success')


def catalog_operation(ctx):
    if ctx.catalog_busy:
        title = 'Scanning installed songs' if ctx.catalog_status.startswith('Scanning') else 'Loading catalog'
        return title, 'sync', 'info'
    task = ctx.catalog_task
    if task is not None:
        if task.cancelled():
            return 'Operation cancelled', 'cancel', 'warning'
        if task.done() and (task.exception() is not None or task.result() is False):
            return 'Operation failed', 'alert-circle-outline', 'warning'
    if ctx.catalog_error:
        return 'Catalog not loaded', 'alert-circle-outline', 'warning'
    if ctx.catalog is not None and not ctx.catalog.complete:
        return 'Incomplete catalog', 'alert-circle-outline', 'warning'
    return ('Ready', 'check-circle-outline', 'success') if ctx.catalog else ('Ready to scan or load', 'information-outline', 'info')
