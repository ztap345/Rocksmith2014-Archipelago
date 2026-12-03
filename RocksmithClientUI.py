"""Basic connection controls built on Archipelago's existing Kivy client UI."""

# kvui must initialize before any Kivy imports (including in frozen builds).
from kvui import GameManager
from kivy.metrics import dp
from kivy.uix.label import Label

from Utils import async_start


class RocksmithManager(GameManager):
    base_title = "Rocksmith 2014 Archipelago Client"

    def build(self):
        root = super().build()
        self.connection_status = Label(text=self.ctx.status_text(), size_hint_y=None, height=dp(76),
                                       halign="left", valign="middle", padding=(dp(8), dp(4)))
        self.connection_status.bind(size=lambda widget, size: setattr(widget, "text_size", size))
        self.grid.add_widget(self.connection_status, index=len(self.grid.children) - 1)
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
        busy = bool(self.ctx.server or self.ctx.server_task or self.ctx.autoreconnect_task)
        if busy and not self.ctx.server:
            self.server_connect_button._button_text.text = "Cancel"
            self.server_connect_bar.readonly = True
