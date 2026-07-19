"""
Imperial Reader - Main Application
Kivy-based Android app with Black & Gold theme and pixel icons.
"""

import os
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.core.window import Window
from kivy.properties import ObjectProperty, StringProperty, ListProperty, NumericProperty
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line
from kivy.animation import Animation
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleview.views import RecycleDataViewBehavior
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import AsyncImage, Image
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex
from ui.settings_enhanced import SettingsScreen, RepoEntry, GoldButton, DarkButton, BottomNavButton

# ── THEME COLORS ─────────────────────────────────────────────────────────
GOLD = get_color_from_hex("#e94560")           # Rose-gold accent
GOLD_LIGHT = get_color_from_hex("#ff6b81")     # Lighter gold
GOLD_DARK = get_color_from_hex("#c73e54")      # Darker gold
DARK_BG = get_color_from_hex("#0a0a0f")        # Deep black-blue
DARK_CARD = get_color_from_hex("#16162a")      # Card background
DARK_HEADER = get_color_from_hex("#1a1a2e")    # Header background
DARK_INPUT = get_color_from_hex("#1e1e2e")     # Input background
TEXT_PRIMARY = get_color_from_hex("#e0e0e0")   # Primary text
TEXT_SECONDARY = get_color_from_hex("#888888") # Secondary text
BADGE_GOLD = get_color_from_hex("#d4a017")     # Gold badge
PROXY_GREEN = get_color_from_hex("#4ade80")    # Proxy online

Window.clearcolor = DARK_BG

# ── CUSTOM WIDGETS ───────────────────────────────────────────────────────

class PixelIcon(Label):
    """Pixel-style icon using emoji/text with pixel font feel."""
    def __init__(self, icon="📖", **kwargs):
        super().__init__(**kwargs)
        self.text = icon
        self.font_size = dp(24)
        self.color = GOLD
        self.size_hint = (None, None)
        self.size = (dp(40), dp(40))
        self.halign = 'center'
        self.valign = 'middle'

class GoldButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = GOLD
        self.color = (1, 1, 1, 1)
        self.font_size = dp(14)
        self.border = (0, 0, 0, 0)

class DarkButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = DARK_CARD
        self.color = TEXT_PRIMARY
        self.font_size = dp(13)
        self.border = (0, 0, 0, 0)

class MangaCard(RelativeLayout):
    """Manga cover card with pixel book icon and badges."""
    manga_data = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(200)
        self.padding = dp(6)

        # Card background with rounded corners
        with self.canvas.before:
            Color(*DARK_CARD)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
            Color(*GOLD, 0.3)
            self.border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(12)), width=dp(1))
        self.bind(pos=self._update_rect, size=self._update_rect)

        # Main layout
        self.layout = BoxLayout(orientation='vertical', padding=dp(8), spacing=dp(4))
        self.layout.pos = self.pos
        self.layout.size = self.size
        self.bind(pos=self._update_layout, size=self._update_layout)

        # Thumbnail area (pixel book icon as placeholder)
        self.thumb_area = RelativeLayout(size_hint=(1, 0.72))

        # Colored book icon (pixel style)
        self.book_icon = Label(
            text="📕",
            font_size=dp(48),
            color=(1, 1, 1, 1),
            pos_hint={'center_x': 0.5, 'center_y': 0.5}
        )
        self.thumb_area.add_widget(self.book_icon)

        # Async image overlay (loads actual cover)
        self.thumb = AsyncImage(
            source='',
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=False,
            opacity=0
        )
        self.thumb_area.add_widget(self.thumb)

        # Badge (NEW or count)
        self.badge = Label(
            text="NEW",
            font_size=dp(10),
            bold=True,
            color=(0, 0, 0, 1),
            size_hint=(None, None),
            size=(dp(40), dp(22)),
            pos_hint={'right': 0.98, 'top': 0.98}
        )
        with self.badge.canvas.before:
            Color(*BADGE_GOLD)
            self.badge_rect = RoundedRectangle(pos=self.badge.pos, size=self.badge.size, radius=[dp(4)])
        self.badge.bind(pos=self._update_badge, size=self._update_badge)
        self.thumb_area.add_widget(self.badge)

        # Title
        self.title_label = Label(
            text='',
            font_size=dp(12),
            color=TEXT_PRIMARY,
            size_hint=(1, 0.18),
            shorten=True,
            shorten_from='right',
            halign='center'
        )

        self.layout.add_widget(self.thumb_area)
        self.layout.add_widget(self.title_label)
        self.add_widget(self.layout)

        # Touch handling
        self.bind(on_touch_down=self._on_touch)

    def _update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(12))

    def _update_layout(self, *args):
        self.layout.pos = (self.x + dp(1), self.y + dp(1))
        self.layout.size = (self.width - dp(2), self.height - dp(2))

    def _update_badge(self, *args):
        self.badge_rect.pos = self.badge.pos
        self.badge_rect.size = self.badge.size

    def set_data(self, data):
        self.manga_data = data
        self.title_label.text = data.get('title', 'Unknown')
        thumb = data.get('thumbnail_url', '')
        if thumb:
            self.thumb.source = thumb
            self.thumb.opacity = 1
            self.book_icon.opacity = 0
        else:
            # Use colored book based on hash of title
            colors = ["📕", "📗", "📘", "📙", "📓", "📔"]
            idx = hash(data.get('title', '')) % len(colors)
            self.book_icon.text = colors[idx]

        badge_text = data.get('badge', '')
        if badge_text:
            self.badge.text = str(badge_text)
            self.badge.opacity = 1
        else:
            self.badge.opacity = 0

    def _on_touch(self, instance, touch):
        if self.collide_point(*touch.pos):
            # Animate press
            anim = Animation(opacity=0.7, duration=0.1) + Animation(opacity=1, duration=0.1)
            anim.start(self)
            Clock.schedule_once(lambda dt: self._open_manga(), 0.15)
            return True
        return False

    def _open_manga(self):
        app = App.get_running_app()
        if self.manga_data:
            app.open_manga_details(self.manga_data)


