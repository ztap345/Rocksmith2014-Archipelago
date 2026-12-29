"""Connection, song availability and catalog controls using the existing Kivy UI."""

# kvui must initialize before any Kivy imports (including in frozen builds).
from kvui import GameManager
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.utils import escape_markup
from kivymd.uix.label import MDIcon

from .songs import song_rows, visible_rows, song_details
from .catalog_ui import CatalogPanel

from Utils import async_start


GOLD = (0.95, 0.78, 0.37, 1)
MUTED = (0.73, 0.76, 0.81, 1)
GREEN = (0.47, 0.87, 0.67, 1)
COLUMNS = ((None, 64), (None, 40), (0.6, None), (0.4, None), (None, 40))


def aligned_label(text, **kwargs):
    label = Label(text=text, halign='left', valign='middle', padding=(dp(8), dp(4)), **kwargs)
    label.bind(size=lambda widget, size: setattr(widget, 'text_size', size))
    return label


def compact_label():
    """Wrap only when needed and reserve exactly the rendered text height."""
    label = Label(size_hint_y=None, font_size=dp(12), halign='left', valign='middle', padding=(0, 0))
    label.bind(width=lambda widget, width: setattr(widget, 'text_size', (width, None)))
    label.bind(texture_size=lambda widget, size: setattr(widget, 'height', size[1]))
    return label


def song_column(widget, index, star_count=0):
    widget.size_hint_x, width = COLUMNS[index]
    if width is not None:
        widget.width = dp(width + (28 * star_count if index == 4 else 0))
    return widget


class SongTableRow(ButtonBehavior, BoxLayout):
    """Compact row with independent access/completion icons and goal background."""

    def __init__(self, row, **kwargs):
        super().__init__(size_hint_y=None, height=dp(72), **kwargs)
        locked = row.access == 'Locked'
        text_color = (0.50, 0.52, 0.57, 1) if locked else (1, 1, 1, 1)
        muted = text_color if locked else MUTED
        background = ((0.16, 0.14, 0.09) if row.goal == 'Goal song' else
                      (0.13, 0.10, 0.18) if row.goal == 'Optional' else (0.12, 0.13, 0.15))
        if locked:
            background = tuple(channel * 0.60 for channel in background)
        with self.canvas.before:
            Color(*background, 1)
            self.background = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._background, size=self._background)
        statuses = BoxLayout(spacing=dp(4), padding=(dp(6), 0))
        statuses.add_widget(self._icon('lock-open-variant' if row.access == 'Unlocked' else 'lock'
                                      if row.access == 'Locked' else 'sync',
                                      GREEN if row.access == 'Unlocked' else muted))
        if row.issue:
            statuses.add_widget(self._icon('alert-circle-outline', GOLD))
        self.add_widget(song_column(statuses, 0))
        number = aligned_label(str(row.index), font_size=dp(14), color=muted)
        number.halign = 'center'
        self.add_widget(song_column(number, 1))
        title = f'[b]{escape_markup(row.title)}[/b]\n{escape_markup(row.artist)}'
        self.add_widget(song_column(aligned_label(title, markup=True, font_size=dp(14), color=text_color), 2))
        if row.path_details:
            arrangement = BoxLayout(orientation='vertical', padding=(0, dp(4)))
            for line in row.arrangement.splitlines():
                path, _, state = line.partition(': ')
                part = BoxLayout(spacing=dp(4), padding=(dp(8), 0))
                icon = self._icon('lock-open-variant' if state == 'Unlocked' else
                                  'lock' if state in ('Locked', 'Song locked') else 'minus-circle-outline',
                                  GREEN if state == 'Unlocked' else muted)
                icon.size, icon.font_size = (dp(16), dp(16)), dp(16)
                part.add_widget(icon)
                tuning = dict(row.path_tunings).get(path) if state != 'Unavailable' else None
                label = aligned_label(path + (f' · {tuning}' if tuning else ''), font_size=dp(13),
                                      color=muted if state == 'Unavailable' else text_color,
                                      shorten=True, shorten_from='right', max_lines=1)
                label.padding = (0, 0)
                part.add_widget(label)
                arrangement.add_widget(part)
        else:
            arrangement = aligned_label(row.arrangement, font_size=dp(13), color=text_color,
                                        shorten=True, shorten_from='right', max_lines=1)
        self.add_widget(song_column(arrangement, 3))
        completion = BoxLayout(padding=(dp(6), 0), spacing=dp(4))
        for star in row.stars:
            color = ((0.60, 0.52, 0.31, 1) if locked else GOLD) if star.check != 'Not completed' else muted
            completion.add_widget(self._icon('star' if star.check == 'Completed' else 'star-outline', color))
        completion.add_widget(self._icon('check-circle-outline' if row.check == 'Completed' else
                                        'clock-outline' if row.check == 'Pending AP confirmation' else 'circle-outline',
                                        (0.42, 0.62, 0.50, 1) if locked and row.check == 'Completed' else
                                        GREEN if row.check == 'Completed' else muted))
        self.add_widget(song_column(completion, 4, len(row.stars)))

    def _background(self, *_):
        self.background.pos, self.background.size = self.pos, self.size

    @staticmethod
    def _icon(icon, color):
        return MDIcon(icon=icon, icon_color=color, theme_text_color='Custom', text_color=color,
                      size_hint=(None, None), size=(dp(22), dp(22)), pos_hint={'center_y': 0.5})


