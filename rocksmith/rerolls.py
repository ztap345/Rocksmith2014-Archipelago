"""Generated re-roll policy. Currency is independent of Archipelago hint points."""

FIELDS = ('reroll_starting_points', 'reroll_points_per_check', 'reroll_cost', 'reroll_partial_cost')


def validate_rerolls(data):
    if data['schema_version'] < 8:
        return
    for field in FIELDS:
        if type(data.get(field)) is not int or not 0 <= data[field] <= 10000:
            raise ValueError(f'{field} must be an integer between 0 and 10000.')
    if data['reroll_partial_cost'] < data['reroll_cost']:
        raise ValueError('Partial re-roll cost cannot be lower than the normal re-roll cost.')
