"""Recoverable re-roll purchases using stock AP DataStorage operations.

The initial mapping never changes. Each numbered journal key is initialized once:
concurrent buyers contend for the same next key, so only one purchase can win.
Earnings are a grow-only dictionary keyed by AP location, independent of revisions.
No transaction spans SQLite and the server: durable native receipts are replayed
idempotently into earnings, and purchases are entirely server-side journal entries.
"""

import asyncio
from copy import deepcopy
import logging
import uuid
from websockets.exceptions import ConnectionClosed

from .assignments import AssignmentError, build_mapping, digest, validate_mapping
from ..accuracy import star_checks

logger = logging.getLogger('Client')


def checks_for_song(data, number):
    return {data['checks'][number - 1]['location_id'],
            *(star['location_id'] for star in star_checks(data, number))}


def package(row, catalog=None):
    if 'archive' in row:
        return row['archive'], row['song_key']
    if catalog:
        resolution = catalog.resolve(row['persistent_id'])
        if resolution.status == 'resolved':
            record = resolution.matches[0]
            return record.archive, record.song_key
    return None, row['song_key']


def replacement(catalog, data, identity, mapping, number, rejected):
    """Reuse assignment eligibility; never substitute a sibling chart as a new song."""
    occupied = {package(row, catalog) for row in mapping['assignments']}
    for blocked in (occupied | set(rejected), occupied):
        proposal = deepcopy(data)
        proposal['checks'] = [data['checks'][number - 1]]
        proposal['excluded_arrangement_ids'] = sorted(set(data['excluded_arrangement_ids']) | {
            row.persistent_id for row in catalog.records if (row.archive, row.song_key) in blocked})
        try:
            return build_mapping(catalog, proposal, identity)['assignments'][0]
        except AssignmentError as error:
            # Retry only pool exhaustion, never ambiguous IDs or malformed catalogs.
            if not str(error).startswith('Need '):
                raise
    raise AssignmentError('No other eligible song package is available. No points were spent.')


