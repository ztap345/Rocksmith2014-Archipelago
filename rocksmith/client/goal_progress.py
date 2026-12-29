"""Native-earned goal evidence, independent of AP location clearance and currency."""
import asyncio

from .assignments import AssignmentError
from ..progression import goal_checks


class GoalProgress:
    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = asyncio.Lock()
        self.reset()

    def reset(self):
        self.key = None
        self.checks = set()
        self.ready = True

    def accept(self, value):
        value = {} if value is None else value
        keys = {str(location) for location in goal_checks(self.ctx.slot_data)}
        if not isinstance(value, dict) or any(key not in keys or marker is not True for key, marker in value.items()):
            self.ready = False
            raise AssignmentError('Invalid gameplay goal progress on the AP server.')
        # A newer notification can arrive before a pending request resumes.
        # Within this connection the server journal is grow-only; never regress it.
        self.checks.update(int(key) for key in value)

    async def start(self):
        if self.ctx.slot_data['schema_version'] < 4:
            return
        self.ready = False
        self.key = f'{self.ctx.mapping_key}:gameplay-goals:v1:{self.ctx.gameplay_mapping_hash}'
        async with self.lock:
            self.accept(await self.ctx.rerolls.read(self.key))
        self.ready = True

    def on_package(self, cmd, args):
        if self.key and cmd == 'SetReply' and args.get('key') == self.key:
            self.accept(args['value'])

    async def sync(self):
        ctx = self.ctx
        if not self.key or not self.ready or ctx.gameplay is None:
            return
        async with self.lock:
            scope = (ctx.mapping_key, ctx.gameplay_mapping_hash)
            earned = ctx.gameplay.store.goal_checks(scope) & goal_checks(ctx.slot_data)
            missing = earned - self.checks
            if missing:
                self.accept(await ctx.rerolls.request({
                    'cmd': 'Set', 'key': self.key, 'default': {}, 'want_reply': True,
                    'operations': [{'operation': 'update', 'value': {str(v): True for v in sorted(missing)}}],
                }))