class RocksmithManager(GameManager):
    base_title = "Rocksmith 2014 Archipelago Client"

    def build(self):
        root = super().build()
        self.connection_status = Label(text=self._connection_text(), size_hint_y=None, height=dp(64),
                                       halign="left", valign="middle", padding=(dp(8), dp(4)))
        self.connection_status.bind(width=lambda widget, width: setattr(widget, "text_size", (width, None)))
        self.connection_status.bind(texture_size=lambda widget, size: setattr(widget, "height", max(dp(64), size[1])))
        self.grid.add_widget(self.connection_status, index=len(self.grid.children) - 1)
        self._build_songs_tab()
        self._build_catalog_tab()
        return root

    def _connection_text(self):
        connection = self.ctx.status_text().splitlines()[0]
        telemetry = self.ctx.gameplay.status if self.ctx.gameplay else 'Telemetry is not running'
        return connection + '\n' + telemetry

    def _build_songs_tab(self):
        content = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(8))
        toolbar = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.song_search = TextInput(multiline=False, hint_text='Search songs, artists, arrangements, tunings or unlock items')
        toolbar.add_widget(self.song_search)
        diagnostics = Button(text='Diagnostics', size_hint_x=None, width=dp(110))
        diagnostics.bind(on_release=lambda _: self._song_popup('Diagnostics', self.ctx.status_text() + '\n\n' + self.ctx.songs_text()))
        toolbar.add_widget(diagnostics)
        content.add_widget(toolbar)
        filters = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.song_access = Spinner(text='All access', values=('All access', 'Unlocked', 'Locked'))
        self.song_completion = Spinner(text='All checks', values=('All checks', 'Incomplete', 'Completed', 'Pending'))
        self.song_goal = Spinner(text='All songs', values=('All songs', 'Goal songs', 'Optional songs'))
        self.song_sort = Spinner(text='Ready first', values=('Ready first', 'Goal first', 'Check order', 'Song A–Z', 'Artist A–Z'))
        for widget in (self.song_access, self.song_completion, self.song_goal, self.song_sort):
            filters.add_widget(widget)
            widget.bind(text=lambda *_: self._update_songs())
        reset = Button(text='Reset', size_hint_x=None, width=dp(65))
        reset.bind(on_release=self._reset_song_filters)
        filters.add_widget(reset)
        content.add_widget(filters)
        self.song_summary = compact_label()
        self.song_notice = compact_label()
        horizontal = ScrollView(do_scroll_y=False, bar_width=dp(8))
        table = BoxLayout(orientation='vertical', size_hint_x=None)
        horizontal.bind(width=lambda _, width: setattr(table, 'width', max(dp(720), width)))
        header = BoxLayout(size_hint_y=None, height=dp(32))
        self.song_header = header
        for index, text in enumerate(('', '', 'Song / Artist', 'Arrangement', '')):
            header.add_widget(song_column(aligned_label(text, bold=True, font_size=dp(14)), index))
        table.add_widget(header)
        self.song_scroll = ScrollView(do_scroll_x=False, bar_width=dp(8))
        self.song_list = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(3))
        self.song_list.bind(minimum_height=self.song_list.setter('height'))
        self.song_scroll.add_widget(self.song_list)
        table.add_widget(self.song_scroll)
        horizontal.add_widget(table)
        content.add_widget(horizontal)
        footer = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(2))
        footer.bind(minimum_height=footer.setter('height'))
        footer.add_widget(self.song_summary)
        footer.add_widget(self.song_notice)
        content.add_widget(footer)
        self.add_client_tab('Songs', content)
        self._song_display = None
        self.song_search.bind(text=lambda *_: self._update_songs())
        self._update_songs()

    def _reset_song_filters(self, *_):
        for widget, text in ((self.song_search, ''), (self.song_access, 'All access'),
                             (self.song_completion, 'All checks'), (self.song_goal, 'All songs'),
                             (self.song_sort, 'Ready first')):
            widget.text = text

    def _song_popup(self, title, text):
        content = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(8))
        content.add_widget(TextInput(text=text, readonly=True, multiline=True))
        close = Button(text='Close', size_hint_y=None, height=dp(38))
        content.add_widget(close)
        popup = Popup(title=title, content=content, size_hint=(0.9, 0.85))
        close.bind(on_release=lambda _: popup.dismiss())
        popup.open()

    def _update_songs(self):
        rows = song_rows(self.ctx)
        shown = visible_rows(rows, self.song_search.text, self.song_access.text, self.song_completion.text,
                             self.song_goal.text, self.song_sort.text)
        goals = [row for row in rows if row.goal == 'Goal song']
        stars = [star for row in rows for star in row.stars]
        self.song_header.children[0].width = dp(40 + 28 * (len(rows[0].stars) if rows else 0))
        self.song_summary.text = (f'Showing {len(shown)}/{len(rows)} songs  |  '
                                  f'Unlocked: {sum(row.access == "Unlocked" for row in rows)}/{len(rows)}  |  '
                                  f'Completed: {sum(row.check == "Completed" for row in rows)}/{len(rows)}'
                                  + (f'  |  Stars: {sum(star.check == "Completed" for star in stars)}/{len(stars)}' if stars else '')
                                  + (f'  |  Goal: {len(self.ctx.completed_goal_songs)}/{len(goals)}'
                                     + (' (gameplay + all stars)' if self.ctx.slot_data.get('goal_requires_all_accuracy_stars')
                                        and self.ctx.slot_data.get('accuracy_thresholds_bps') else ' (gameplay)')
                                     if goals else ''))
        notice = self.ctx.mapping_error or (self.ctx.mapping_status if not rows else
                  'Gold: goal · Purple: optional · Locks: access · Minus: unavailable part · Stars: accuracy · Check: completion · Click a row for details.')
        if rows and not self.ctx.assignment_ready:
            notice = 'Not ready: ' + (self.ctx.mapping_error or self.ctx.mapping_status) + ' Check Diagnostics for details.'
        if rows and not shown:
            notice = 'No songs match these filters. Reset to show all songs.'
        self.song_notice.text = notice
        display = (shown, notice)
        if display == self._song_display:
            return
        self._song_display = display
        self.song_list.clear_widgets()
        for row in shown:
            widget = SongTableRow(row)
            widget.bind(on_release=lambda _, selected=row: self._song_popup(selected.name, song_details(selected)))
            self.song_list.add_widget(widget)

    def _build_catalog_tab(self):
        self.catalog_panel = CatalogPanel(self.ctx)
        self.add_client_tab('Catalog', self.catalog_panel)

    def connect_button_action(self, button):
        if self.ctx.server or self.ctx.server_task or self.ctx.autoreconnect_task:
            async_start(self.ctx.disconnect())
            return
        self.ctx.username = None
        self.ctx.password = None
        async_start(self._connect())

    async def _connect(self):
        try:
            await self.ctx.connect(self.server_connect_bar.text)
        except ValueError as error:
            self.ctx.gui_error("Connection settings", str(error))

    def update_texts(self, dt):
        super().update_texts(dt)
        if not hasattr(self, "connection_status"):
            return
        self.connection_status.text = self._connection_text()
        self._update_songs()
        busy = bool(self.ctx.server or self.ctx.server_task or self.ctx.autoreconnect_task)
        if busy and not self.ctx.server:
            self.server_connect_button._button_text.text = "Cancel"
            self.server_connect_bar.readonly = True
        if hasattr(self, 'catalog_panel'):
            self.catalog_panel.refresh()
