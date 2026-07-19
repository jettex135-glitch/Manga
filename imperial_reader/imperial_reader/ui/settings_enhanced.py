"""
Imperial Reader - Enhanced Settings Screen
============================================
Drop-in replacement for SettingsScreen in ui/app.py
Adds visual repo management, proxy testing, and stat cards.

Dependencies: Kivy, core.extension_manager, core.network, core.database
Theme constants: GOLD, DARK_CARD, DARK_HEADER, DARK_INPUT, TEXT_PRIMARY, TEXT_SECONDARY, PROXY_GREEN, BADGE_GOLD
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.app import App


# Import these from your theme or define them:
# GOLD = (0.91, 0.27, 0.38, 1)
# DARK_CARD = (0.09, 0.09, 0.16, 1)
# DARK_HEADER = (0.10, 0.10, 0.18, 1)
# DARK_INPUT = (0.12, 0.12, 0.18, 1)
# TEXT_PRIMARY = (0.88, 0.88, 0.88, 1)
# TEXT_SECONDARY = (0.53, 0.53, 0.53, 1)
# PROXY_GREEN = (0.29, 0.87, 0.50, 1)
# BADGE_GOLD = (0.83, 0.63, 0.09, 1)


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
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*GOLD, 1 if active else 0)
            self.indicator = Rectangle(pos=(self.x, self.y), size=(self.width, dp(3)))
        self.bind(pos=self._update_indicator, size=self._update_indicator)


class RepoEntry(BoxLayout):
    """Visual entry for an added repository with delete capability."""

    def __init__(self, repo_name: str, repo_url: str, ext_count: int = 0, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint = (1, None)
        self.height = dp(56)
        self.padding = dp(10)
        self.spacing = dp(8)

        with self.canvas.before:
            Color(*DARK_CARD)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
        self.bind(pos=self._update_rect, size=self._update_rect)

        # Info column
        info = BoxLayout(orientation='vertical', size_hint=(0.75, 1))
        name_label = Label(
            text=f'[b]{repo_name}[/b]', 
            markup=True, 
            color=TEXT_PRIMARY, 
            font_size=dp(13),
            size_hint=(1, 0.55),
            halign='left'
        )
        name_label.bind(size=lambda s, v: setattr(s, 'text_size', v))

        url_label = Label(
            text=repo_url[:40] + '...' if len(repo_url) > 40 else repo_url,
            color=TEXT_SECONDARY,
            font_size=dp(10),
            size_hint=(1, 0.45),
            halign='left'
        )
        url_label.bind(size=lambda s, v: setattr(s, 'text_size', v))

        info.add_widget(name_label)
        info.add_widget(url_label)

        # Extension count badge
        count_badge = Label(
            text=str(ext_count),
            font_size=dp(12),
            bold=True,
            color=(0, 0, 0, 1),
            size_hint=(None, None),
            size=(dp(32), dp(32)),
            pos_hint={'center_y': 0.5}
        )
        with count_badge.canvas.before:
            Color(*BADGE_GOLD)
            self.badge_rect = RoundedRectangle(pos=count_badge.pos, size=count_badge.size, radius=[dp(16)])
        count_badge.bind(pos=self._update_badge, size=self._update_badge)

        # Delete button
        delete_btn = Button(
            text='🗑',
            font_size=dp(16),
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            pos_hint={'center_y': 0.5},
            background_normal='',
            background_color=(0.3, 0.1, 0.1, 1)
        )
        delete_btn.bind(on_press=self.delete_repo)

        self.add_widget(info)
        self.add_widget(count_badge)
        self.add_widget(delete_btn)

        self.repo_url = repo_url
        self.repo_name = repo_name

    def _update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

    def _update_badge(self, *args):
        self.badge_rect.pos = self.badge.pos
        self.badge_rect.size = self.badge.size

    def delete_repo(self, instance):
        """Remove repo from cache and UI."""
        import os
        import json
        from core.extension_manager import REPO_CACHE_DIR

        for f in os.listdir(REPO_CACHE_DIR):
            path = os.path.join(REPO_CACHE_DIR, f)
            try:
                with open(path) as file:
                    data = json.load(file)
                if data.get('meta', {}).get('name') == self.repo_name:
                    os.remove(path)
                    break
            except:
                pass

        parent = self.parent
        if parent:
            parent.remove_widget(self)


class SettingsScreen(Screen):
    """
    Enhanced Settings Screen with:
    - Proxy configuration + live testing
    - Visual repo.json management (add/delete/list)
    - Library stats cards
    - Full bottom navigation
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical')

        # ── HEADER ──
        header = BoxLayout(size_hint=(1, None), height=dp(56), padding=[dp(12), dp(8)])
        with header.canvas.before:
            Color(*DARK_HEADER)
            hrect = Rectangle(pos=header.pos, size=header.size)
        header.bind(pos=lambda obj, val: setattr(hrect, 'pos', val))
        header.bind(size=lambda obj, val: setattr(hrect, 'size', val))
        header.add_widget(Label(text='[b]⚙️ Settings[/b]', markup=True, font_size=dp(20), color=GOLD))

        # ── SCROLLABLE CONTENT ──
        scroll = ScrollView(size_hint=(1, 1))
        content = BoxLayout(orientation='vertical', spacing=dp(12), padding=dp(16), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))

        # ── PROXY SECTION ──
        content.add_widget(self._section_title('🌐 Proxy Configuration'))
        content.add_widget(Label(
            text='Add proxies to avoid IP blocking. Your real IP is used by default.',
            color=TEXT_SECONDARY, font_size=dp(11), size_hint=(1, None), height=dp(30),
            halign='left'
        ))

        self.proxy_input = TextInput(
            hint_text='http://user:pass@host:port  or  socks5://127.0.0.1:1080',
            multiline=False, background_color=DARK_INPUT, foreground_color=TEXT_PRIMARY,
            cursor_color=GOLD, hint_text_color=TEXT_SECONDARY,
            padding=[dp(12), dp(10)], font_size=dp(13), size_hint=(1, None), height=dp(45)
        )
        content.add_widget(self.proxy_input)

        proxy_btn_row = BoxLayout(size_hint=(1, None), height=dp(42), spacing=dp(8))
        save_proxy_btn = GoldButton(text='💾 Save Proxy', size_hint=(0.5, 1))
        save_proxy_btn.bind(on_press=self.save_proxy)
        test_proxy_btn = DarkButton(text='🧪 Test Proxy', size_hint=(0.5, 1))
        test_proxy_btn.bind(on_press=self.test_proxy)
        proxy_btn_row.add_widget(save_proxy_btn)
        proxy_btn_row.add_widget(test_proxy_btn)
        content.add_widget(proxy_btn_row)

        self.proxy_status = Label(
            text='No proxy configured. Using DIRECT connection (Your IP).',
            color=PROXY_GREEN, font_size=dp(11), size_hint=(1, None), height=dp(24)
        )
        content.add_widget(self.proxy_status)

        # ── REPO SECTION ──
        content.add_widget(self._section_title('🧩 Extension Repositories'))
        content.add_widget(Label(
            text='Add repo.json URLs (Tachiyomi/Mihon compatible) to install extensions.',
            color=TEXT_SECONDARY, font_size=dp(11), size_hint=(1, None), height=dp(30),
            halign='left'
        ))

        self.repo_input = TextInput(
            hint_text='https://raw.githubusercontent.com/.../repo.json',
            multiline=False, background_color=DARK_INPUT, foreground_color=TEXT_PRIMARY,
            cursor_color=GOLD, hint_text_color=TEXT_SECONDARY,
            padding=[dp(12), dp(10)], font_size=dp(13), size_hint=(1, None), height=dp(45)
        )
        content.add_widget(self.repo_input)

        add_repo_btn = GoldButton(text='➕ Add Repository', size_hint=(1, None), height=dp(42))
        add_repo_btn.bind(on_press=self.add_repo)
        content.add_widget(add_repo_btn)

        # Saved repos list
        content.add_widget(Label(
            text='Installed Repositories:', color=TEXT_PRIMARY, font_size=dp(13),
            size_hint=(1, None), height=dp(28), halign='left'
        ))

        self.repos_list = BoxLayout(orientation='vertical', spacing=dp(6), size_hint=(1, None))
        self.repos_list.bind(minimum_height=self.repos_list.setter('height'))
        content.add_widget(self.repos_list)

        # ── STATS SECTION ──
        content.add_widget(self._section_title('📊 Library Stats'))

        from core.database import db
        stats = db.get_stats()
        stats_grid = GridLayout(cols=2, spacing=dp(8), size_hint=(1, None), height=dp(100))
        stats_data = [
            ('📚 Manga', str(stats['manga_count'])),
            ('📖 Chapters', str(stats['chapter_count'])),
            ('✅ Read', str(stats['read_count'])),
            ('⬇ Downloaded', str(stats['download_count'])),
        ]
        for label, value in stats_data:
            box = BoxLayout(orientation='vertical', padding=dp(8))
            with box.canvas.before:
                Color(*DARK_CARD)
                RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(8)])
            box.bind(pos=lambda obj, val, b=box: setattr(b.canvas.before.children[-1], 'pos', val))
            box.bind(size=lambda obj, val, b=box: setattr(b.canvas.before.children[-1], 'size', val))
            box.add_widget(Label(text=value, color=GOLD, font_size=dp(18), bold=True))
            box.add_widget(Label(text=label, color=TEXT_SECONDARY, font_size=dp(11)))
            stats_grid.add_widget(box)
        content.add_widget(stats_grid)

        # Spacer
        content.add_widget(Label(size_hint=(1, None), height=dp(20)))

        scroll.add_widget(content)

        # ── BOTTOM NAV ──
        nav = BoxLayout(size_hint=(1, None), height=dp(64), padding=[dp(4), dp(4)])
        with nav.canvas.before:
            Color(*DARK_HEADER)
            nrect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda obj, val: setattr(nrect, 'pos', val))
        nav.bind(size=lambda obj, val: setattr(nrect, 'size', val))

        for icon, label, screen in [
            ("📚", "Library", "library"), ("🔔", "Updates", "updates"), 
            ("🔍", "Browse", "browse"), ("🧩", "Extensions", "extensions"), ("⚙️", "More", "settings")
        ]:
            btn = BottomNavButton(icon=icon, label=label, screen_name=screen, active=(screen=="settings"))
            btn.bind(on_touch_down=self._on_nav)
            nav.add_widget(btn)

        self.layout.add_widget(header)
        self.layout.add_widget(scroll)
        self.layout.add_widget(nav)
        self.add_widget(self.layout)

        Clock.schedule_once(self.load_repos, 0.3)
        Clock.schedule_once(self.load_proxy_status, 0.3)

    def _section_title(self, text):
        return Label(text=text, color=GOLD, font_size=dp(15), bold=True,
                    size_hint=(1, None), height=dp(32), halign='left', markup=True)

    def _on_nav(self, instance, touch):
        if instance.collide_point(*touch.pos):
            App.get_running_app().switch_screen(instance.screen_name)
            return True
        return False

    def load_proxy_status(self, dt):
        from core.network import ProxyPool
        pool = ProxyPool()
        if pool.proxies:
            count = len([p for p in pool.proxies if p['url'] not in pool.failed_proxies])
            self.proxy_status.text = f'✅ {count} proxy(s) configured. Rotation ACTIVE.'
            self.proxy_status.color = PROXY_GREEN
        else:
            self.proxy_status.text = 'No proxy configured. Using DIRECT connection (Your IP).'
            self.proxy_status.color = PROXY_GREEN

    def save_proxy(self, instance):
        from core.network import add_proxy_to_imperial
        url = self.proxy_input.text.strip()
        if url:
            add_proxy_to_imperial(url)
            self.proxy_input.text = ''
            self.load_proxy_status(0)
            self._popup('✅ Success', f'Proxy saved and activated:\n{url}')
        else:
            self._popup('⚠️ Error', 'Please enter a proxy URL')

    def test_proxy(self, instance):
        url = self.proxy_input.text.strip()
        if not url:
            self._popup('⚠️ Error', 'Enter a proxy URL to test')
            return
        import requests
        try:
            r = requests.get('https://httpbin.org/ip', proxies={'http': url, 'https': url}, timeout=10)
            if r.status_code == 200:
                ip = r.json().get('origin', 'unknown')
                self._popup('✅ Proxy Working', f'Connected IP: {ip}')
            else:
                self._popup('❌ Proxy Failed', f'Status: {r.status_code}')
        except Exception as e:
            self._popup('❌ Proxy Failed', str(e))

    def add_repo(self, instance):
        from core.extension_manager import ext_manager
        url = self.repo_input.text.strip()
        if not url:
            self._popup('⚠️ Error', 'Please enter a repo.json URL')
            return

        loading_popup = self._popup('⏳ Loading', 'Fetching repository...', auto_dismiss=False)

        def _do_add(dt):
            try:
                success = ext_manager.add_repo(url)
                loading_popup.dismiss()
                if success:
                    self.repo_input.text = ''
                    self.load_repos(0)
                    self._popup('✅ Success', 'Repository added! Extensions installed.')
                else:
                    self._popup('❌ Failed', 'Could not add repository. Check URL and connection.')
            except Exception as e:
                loading_popup.dismiss()
                self._popup('❌ Error', str(e))

        Clock.schedule_once(_do_add, 0.1)

    def load_repos(self, dt):
        self.repos_list.clear_widgets()
        import os
        import json
        from core.extension_manager import REPO_CACHE_DIR

        if not os.path.exists(REPO_CACHE_DIR):
            self.repos_list.add_widget(Label(
                text='No repositories added yet.',
                color=TEXT_SECONDARY, font_size=dp(12), size_hint=(1, None), height=dp(36)
            ))
            return

        found = False
        for filename in os.listdir(REPO_CACHE_DIR):
            if not filename.endswith('.json'):
                continue
            try:
                with open(os.path.join(REPO_CACHE_DIR, filename)) as f:
                    data = json.load(f)
                meta = data.get('meta', {})
                name = meta.get('name', filename)
                ext_count = len(data.get('extensions', []))

                entry = RepoEntry(
                    repo_name=name,
                    repo_url=meta.get('url', 'Unknown'),
                    ext_count=ext_count
                )
                self.repos_list.add_widget(entry)
                found = True
            except:
                pass

        if not found:
            self.repos_list.add_widget(Label(
                text='No repositories added yet.',
                color=TEXT_SECONDARY, font_size=dp(12), size_hint=(1, None), height=dp(36)
            ))

    def _popup(self, title, message, auto_dismiss=True):
        box = BoxLayout(orientation='vertical', padding=dp(16), spacing=dp(12))
        box.add_widget(Label(text=f'[b]{title}[/b]', markup=True, color=GOLD, font_size=dp(16)))
        box.add_widget(Label(text=message, color=TEXT_PRIMARY, font_size=dp(13)))
        btn = GoldButton(text='OK', size_hint=(1, None), height=dp(44))
        box.add_widget(btn)
        popup = Popup(
            title='', content=box, size_hint=(0.85, None), 
            height=dp(200), auto_dismiss=auto_dismiss,
            background_color=DARK_CARD, separator_color=GOLD
        )
        btn.bind(on_press=popup.dismiss)
        popup.open()
        return popup
