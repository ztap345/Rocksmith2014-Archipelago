"""Basic connection controls built on Archipelago's existing Kivy client UI."""

# kvui must initialize before any Kivy imports (including in frozen builds).
from kvui import GameManager
from kivy.metrics import dp
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from Utils import async_start


class RocksmithManager(GameManager):
    base_title = "Rocksmith 2014 Archipelago Client"

    def build(self):
        root = super().build()
        self.connection_status = Label(text=self.ctx.status_text(), size_hint_y=None, height=dp(116),
                                       halign="left", valign="middle", padding=(dp(8), dp(4)))
        self.connection_status.bind(width=lambda widget, width: setattr(widget, "text_size", (width, None)))
        self.connection_status.bind(texture_size=lambda widget, size: setattr(widget, "height", max(dp(64), size[1])))
        self.grid.add_widget(self.connection_status, index=len(self.grid.children) - 1)
        scroll = ScrollView()
        self.songs_label = Label(text=self.ctx.songs_text(), size_hint_y=None, halign="left", valign="top",
                                padding=(dp(10), dp(10)))
        self.songs_label.bind(width=lambda widget, width: setattr(widget, "text_size", (width, None)))
        self.songs_label.bind(texture_size=lambda widget, size: setattr(widget, "height", size[1]))
        scroll.add_widget(self.songs_label)
        self.add_client_tab("Songs", scroll)
        return root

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
        self.connection_status.text = self.ctx.status_text()
        songs = self.ctx.songs_text()
        if self.songs_label.text != songs:
            self.songs_label.text = songs
        busy = bool(self.ctx.server or self.ctx.server_task or self.ctx.autoreconnect_task)
        if busy and not self.ctx.server:
            self.server_connect_button._button_text.text = "Cancel"
            self.server_connect_bar.readonly = True