class BottomNavButton(BoxLayout):
    def __init__(self, icon="📖", label="Library", screen_name="library", active=False, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.size_hint = (1, 1)
        self.screen_name = screen_name
        self.active = active

        self.icon_label = Label(text=icon, font_size=dp(22), size_hint=(1, 0.6), color=GOLD if active else TEXT_SECONDARY)
        self.text_label = Label(text=label, font_size=dp(10), size_hint=(1, 0.4), color=GOLD if active else TEXT_SECONDARY)

        self.add_widget(self.icon_label)
        self.add_widget(self.text_label)

        # Active indicator bar
        with self.canvas.before:
            Color(*GOLD, 1 if active else 0)
            self.indicator = Rectangle(pos=(self.x, self.y), size=(self.width, dp(3)))
        self.bind(pos=self._update_indicator, size=self._update_indicator)

    def _update_indicator(self, *args):
        self.indicator.pos = (self.x, self.y)
        self.indicator.size = (self.width, dp(3))

    def set_active(self, active):
        self.active = active
        self.icon_label.color = GOLD if active else TEXT_SECONDARY
        self.text_label.color = GOLD if active else TEXT_SECONDARY
        self.indicator_color = Color(*GOLD, 1 if active else 0)
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*GOLD, 1 if active else 0)
            self.indicator = Rectangle(pos=(self.x, self.y), size=(self.width, dp(3)))
        self.bind(pos=self._update_indicator, size=self._update_indicator)


# ── SCREENS ──────────────────────────────────────────────────────────────

class LibraryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical')

        # ── HEADER ──
        header = BoxLayout(size_hint=(1, None), height=dp(56), padding=[dp(12), dp(8)])
        with header.canvas.before:
            Color(*DARK_HEADER)
            header_rect = Rectangle(pos=header.pos, size=header.size)
        header.bind(pos=lambda obj, val: setattr(header_rect, 'pos', val))
        header.bind(size=lambda obj, val: setattr(header_rect, 'size', val))

        menu_btn = Label(text="☰", font_size=dp(24), color=TEXT_PRIMARY, size_hint=(None, 1), width=dp(40))
        title = Label(text='[b]Imperial Reader[/b]', markup=True, font_size=dp(20), color=GOLD, size_hint=(1, 1))
        add_btn = Label(text="➕", font_size=dp(20), color=TEXT_PRIMARY, size_hint=(None, 1), width=dp(40))

        header.add_widget(menu_btn)
        header.add_widget(title)
        header.add_widget(add_btn)

        # ── PROXY STATUS ──
        proxy_bar = BoxLayout(size_hint=(1, None), height=dp(36), padding=[dp(12), dp(6)])
        with proxy_bar.canvas.before:
            Color(0.1, 0.08, 0.05, 1)
            proxy_rect = RoundedRectangle(pos=proxy_bar.pos, size=proxy_bar.size, radius=[dp(8)])
        proxy_bar.bind(pos=lambda obj, val: setattr(proxy_rect, 'pos', val))
        proxy_bar.bind(size=lambda obj, val: setattr(proxy_rect, 'size', val))

        self.proxy_dot = Label(text="●", font_size=dp(14), color=PROXY_GREEN, size_hint=(None, 1), width=dp(20))
        self.proxy_text = Label(text="Proxy: DIRECT (Your IP)", font_size=dp(12), color=TEXT_SECONDARY, size_hint=(1, 1), halign='left')

        proxy_bar.add_widget(self.proxy_dot)
        proxy_bar.add_widget(self.proxy_text)

        # ── SEARCH BAR ──
        search_row = BoxLayout(size_hint=(1, None), height=dp(50), padding=[dp(12), dp(6)], spacing=dp(8))

        self.search_input = TextInput(
            hint_text='Search library...',
            multiline=False,
            background_color=DARK_INPUT,
            foreground_color=TEXT_PRIMARY,
            cursor_color=GOLD,
            hint_text_color=TEXT_SECONDARY,
            padding=[dp(12), dp(10)],
            font_size=dp(14),
            size_hint=(0.82, 1)
        )
        search_btn = GoldButton(text='🔍', font_size=dp(18), size_hint=(0.18, 1))
        search_btn.bind(on_press=self.do_search)

        search_row.add_widget(self.search_input)
        search_row.add_widget(search_btn)

        # ── SECTION TITLE ──
        section_title = BoxLayout(size_hint=(1, None), height=dp(36), padding=[dp(12), dp(4)])
        section_title.add_widget(Label(text='📖 [b]Reading Now[/b]', markup=True, font_size=dp(16), color=GOLD, halign='left', size_hint=(1, 1)))

        # ── MANGA GRID ──
        scroll = ScrollView(size_hint=(1, 1))
        self.grid = GridLayout(cols=3, spacing=dp(10), padding=dp(12), size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter('height'))
        scroll.add_widget(self.grid)

        # ── FLOATING DOWNLOAD BUTTON ──
        float_layout = FloatLayout()
        float_layout.add_widget(scroll)

        self.download_btn = Button(
            text='⬇',
            font_size=dp(24),
            color=(1, 1, 1, 1),
            size_hint=(None, None),
            size=(dp(56), dp(56)),
            pos_hint={'right': 0.96, 'y': 0.02},
            background_normal='',
            background_color=(*GOLD[:3], 0.9)
        )
        with self.download_btn.canvas.before:
            Color(*GOLD[:3], 0.9)
            dl_rect = RoundedRectangle(pos=self.download_btn.pos, size=self.download_btn.size, radius=[dp(28)])
        self.download_btn.bind(pos=lambda obj, val: setattr(dl_rect, 'pos', val))
        self.download_btn.bind(size=lambda obj, val: setattr(dl_rect, 'size', val))
        float_layout.add_widget(self.download_btn)

        # ── BOTTOM NAV ──
        nav = BoxLayout(size_hint=(1, None), height=dp(64), padding=[dp(4), dp(4)])
        with nav.canvas.before:
            Color(*DARK_HEADER)
            nav_rect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda obj, val: setattr(nav_rect, 'pos', val))
        nav.bind(size=lambda obj, val: setattr(nav_rect, 'size', val))

        self.nav_buttons = []
        nav_items = [
            ("📚", "Library", "library", True),
            ("🔔", "Updates", "updates", False),
            ("🔍", "Browse", "browse", False),
            ("🧩", "Extensions", "extensions", False),
            ("⚙️", "More", "settings", False),
        ]

        for icon, label, screen, active in nav_items:
            btn = BottomNavButton(icon=icon, label=label, screen_name=screen, active=active)
            btn.bind(on_touch_down=self._on_nav_press)
            self.nav_buttons.append(btn)
            nav.add_widget(btn)

        # Assemble
        self.layout.add_widget(header)
        self.layout.add_widget(proxy_bar)
        self.layout.add_widget(search_row)
        self.layout.add_widget(section_title)
        self.layout.add_widget(float_layout)
        self.layout.add_widget(nav)
        self.add_widget(self.layout)

        Clock.schedule_once(self.load_library, 0.3)

    def _on_nav_press(self, instance, touch):
        if instance.collide_point(*touch.pos):
            app = App.get_running_app()
            for btn in self.nav_buttons:
                btn.set_active(False)
            instance.set_active(True)
            app.switch_screen(instance.screen_name)
            return True
        return False

    def load_library(self, dt):
        from core.database import db
        entries = db.get_library()

        # Demo data if empty
        if not entries:
            demo = [
                {"title": "One Piece", "badge": "NEW", "thumbnail_url": ""},
                {"title": "Solo Leveling", "badge": "12", "thumbnail_url": ""},
                {"title": "JJK", "thumbnail_url": ""},
                {"title": "Chainsaw Man", "thumbnail_url": ""},
                {"title": "Berserk", "thumbnail_url": ""},
                {"title": "Kagurabachi", "badge": "NEW", "thumbnail_url": ""},
            ]
            for d in demo:
                card = MangaCard()
                card.set_data(d)
                self.grid.add_widget(card)
        else:
            for e in entries:
                card = MangaCard()
                card.set_data({
                    'title': e.title,
                    'thumbnail_url': e.thumbnail_url,
                    'manga_id': e.id,
                    'source_id': e.source_id,
                    'badge': str(e.unread_count) if e.unread_count > 0 else ''
                })
                self.grid.add_widget(card)

    def do_search(self, instance):
        query = self.search_input.text.strip()
        if query:
            app = App.get_running_app()
            app.switch_screen('browse')
            browse = app.root.get_screen('browse')
            browse.search_input.text = query
            browse.do_search(None)


class BrowseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')

        header = BoxLayout(size_hint=(1, None), height=dp(56), padding=[dp(12), dp(8)])
        with header.canvas.before:
            Color(*DARK_HEADER)
            hrect = Rectangle(pos=header.pos, size=header.size)
        header.bind(pos=lambda obj, val: setattr(hrect, 'pos', val))
        header.bind(size=lambda obj, val: setattr(hrect, 'size', val))
        header.add_widget(Label(text='[b]Browse[/b]', markup=True, font_size=dp(20), color=GOLD))

        search_row = BoxLayout(size_hint=(1, None), height=dp(50), padding=[dp(12), dp(6)], spacing=dp(8))
        self.search_input = TextInput(
            hint_text='Search manga...',
            multiline=False,
            background_color=DARK_INPUT,
            foreground_color=TEXT_PRIMARY,
            cursor_color=GOLD,
            hint_text_color=TEXT_SECONDARY,
            padding=[dp(12), dp(10)],
            font_size=dp(14),
            size_hint=(0.8, 1)
        )
        self.search_input.bind(on_text_validate=self.do_search)
        search_btn = GoldButton(text='🔍', font_size=dp(18), size_hint=(0.2, 1))
        search_btn.bind(on_press=self.do_search)
        search_row.add_widget(self.search_input)
        search_row.add_widget(search_btn)

        scroll = ScrollView(size_hint=(1, 1))
        self.results_grid = GridLayout(cols=3, spacing=dp(10), padding=dp(12), size_hint_y=None)
        self.results_grid.bind(minimum_height=self.results_grid.setter('height'))
        scroll.add_widget(self.results_grid)

        nav = BoxLayout(size_hint=(1, None), height=dp(64), padding=[dp(4), dp(4)])
        with nav.canvas.before:
            Color(*DARK_HEADER)
            nrect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda obj, val: setattr(nrect, 'pos', val))
        nav.bind(size=lambda obj, val: setattr(nrect, 'size', val))

        nav_items = [("📚", "Library", "library"), ("🔔", "Updates", "updates"), 
                     ("🔍", "Browse", "browse"), ("🧩", "Extensions", "extensions"), ("⚙️", "More", "settings")]
        for icon, label, screen in nav_items:
            btn = BottomNavButton(icon=icon, label=label, screen_name=screen, active=(screen=="browse"))
            btn.bind(on_touch_down=self._on_nav)
            nav.add_widget(btn)

        layout.add_widget(header)
        layout.add_widget(search_row)
        layout.add_widget(scroll)
        layout.add_widget(nav)
        self.add_widget(layout)

    def _on_nav(self, instance, touch):
        if instance.collide_point(*touch.pos):
            App.get_running_app().switch_screen(instance.screen_name)
            return True
        return False

    def do_search(self, instance):
        query = self.search_input.text.strip()
        if not query:
            return
        from core.database import db
        db.add_search_history(query)
        self.results_grid.clear_widgets()

        from core.extension_manager import ext_manager
        for source in ext_manager.get_all_sources():
            try:
                page = source.fetch_search_manga(page=1, query=query)
                for m in page.mangas:
                    card = MangaCard()
                    card.set_data({
                        'title': m.title,
                        'thumbnail_url': m.thumbnail_url,
                        'url': m.url,
                        'source_id': source.id
                    })
                    self.results_grid.add_widget(card)
            except Exception as e:
                print(f"[!] Search failed: {e}")


class ReaderScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')

        self.page_image = AsyncImage(allow_stretch=True, keep_ratio=True)

        controls = BoxLayout(size_hint=(1, None), height=dp(50), pos_hint={'top': 1})
        with controls.canvas.before:
            Color(0, 0, 0, 0.7)
            crect = Rectangle(pos=controls.pos, size=controls.size)
        controls.bind(pos=lambda obj, val: setattr(crect, 'pos', val))
        controls.bind(size=lambda obj, val: setattr(crect, 'size', val))

        self.prev_btn = GoldButton(text='◀ Prev', size_hint=(0.25, 1))
        self.page_label = Label(text='1 / 1', color=TEXT_PRIMARY, font_size=dp(14))
        self.next_btn = GoldButton(text='Next ▶', size_hint=(0.25, 1))

        self.prev_btn.bind(on_press=self.prev_page)
        self.next_btn.bind(on_press=self.next_page)

        controls.add_widget(self.prev_btn)
        controls.add_widget(self.page_label)
        controls.add_widget(self.next_btn)

        layout.add_widget(self.page_image)
        layout.add_widget(controls)
        self.add_widget(layout)

        self.pages = []
        self.current_page = 0

    def load_chapter(self, chapter, pages):
        self.pages = pages
        self.current_page = 0
        self.show_page(0)

    def show_page(self, index):
        if 0 <= index < len(self.pages):
            self.current_page = index
            self.page_image.source = self.pages[index].get('image_url', self.pages[index].get('url', ''))
            self.page_label.text = f"{index + 1} / {len(self.pages)}"

    def prev_page(self, instance):
        self.show_page(self.current_page - 1)

    def next_page(self, instance):
        self.show_page(self.current_page + 1)


class SettingsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=dp(16), spacing=dp(12))

        header = Label(text='[b]⚙️ Settings[/b]', markup=True, font_size=dp(22), color=GOLD, size_hint=(1, None), height=dp(50))
        layout.add_widget(header)

        layout.add_widget(Label(text='Proxy Configuration', color=GOLD, font_size=dp(16), size_hint=(1, None), height=dp(30)))

        self.proxy_input = TextInput(
            hint_text='http://user:pass@host:port',
            multiline=False,
            background_color=DARK_INPUT,
            foreground_color=TEXT_PRIMARY,
            cursor_color=GOLD,
            size_hint=(1, None),
            height=dp(45)
        )
        layout.add_widget(self.proxy_input)

        save_proxy_btn = GoldButton(text='💾 Save Proxy', size_hint=(1, None), height=dp(45))
        save_proxy_btn.bind(on_press=self.save_proxy)
        layout.add_widget(save_proxy_btn)

        layout.add_widget(Label(text='Extension Repos', color=GOLD, font_size=dp(16), size_hint=(1, None), height=dp(30)))

        self.repo_input = TextInput(
            hint_text='https://raw.githubusercontent.com/.../repo.json',
            multiline=False,
            background_color=DARK_INPUT,
            foreground_color=TEXT_PRIMARY,
            cursor_color=GOLD,
            size_hint=(1, None),
            height=dp(45)
        )
        layout.add_widget(self.repo_input)

        add_repo_btn = GoldButton(text='➕ Add Repo', size_hint=(1, None), height=dp(45))
        add_repo_btn.bind(on_press=self.add_repo)
        layout.add_widget(add_repo_btn)

        from core.database import db
        stats = db.get_stats()
        stats_text = f"""Library Stats
Manga: {stats['manga_count']} | Chapters: {stats['chapter_count']}
Read: {stats['read_count']} | Downloaded: {stats['download_count']}"""
        stats_label = Label(text=stats_text, color=TEXT_SECONDARY, size_hint=(1, None), height=dp(80), font_size=dp(12))
        layout.add_widget(stats_label)

        layout.add_widget(Label())

        nav = BoxLayout(size_hint=(1, None), height=dp(64), padding=[dp(4), dp(4)])
        with nav.canvas.before:
            Color(*DARK_HEADER)
            nrect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda obj, val: setattr(nrect, 'pos', val))
        nav.bind(size=lambda obj, val: setattr(nrect, 'size', val))

        for icon, label, screen in [("📚", "Library", "library"), ("🔔", "Updates", "updates"), 
                                     ("🔍", "Browse", "browse"), ("🧩", "Extensions", "extensions"), ("⚙️", "More", "settings")]:
            btn = BottomNavButton(icon=icon, label=label, screen_name=screen, active=(screen=="settings"))
            btn.bind(on_touch_down=self._on_nav)
            nav.add_widget(btn)

        layout.add_widget(nav)
        self.add_widget(layout)

    def _on_nav(self, instance, touch):
        if instance.collide_point(*touch.pos):
            App.get_running_app().switch_screen(instance.screen_name)
            return True
        return False

    def save_proxy(self, instance):
        from core.network import add_proxy_to_imperial
        url = self.proxy_input.text.strip()
        if url:
            add_proxy_to_imperial(url)
            self._popup('Success', f'Proxy saved: {url}')

    def add_repo(self, instance):
        from core.extension_manager import ext_manager
        url = self.repo_input.text.strip()
        if url:
            success = ext_manager.add_repo(url)
            self._popup('Success' if success else 'Error', 
                       'Repository added!' if success else 'Failed to add repository')

    def _popup(self, title, message):
        box = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        box.add_widget(Label(text=message, color=TEXT_PRIMARY))
        btn = GoldButton(text='OK', size_hint=(1, None), height=dp(40))
        box.add_widget(btn)
        popup = Popup(title=title, content=box, size_hint=(0.8, 0.3), background_color=DARK_CARD)
        btn.bind(on_press=popup.dismiss)
        popup.open()


class ExtensionsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')

        header = BoxLayout(size_hint=(1, None), height=dp(56), padding=[dp(12), dp(8)])
        with header.canvas.before:
            Color(*DARK_HEADER)
            hrect = Rectangle(pos=header.pos, size=header.size)
        header.bind(pos=lambda obj, val: setattr(hrect, 'pos', val))
        header.bind(size=lambda obj, val: setattr(hrect, 'size', val))
        header.add_widget(Label(text='[b]🧩 Extensions[/b]', markup=True, font_size=dp(20), color=GOLD))

        scroll = ScrollView(size_hint=(1, 1))
        self.ext_list = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(12), size_hint_y=None)
        self.ext_list.bind(minimum_height=self.ext_list.setter('height'))
        scroll.add_widget(self.ext_list)

        nav = BoxLayout(size_hint=(1, None), height=dp(64), padding=[dp(4), dp(4)])
        with nav.canvas.before:
            Color(*DARK_HEADER)
            nrect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda obj, val: setattr(nrect, 'pos', val))
        nav.bind(size=lambda obj, val: setattr(nrect, 'size', val))

        for icon, label, screen in [("📚", "Library", "library"), ("🔔", "Updates", "updates"), 
                                     ("🔍", "Browse", "browse"), ("🧩", "Extensions", "extensions"), ("⚙️", "More", "settings")]:
            btn = BottomNavButton(icon=icon, label=label, screen_name=screen, active=(screen=="extensions"))
            btn.bind(on_touch_down=self._on_nav)
            nav.add_widget(btn)

        layout.add_widget(header)
        layout.add_widget(scroll)
        layout.add_widget(nav)
        self.add_widget(layout)
        Clock.schedule_once(self.load_extensions, 0.3)

    def _on_nav(self, instance, touch):
        if instance.collide_point(*touch.pos):
            App.get_running_app().switch_screen(instance.screen_name)
            return True
        return False

    def load_extensions(self, dt):
        from core.extension_manager import ext_manager
        self.ext_list.clear_widgets()
        for source_id, info in ext_manager.extensions.items():
            row = BoxLayout(size_hint=(1, None), height=dp(60), padding=dp(8))
            with row.canvas.before:
                Color(*DARK_CARD)
                RoundedRectangle(pos=row.pos, size=row.size, radius=[dp(8)])
            row.bind(pos=lambda obj, val, r=row: setattr(r.canvas.before.children[-1], 'pos', val))
            row.bind(size=lambda obj, val, r=row: setattr(r.canvas.before.children[-1], 'size', val))

            name_label = Label(text=f"[b]{info.name}[/b]\n{info.lang} | v{info.version_name}", 
                             markup=True, color=TEXT_PRIMARY, size_hint=(0.7, 1), font_size=dp(12))
            toggle_btn = GoldButton(text="ON" if info.enabled else "OFF", size_hint=(0.3, 1))
            toggle_btn.bind(on_press=lambda inst, sid=source_id: self.toggle_ext(sid))

            row.add_widget(name_label)
            row.add_widget(toggle_btn)
            self.ext_list.add_widget(row)

    def toggle_ext(self, source_id):
        from core.extension_manager import ext_manager
        info = ext_manager.extensions.get(source_id)
        if info:
            ext_manager.toggle_extension(source_id, not info.enabled)
            self.load_extensions(0)


class UpdatesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')

        header = BoxLayout(size_hint=(1, None), height=dp(56), padding=[dp(12), dp(8)])
        with header.canvas.before:
            Color(*DARK_HEADER)
            hrect = Rectangle(pos=header.pos, size=header.size)
        header.bind(pos=lambda obj, val: setattr(hrect, 'pos', val))
        header.bind(size=lambda obj, val: setattr(hrect, 'size', val))
        header.add_widget(Label(text='[b]🔔 Updates[/b]', markup=True, font_size=dp(20), color=GOLD))

        layout.add_widget(header)
        layout.add_widget(Label(text='No updates available', color=TEXT_SECONDARY, font_size=dp(16)))

        nav = BoxLayout(size_hint=(1, None), height=dp(64), padding=[dp(4), dp(4)])
        with nav.canvas.before:
            Color(*DARK_HEADER)
            nrect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda obj, val: setattr(nrect, 'pos', val))
        nav.bind(size=lambda obj, val: setattr(nrect, 'size', val))

        for icon, label, screen in [("📚", "Library", "library"), ("🔔", "Updates", "updates"), 
                                     ("🔍", "Browse", "browse"), ("🧩", "Extensions", "extensions"), ("⚙️", "More", "settings")]:
            btn = BottomNavButton(icon=icon, label=label, screen_name=screen, active=(screen=="updates"))
            btn.bind(on_touch_down=self._on_nav)
            nav.add_widget(btn)

        layout.add_widget(nav)
        self.add_widget(layout)

    def _on_nav(self, instance, touch):
        if instance.collide_point(*touch.pos):
            App.get_running_app().switch_screen(instance.screen_name)
            return True
        return False


# ── MAIN APP ─────────────────────────────────────────────────────────────

class ImperialReaderApp(App):
    def build(self):
        self.title = "Imperial Reader"

        sm = ScreenManager(transition=SlideTransition())
        sm.add_widget(LibraryScreen(name='library'))
        sm.add_widget(BrowseScreen(name='browse'))
        sm.add_widget(ReaderScreen(name='reader'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(ExtensionsScreen(name='extensions'))
        sm.add_widget(UpdatesScreen(name='updates'))

        return sm

    def switch_screen(self, name):
        self.root.current = name

    def open_manga_details(self, manga_data):
        from core.extension_manager import ext_manager
        from core.source_api import SManga
        source = ext_manager.get_source(manga_data.get('source_id', ''))
        if source:
            manga = SManga(
                url=manga_data.get('url', ''),
                title=manga_data.get('title', ''),
                thumbnail_url=manga_data.get('thumbnail_url', '')
            )
            try:
                manga = source.get_manga_details(manga)
                chapters = source.get_chapter_list(manga)
                if chapters:
                    pages = source.get_page_list(chapters[0])
                    reader = self.root.get_screen('reader')
                    reader.load_chapter(chapters[0], [{'image_url': p.image_url or p.url} for p in pages])
                    self.root.current = 'reader'
            except Exception as e:
                print(f"[!] Failed to load manga: {e}")
