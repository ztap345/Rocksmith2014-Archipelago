"""Connection, song availability and catalog controls using the existing Kivy UI."""

from pathlib import Path

# kvui must initialize before any Kivy imports (including in frozen builds).
from kvui import GameManager
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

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
        self._build_catalog_tab()
        return root

    def _build_catalog_tab(self):
        scroll = ScrollView()
        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        def text_label(text, height):
            widget = Label(text=text, size_hint_y=None, height=dp(height), halign="left", valign="middle")
            widget.bind(width=lambda label, width: setattr(label, "text_size", (width, None)))
            widget.bind(texture_size=lambda label, size: setattr(label, "height", max(dp(height), size[1])))
            content.add_widget(widget)
            return widget

        text_label("Load an existing catalog, or scan installed songs. Scan while Rocksmith is closed for best performance.", 48)
        self.catalog_status_label = text_label(self.ctx.catalog_status, 36)
        text_label("Rocksmith installation folder (used for scanning)", 24)
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.catalog_game_folder = TextInput(multiline=False, text=self.ctx.install_directory,
                                            hint_text="Folder containing Rocksmith2014.exe")
        self.catalog_game_folder.bind(on_text_validate=lambda field: self.ctx.remember_install_directory(field.text))
        self.catalog_game_folder.bind(focus=lambda field, focused:
                                      self.ctx.remember_install_directory(field.text) if not focused else None)
        self.catalog_game_browse = Button(text="Browse…", size_hint_x=None, width=dp(100))
        self.catalog_game_browse.bind(on_release=lambda _: self._browse_catalog_path(True))
        row.add_widget(self.catalog_game_folder)
        row.add_widget(self.catalog_game_browse)
        content.add_widget(row)
        text_label("Catalog JSON (used for loading)", 24)
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.catalog_file = TextInput(multiline=False, text=str(self.ctx.catalog_path or self.ctx.catalog_cache_path))
        self.catalog_file_browse = Button(text="Browse…", size_hint_x=None, width=dp(100))
        self.catalog_file_browse.bind(on_release=lambda _: self._browse_catalog_path(False))
        row.add_widget(self.catalog_file)
        row.add_widget(self.catalog_file_browse)
        content.add_widget(row)
        actions = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        self.catalog_load = Button(text="Load Catalog")
        self.catalog_scan = Button(text="Scan Installed Songs")
        self.catalog_cancel = Button(text="Cancel", size_hint_x=None, width=dp(90), disabled=True)
        self.catalog_load.bind(on_release=lambda _: self.ctx.begin_catalog_load(self.catalog_file.text.strip()))
        self.catalog_scan.bind(on_release=lambda _: self.ctx.begin_catalog_scan(self.catalog_game_folder.text.strip()))
        self.catalog_cancel.bind(on_release=lambda _: self.ctx.cancel_catalog_operation())
        for button in (self.catalog_load, self.catalog_scan, self.catalog_cancel):
            actions.add_widget(button)
        content.add_widget(actions)
        text_label(f"Scans save and load: {self.ctx.catalog_cache_path}", 48)
        self.catalog_loaded_label = text_label("", 48)
        scroll.add_widget(content)
        self.add_client_tab("Catalog", scroll)
        self._displayed_catalog_path = self.ctx.catalog_path
        self._update_catalog_controls()

    def _browse_catalog_path(self, directory):
        if self.ctx.catalog_busy:
            return
        field = self.catalog_game_folder if directory else self.catalog_file
        path = Path(field.text.strip()).expanduser()
        start = path if path.is_dir() else path.parent
        if not start.is_dir():
            start = Path.home()
        content = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(6))
        folder = TextInput(text=str(start), multiline=False, size_hint_y=None, height=dp(38),
                           hint_text="Enter a folder path and press Enter to change drives/folders")
        chooser = FileChooserListView(path=str(start), dirselect=directory, filters=[] if directory else ["*.json"])
        message = Label(text="Enter a folder path above to change drives, then select below.",
                        size_hint_y=None, height=dp(28))
        popup = Popup(title="Choose Rocksmith folder" if directory else "Choose catalog JSON",
                      content=content, size_hint=(0.9, 0.9))

        def navigate(_):
            target = Path(folder.text.strip()).expanduser()
            if target.is_dir():
                chooser.path = str(target)
            else:
                message.text = "Folder not found."

        def choose(_):
            selected = Path(chooser.selection[0]) if chooser.selection else Path(chooser.path)
            valid = selected.is_dir() if directory else selected.is_file() and selected.suffix.lower() == ".json"
            if valid:
                field.text = str(selected)
                if directory:
                    self.ctx.remember_install_directory(field.text)
                popup.dismiss()
            else:
                message.text = "Select a folder." if directory else "Select a JSON file."

        folder.bind(on_text_validate=navigate)
        chooser.bind(path=lambda _, value: setattr(folder, "text", value))
        buttons = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        select = Button(text="Use Folder" if directory else "Choose File")
        cancel = Button(text="Cancel")
        select.bind(on_release=choose)
        cancel.bind(on_release=lambda _: popup.dismiss())
        buttons.add_widget(select)
        buttons.add_widget(cancel)
        for widget in (folder, message, chooser, buttons):
            content.add_widget(widget)
        popup.open()

    def _update_catalog_controls(self):
        busy = self.ctx.catalog_busy
        for widget in (self.catalog_game_folder, self.catalog_file, self.catalog_game_browse, self.catalog_file_browse):
            widget.disabled = busy
        self.catalog_load.disabled = busy or not self.catalog_file.text.strip()
        self.catalog_scan.disabled = busy or not self.catalog_game_folder.text.strip()
        self.catalog_cancel.disabled = not busy
        self.catalog_status_label.text = self.ctx.catalog_status
        self.catalog_loaded_label.text = "Loaded catalog: " + str(self.ctx.catalog_path or "none")
        if not busy and self.ctx.catalog_path != self._displayed_catalog_path:
            self._displayed_catalog_path = self.ctx.catalog_path
            if self.ctx.catalog_path:
                self.catalog_file.text = str(self.ctx.catalog_path)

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
        if hasattr(self, "catalog_status_label"):
            self._update_catalog_controls()