class RerollManager:
    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = asyncio.Lock()
        self.waiters = {}
        self.refresh_task = None
        self.reset()

    def reset(self):
        if self.refresh_task:
            self.refresh_task.cancel()
        self.refresh_task = None
        for future in self.waiters.values():
            future.cancel()
        self.waiters.clear()
        self.base = None
        self.revision = 0
        self.spent = 0
        self.earned = set()
        self.rejected = set()
        self.song_revisions = {}
        self.quote = None
        self.ready = True  # Legacy rooms have no re-roll journal.
        self.prefix = None

    @property
    def enabled(self):
        return self.ctx.slot_data is not None and self.ctx.slot_data['schema_version'] >= 8

    @property
    def balance(self):
        data = self.ctx.slot_data
        return data['reroll_starting_points'] + len(self.earned) * data['reroll_points_per_check'] - self.spent

    @property
    def next_key(self):
        return f'{self.prefix}:purchase:{self.revision + 1}'

    @property
    def earned_key(self):
        return f'{self.prefix}:earned'

    def on_package(self, cmd, args):
        token = args.get('rocksmith_reroll')
        future = self.waiters.get(token)
        if future is not None and not future.done():
            if cmd == 'Retrieved':
                future.set_result(args['keys'])
            elif cmd == 'SetReply':
                future.set_result(args['value'])
        if cmd == 'SetReply' and self.prefix and args.get('key') in (self.earned_key, self.next_key):
            if args.get('key') == self.next_key and args.get('value') is not None:
                self.ready = False
                if self.ctx.gameplay:
                    value = args['value']
                    number = value.get('number') if isinstance(value, dict) else None
                    location = (self.ctx.slot_data['checks'][number - 1]['location_id']
                                if type(number) is int and 1 <= number <= len(self.ctx.slot_data['checks']) else None)
                    self.ctx.gameplay.mapping_changed(location, self.revision + 1)
            if not (self.refresh_task and not self.refresh_task.done()):
                self.refresh_task = asyncio.create_task(self.refresh(), name='Rocksmith re-roll synchronization')

    async def request(self, message):
        token = uuid.uuid4().hex
        future = asyncio.get_running_loop().create_future()
        self.waiters[token] = future
        try:
            await self.ctx.send_msgs([{**message, 'rocksmith_reroll': token}])
            return await asyncio.wait_for(future, 10)
        finally:
            self.waiters.pop(token, None)

    async def read(self, key):
        await self.ctx.send_msgs([{'cmd': 'SetNotify', 'keys': [key]}])
        return (await self.request({'cmd': 'Get', 'keys': [key]}))[key]

    def accept_earnings(self, value):
        valid = set().union(*(checks_for_song(self.ctx.slot_data, n)
                              for n in range(1, len(self.ctx.slot_data['checks']) + 1)))
        if value is None:
            value = {}
        keys = {str(v) for v in valid}
        if (not isinstance(value, dict) or any(location not in keys or marker is not True
                                              for location, marker in value.items())):
            raise AssignmentError('Invalid re-roll earnings journal; refusing purchases.')
        self.earned = {int(location) for location in value}

    async def start(self, base):
        if not self.enabled:
            return
        if self.refresh_task and not self.refresh_task.done():
            self.refresh_task.cancel()
        self.ready = False
        self.revision, self.spent = 0, 0
        self.rejected = set()
        self.song_revisions = {}
        self.quote = None
        self.base = deepcopy(base)
        self.prefix = f'{self.ctx.mapping_key}:rerolls:{digest(base)}'
        async with self.lock:
            await self.synchronize()
        self.ready = True

    async def synchronize(self):
        self.accept_earnings(await self.read(self.earned_key))
        while True:
            entry = await self.read(self.next_key)
            if entry is None:
                return
            # A different client can earn and spend after our first earnings read.
            self.accept_earnings(await self.read(self.earned_key))
            self.apply(entry)

    def apply(self, entry):
        ctx, data = self.ctx, self.ctx.slot_data
        if (not isinstance(entry, dict) or set(entry) != {'parent', 'number', 'row', 'cleared', 'earned', 'cost'}
                or entry['parent'] != digest(ctx.mapping) or type(entry['number']) is not int
                or not 1 <= entry['number'] <= len(data['checks'])):
            raise AssignmentError('Invalid re-roll purchase revision.')
        number = entry['number']
        checks = checks_for_song(data, number)
        cleared = entry['cleared']
        if (not isinstance(cleared, list) or any(type(v) is not int for v in cleared)
                or len(set(cleared)) != len(cleared) or not set(cleared) < checks):
            raise AssignmentError('Invalid carried-over checks in re-roll purchase.')
        cost = data['reroll_partial_cost'] if cleared else data['reroll_cost']
        earned = entry['earned']
        if (type(entry['cost']) is not int or entry['cost'] != cost or not isinstance(earned, list)
                or any(type(v) is not int for v in earned) or len(set(earned)) != len(earned)
                or not set(earned) <= self.earned
                or data['reroll_starting_points'] + len(earned) * data['reroll_points_per_check'] < self.spent + cost):
            raise AssignmentError('Invalid re-roll purchase funding.')
        old = ctx.mapping['assignments'][number - 1]
        updated = deepcopy(ctx.mapping)
        updated['assignments'][number - 1] = entry['row']
        updated = validate_mapping(updated, data, (ctx.server_seed_name, ctx.team, ctx.slot))
        if package(entry['row'], ctx.catalog) in {package(row, ctx.catalog) for row in ctx.mapping['assignments']}:
            raise AssignmentError('Re-roll must select an unassigned song package.')
        if ctx.gameplay:
            ctx.gameplay.mapping_changed(old['location_id'], self.revision + 1)
        self.rejected.add(package(old, ctx.catalog))
        ctx.mapping = updated
        ctx.mapping_hash = digest(updated)
        self.spent += cost
        self.revision += 1
        self.song_revisions[old['location_id']] = self.revision
        self.quote = None
        logger.info('Re-roll %d: Song %02d is now %s — %s (%d points). Start a fresh attempt.',
                    self.revision, number, entry['row']['title'], entry['row']['artist'], cost)

    def block(self, error):
        self.ready = False
        self.ctx.mapping_error = f'Re-roll synchronization blocked: {error}. Reconnect to recover.'
        logger.error(self.ctx.mapping_error)

    async def refresh(self):
        try:
            async with self.lock:
                await self.synchronize()
                self.ready = True
        except (AssignmentError, TimeoutError, OSError, ConnectionClosed) as error:
            self.block(error)

    async def sync_earnings(self):
        if not self.enabled or not self.ready or self.base is None or self.ctx.gameplay is None:
            return
        async with self.lock:
            native = self.ctx.gameplay.store.checks((self.ctx.mapping_key, self.ctx.gameplay_mapping_hash))
            missing = native - self.earned
            if missing:
                value = await self.request({'cmd': 'Set', 'key': self.earned_key, 'default': {}, 'want_reply': True,
                                            'operations': [{'operation': 'update',
                                                            'value': {str(v): True for v in sorted(missing)}}]})
                self.accept_earnings(value)

    def preview(self, number):
        checks = checks_for_song(self.ctx.slot_data, number)
        if self.ctx.gameplay and self.ctx.gameplay.pending_checks() & checks:
            raise AssignmentError('This song has pending AP checks. Wait for server confirmation and try again.')
        cleared = sorted(checks & self.ctx.checked_locations)
        if set(cleared) == checks:
            raise AssignmentError('This song is fully cleared and cannot be re-rolled.')
        cost = self.ctx.slot_data['reroll_partial_cost' if cleared else 'reroll_cost']
        return {'parent': digest(self.ctx.mapping), 'number': number, 'cost': cost, 'cleared': cleared}

    async def command(self, arguments, output):
        try:
            if not self.enabled:
                raise AssignmentError('Re-rolls require a newly generated room with slot-data schema 8.')
            if not self.ctx.assignment_ready:
                raise AssignmentError('Connect and load the assigned catalog before using /reroll.')
            words = arguments.split()
            if (len(words) > 2
                    or (words and (not words[0].isascii() or not words[0].isdigit()
                                   or not 1 <= int(words[0]) <= len(self.ctx.mapping['assignments'])))
                    or (len(words) == 2 and words[1].lower() != 'confirm')):
                raise AssignmentError('Use /reroll, /reroll N, or /reroll N confirm.')
            await self.sync_earnings()
            async with self.lock:
                await self.synchronize()
                if not words:
                    eligible = []
                    for number in range(1, len(self.ctx.mapping['assignments']) + 1):
                        try:
                            price = self.preview(number)['cost']
                            eligible.append(f'{number:02d} ({price})')
                        except AssignmentError:
                            pass
                    output(f'Re-roll points: {self.balance}. Eligible songs (cost): {", ".join(eligible) or "none"}. '
                           'Use /reroll N to preview; /reroll N confirm to buy.')
                    return
                number = int(words[0])
                quote = self.preview(number)
                if len(words) == 1:
                    self.quote = quote
                    row = self.ctx.mapping['assignments'][number - 1]
                    output(f'Song {number:02d}: {row["title"]} — {row["artist"]}. Cost: {quote["cost"]}; '
                           f'balance: {self.balance}; {len(quote["cleared"])} cleared checks carry over. '
                           f'Use /reroll {number} confirm. Replacement revealed after purchase; fresh attempt required.')
                    return
                if self.quote != quote:
                    raise AssignmentError(f'Preview is missing or changed. Use /reroll {number} again before confirming.')
                if self.balance < quote['cost']:
                    raise AssignmentError(f'Not enough re-roll points: need {quote["cost"]}, have {self.balance}.')
                row = await asyncio.to_thread(replacement, self.ctx.catalog, self.ctx.slot_data,
                                              (self.ctx.server_seed_name, self.ctx.team, self.ctx.slot),
                                              self.ctx.mapping, number, self.rejected)
                # Recheck after catalog selection yielded to incoming result/room packets.
                if not self.ctx.assignment_ready or self.preview(number) != quote:
                    raise AssignmentError('Assignment or check status changed. Preview again before purchasing.')
                key = self.next_key
                entry = {**quote, 'row': row, 'earned': sorted(self.earned)}
                winner = await self.request({'cmd': 'Set', 'key': key, 'default': entry, 'want_reply': True,
                                             'operations': [{'operation': 'default', 'value': None}]})
                self.apply(winner)
                self.ready = True
                if winner != entry:
                    output('Another client purchased this revision first. Its purchase was restored; no second charge. Preview again.')
                else:
                    output(f'Song {number:02d}: {row["title"]} — {row["artist"]}. '
                           f'Points remaining: {self.balance}. Start a fresh attempt.')
        except (AssignmentError, TimeoutError, OSError, ConnectionClosed) as error:
            output(str(error) or 'No server reply. Reconnect before retrying; the purchase may already be saved.')
            if isinstance(error, TimeoutError):
                self.block('Server reply timed out')
