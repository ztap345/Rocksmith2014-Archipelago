"""Catalog controls using existing context operations and Archipelago's Kivy assets."""

from pathlib import Path

# Keep the frozen-runtime initialization order consistent with the main client UI.
from kvui import MDIcon, MDLinearProgressIndicator
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from .catalog_view import catalog_operation, catalog_summary

COLORS = {'info': (0.62, 0.78, 0.97, 1), 'success': (0.47, 0.87, 0.67, 1),
          'warning': (0.96, 0.73, 0.35, 1)}


def text_label(text='', height=28, **kwargs):
    label = Label(text=text, size_hint_y=None, height=dp(height), halign='left',
                  valign='middle', padding=(dp(4), dp(3)), **kwargs)
    label.bind(width=lambda widget, width: setattr(widget, 'text_size', (width, None)))
    label.bind(texture_size=lambda widget, size: setattr(widget, 'height', max(dp(height), size[1])))
    return label


def icon(name, tone='info'):
    color = COLORS[tone]
    return MDIcon(icon=name, icon_color=color, text_color=color, theme_text_color='Custom',
                  size_hint=(None, None), size=(dp(32), dp(32)), pos_hint={'center_y': 0.5})


class CatalogPanel(ScrollView):
    def __init__(self, ctx, **kwargs):
        super().__init__(**kwargs)
        self.ctx = ctx
        self._catalog = object()
        self._was_busy = False
        self._displayed_path = ctx.catalog_path
        self.content_box = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(12), size_hint_y=None)
        self.content_box.bind(minimum_height=self.content_box.setter('height'))
        self.add_widget(self.content_box)
        self.content_box.add_widget(text_label('Loaded catalog', bold=True, font_size=dp(19)))
        summary = BoxLayout(size_hint_y=None, spacing=dp(10))
        self.summary_icon = icon('folder-music-outline')
        summary.add_widget(self.summary_icon)
        summary_text = BoxLayout(orientation='vertical', size_hint_y=None)
        summary_text.bind(minimum_height=summary_text.setter('height'))
        self.summary_title = text_label(bold=True, font_size=dp(17))
        self.summary_detail = text_label(font_size=dp(14))
        summary_text.add_widget(self.summary_title)
        summary_text.add_widget(self.summary_detail)
        summary_text.bind(height=lambda _, height: setattr(summary, 'height', max(dp(64), height)))
        summary.add_widget(summary_text)
        self.content_box.add_widget(summary)
        self.content_box.add_widget(text_label('Loading or rescanning does not change existing room assignments.',
                                                font_size=dp(13)))
        self.content_box.add_widget(text_label('Scan or load', bold=True, font_size=dp(19)))
        self.content_box.add_widget(text_label('Scan while Rocksmith is closed for best performance.', font_size=dp(13)))
        folder_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        folder_row.add_widget(icon('folder-outline'))
        self.folder_name = Label(halign='left', valign='middle', font_size=dp(14))
        self.folder_name.bind(size=lambda widget, size: setattr(widget, 'text_size', size))
        folder_row.add_widget(self.folder_name)
        self.change_folder = Button(text='Change Folder…', size_hint_x=None, width=dp(145))
        self.change_folder.bind(on_release=lambda _: self.browse(True))
        folder_row.add_widget(self.change_folder)
        self.content_box.add_widget(folder_row)
        actions = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        actions.add_widget(icon('folder-refresh-outline'))
        self.scan = Button(text='Scan Installed Songs')
        self.scan.bind(on_release=lambda _: self.start_scan())
        actions.add_widget(self.scan)
        actions.add_widget(icon('file-document-outline'))
        self.load = Button(text='Load Catalog File…')
        self.load.bind(on_release=lambda _: self.browse(False, load_selected=True))
        actions.add_widget(self.load)
        self.content_box.add_widget(actions)
        status = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        self.operation_icon = icon('information-outline')
        status.add_widget(self.operation_icon)
        status_text = BoxLayout(orientation='vertical', size_hint_y=None)
        status_text.bind(minimum_height=status_text.setter('height'))
        self.operation_title = text_label(bold=True, font_size=dp(15))
        self.operation_detail = text_label(font_size=dp(13))
        status_text.add_widget(self.operation_title)
        status_text.add_widget(self.operation_detail)
        status_text.bind(height=lambda _, height: setattr(status, 'height', max(dp(70), height)))
        status.add_widget(status_text)
        self.cancel = Button(text='Cancel', size_hint_x=None, width=dp(96))
        self.cancel.bind(on_release=lambda _: self.ctx.cancel_catalog_operation())
        status.add_widget(self.cancel)
        self.content_box.add_widget(status)
        progress_row = BoxLayout(size_hint_y=None, height=dp(4))
        self.progress = MDLinearProgressIndicator(type='indeterminate')
        progress_row.add_widget(self.progress)
        self.content_box.add_widget(progress_row)
        self.advanced_toggle = Button(text='Show Advanced Details', size_hint_y=None, height=dp(36))
        self.advanced_toggle.bind(on_release=self.toggle_advanced)
        self.content_box.add_widget(self.advanced_toggle)
        self.advanced = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(7))
        self.advanced.bind(minimum_height=self.advanced.setter('height'))
        self.advanced.add_widget(text_label('Rocksmith installation folder', font_size=dp(13)))
        self.game_folder = TextInput(text=ctx.install_directory, multiline=False, size_hint_y=None, height=dp(38))
        self.game_folder.bind(on_text_validate=lambda field: self.ctx.remember_install_directory(field.text))
        self.game_folder.bind(focus=lambda field, focused: self.ctx.remember_install_directory(field.text) if not focused else None)
        self.advanced.add_widget(self.game_folder)
        self.advanced.add_widget(text_label('Catalog file override', font_size=dp(13)))
        file_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        self.file_path = TextInput(text=str(ctx.catalog_path or ctx.catalog_cache_path), multiline=False)
        file_row.add_widget(self.file_path)
        self.load_path = Button(text='Load Path', size_hint_x=None, width=dp(100))
        self.load_path.bind(on_release=lambda _: self.ctx.begin_catalog_load(self.file_path.text.strip()))
        file_row.add_widget(self.load_path)
        self.advanced.add_widget(file_row)
        self.paths = text_label(font_size=dp(13))
        self.advanced.add_widget(self.paths)
        self.refresh()

    def toggle_advanced(self, *_):
        if self.advanced.parent is None:
            self.content_box.add_widget(self.advanced)
            self.advanced_toggle.text = 'Hide Advanced Details'
        else:
            self.content_box.remove_widget(self.advanced)
            self.advanced_toggle.text = 'Show Advanced Details'

    def start_scan(self):
        if not self.game_folder.text.strip():
            self.browse(True, scan_selected=True)
        else:
            self.ctx.begin_catalog_scan(self.game_folder.text.strip())
        self.refresh()

    def refresh(self):
        busy = self.ctx.catalog_busy
        for widget in (self.game_folder, self.file_path, self.change_folder, self.scan, self.load):
            widget.disabled = busy
        self.load_path.disabled = busy or not self.file_path.text.strip()
        self.cancel.disabled = not busy
        self.cancel.opacity, self.cancel.width = (1, dp(96)) if busy else (0, 0)
        # The indicator animates its own opacity, so visibility belongs to its container.
        self.progress.parent.opacity = 1 if busy else 0
        if busy != self._was_busy:
            self.progress.start() if busy else self.progress.stop()
            self._was_busy = busy
        if self.ctx.catalog is not self._catalog:
            self._catalog = self.ctx.catalog
            title, detail, glyph, tone = catalog_summary(self.ctx.catalog)
            self.summary_title.text, self.summary_detail.text = title, detail
            self.summary_icon.icon = glyph
            self.summary_icon.icon_color = self.summary_icon.text_color = COLORS[tone]
        title, glyph, tone = catalog_operation(self.ctx)
        self.operation_title.text = title
        self.operation_icon.icon = glyph
        self.operation_icon.icon_color = self.operation_icon.text_color = COLORS[tone]
        self.operation_detail.text = self.ctx.catalog_status
        folder = self.game_folder.text.strip()
        self.folder_name.text = 'Rocksmith folder: ' + (Path(folder).name if folder else 'not selected')
        self.paths.text = (f'Loaded catalog: {self.ctx.catalog_path or "none"}\n'
                           f'Scan cache destination: {self.ctx.catalog_cache_path}\n'
                           f'Catalog diagnostics: {self.ctx.catalog_error or self.ctx.catalog_status}')
        if not busy and self.ctx.catalog_path != self._displayed_path:
            self._displayed_path = self.ctx.catalog_path
            if self.ctx.catalog_path:
                self.file_path.text = str(self.ctx.catalog_path)

    def browse(self, directory, load_selected=False, scan_selected=False):
        if self.ctx.catalog_busy:
            return
        field = self.game_folder if directory else self.file_path
        path = Path(field.text.strip()).expanduser()
        start = path if path.is_dir() else path.parent
        if not start.is_dir():
            start = Path.home()
        content = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(6))
        folder = TextInput(text=str(start), multiline=False, size_hint_y=None, height=dp(38),
                           hint_text='Enter a folder path and press Enter to change drives/folders')
        chooser = FileChooserListView(path=str(start), dirselect=directory, filters=[] if directory else ['*.json'])
        message = text_label('Enter a folder path above to change drives, then select below.', font_size=dp(13))
        popup = Popup(title='Choose Rocksmith folder' if directory else 'Load catalog file', content=content, size_hint=(0.9, 0.9))

        def navigate(_):
            target = Path(folder.text.strip()).expanduser()
            if target.is_dir():
                chooser.path = str(target)
            else:
                message.text = 'Folder not found.'

        def choose(_):
            selected = Path(chooser.selection[0]) if chooser.selection else Path(chooser.path)
            valid = selected.is_dir() if directory else selected.is_file() and selected.suffix.lower() == '.json'
            if not valid:
                message.text = 'Select a folder.' if directory else 'Select a JSON file.'
                return
            field.text = str(selected)
            if directory:
                self.ctx.remember_install_directory(field.text)
            popup.dismiss()
            if load_selected:
                self.ctx.begin_catalog_load(field.text)
            elif scan_selected:
                self.ctx.begin_catalog_scan(field.text)
            self.refresh()

        folder.bind(on_text_validate=navigate)
        chooser.bind(path=lambda _, value: setattr(folder, 'text', value))
        buttons = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        select = Button(text='Use Folder' if directory else 'Load Catalog')
        cancel = Button(text='Cancel')
        select.bind(on_release=choose)
        cancel.bind(on_release=lambda _: popup.dismiss())
        buttons.add_widget(select)
        buttons.add_widget(cancel)
        for widget in (folder, message, chooser, buttons):
            content.add_widget(widget)
        popup.open()
