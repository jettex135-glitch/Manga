"""
Imperial Reader - Network Engine
Cloudflare Bypass | Proxy Rotation | TLS Impersonation
Based on Duke2 Enhanced + Mihon/Tachiyomi WebView cookie method
"""

import os
import re
import json
import time
import random
import threading
from urllib.parse import urlparse
from typing import Optional, Dict, List

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    requests = None

try:
    from curl_cffi import requests as cf_requests
    CF_AVAILABLE = True
except ImportError:
    CF_AVAILABLE = False
    cf_requests = None

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None

from bs4 import BeautifulSoup

# ── BUILT-IN PROXY LIST ──────────────────────────────────────────────────
BUILT_IN_PROXIES = [
    {"url": "http://proxy.example.com:8080", "type": "http", "region": "US"},
]

# ── PROXY POOL ───────────────────────────────────────────────────────────

class ProxyPool:
    def __init__(self, custom_proxies: List[str] = None):
        self.proxies: List[Dict] = []
        self.current_index = 0
        self.lock = threading.Lock()
        self.failed_proxies: set = set()

        for p in BUILT_IN_PROXIES:
            self.proxies.append(p)
        self._load_user_proxies()
        if custom_proxies:
            for url in custom_proxies:
                self.add_proxy(url)

    def _load_user_proxies(self):
        proxy_file = os.path.expanduser("~/.imperial_reader/proxies.json")
        if os.path.exists(proxy_file):
            try:
                with open(proxy_file, 'r') as f:
                    data = json.load(f)
                for entry in data:
                    if isinstance(entry, str):
                        self.add_proxy(entry)
                    elif isinstance(entry, dict):
                        self.proxies.append(entry)
            except Exception as e:
                print(f"[!] Failed to load user proxies: {e}")

    def add_proxy(self, url: str, proxy_type: str = "http", region: str = "unknown"):
        parsed = urlparse(url)
        if parsed.scheme in ('http', 'https', 'socks4', 'socks5'):
            self.proxies.append({"url": url, "type": proxy_type, "region": region, "added": time.time()})
            return True
        return False

    def get_next(self) -> Optional[str]:
        with self.lock:
            available = [p for p in self.proxies if p["url"] not in self.failed_proxies]
            if not available:
                return None
            proxy = available[self.current_index % len(available)]
            self.current_index += 1
            return proxy["url"]

    def mark_failed(self, url: str):
        self.failed_proxies.add(url)

    def get_user_ip(self) -> str:
        try:
            r = requests.get("https://api.ipify.org?format=json", timeout=10)
            return r.json().get("ip", "unknown")
        except:
            return "unknown"

# ── CLOUDFLARE BYPASS ────────────────────────────────────────────────────

class CloudflareBypass:
    CF_INDICATORS = [
        "cf-browser-verification", "cf-challenge-running", "challenge-platform",
        "__cf_bm", "cf_clearance", "Just a moment", "Checking your browser",
        "DDoS protection by Cloudflare",
    ]

    def __init__(self, session=None):
        self.session = session
        self.cookies: Dict[str, str] = {}
        self.user_agent: str = self._get_chrome_ua()
        self.webview_available = self._check_webview()

    def _get_chrome_ua(self) -> str:
        chrome_versions = ["120","121","122","123","124","125","126","127","128","129","130","131","132","133"]
        ver = random.choice(chrome_versions)
        return f"Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{ver}.0.0.0 Mobile Safari/537.36"

    def _check_webview(self) -> bool:
        try:
            from jnius import autoclass
            return True
        except ImportError:
            try:
                import pyppeteer
                return True
            except ImportError:
                return False

    def is_cloudflare_blocked(self, response) -> bool:
        if response.status_code not in (403, 503, 429):
            return False
        content = getattr(response, 'text', '')
        headers = dict(getattr(response, 'headers', {}))
        if 'cloudflare' not in headers.get('Server', '').lower():
            return False
        for indicator in self.CF_INDICATORS:
            if indicator in content:
                return True
        if 'jschl_vc' in content or 'jschl_answer' in content:
            return True
        return False

    def bypass_via_webview(self, url: str, timeout: int = 45) -> Dict[str, str]:
        cookies = {}
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            activity = PythonActivity.mActivity
            WebView = autoclass('android.webkit.WebView')
            WebSettings = autoclass('android.webkit.WebSettings')
            CookieManager = autoclass('android.webkit.CookieManager')

            webview = WebView(activity)
            settings = webview.getSettings()
            settings.setJavaScriptEnabled(True)
            settings.setUserAgentString(self.user_agent)
            webview.loadUrl(url)

            start = time.time()
            while time.time() - start < timeout:
                time.sleep(2)
                cookie_str = CookieManager.getInstance().getCookie(url)
                if cookie_str and 'cf_clearance' in cookie_str:
                    break

            cookie_str = CookieManager.getInstance().getCookie(url)
            if cookie_str:
                for cookie in cookie_str.split(';'):
                    if '=' in cookie:
                        k, v = cookie.strip().split('=', 1)
                        cookies[k] = v
        except ImportError:
            try:
                import asyncio
                import pyppeteer
                async def _solve():
                    browser = await pyppeteer.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
                    page = await browser.newPage()
                    await page.setUserAgent(self.user_agent)
                    await page.goto(url, {"waitUntil": "networkidle2", "timeout": timeout * 1000})
                    start = time.time()
                    while time.time() - start < timeout:
                        cookies_list = await page.cookies()
                        cookie_dict = {c['name']: c['value'] for c in cookies_list}
                        if 'cf_clearance' in cookie_dict:
                            break
                        await asyncio.sleep(2)
                    cookies_list = await page.cookies()
                    await browser.close()
                    return {c['name']: c['value'] for c in cookies_list}
                loop = asyncio.new_event_loop()
                cookies = loop.run_until_complete(_solve())
                loop.close()
            except Exception as e:
                print(f"[!] WebView bypass failed: {e}")
        return cookies

    def apply_bypass(self, url: str, response=None) -> bool:
        print(f"[*] Attempting Cloudflare bypass for {url}...")
        cookies = self.bypass_via_webview(url)
        if cookies:
            self.cookies.update(cookies)
            if self.session:
                for name, value in cookies.items():
                    self.session.cookies.set(name, value)
            print(f"[+] Cloudflare bypass successful! Got {len(cookies)} cookies.")
            return True
        print("[!] Cloudflare bypass failed.")
        return False

# ── IMPERIAL SESSION ─────────────────────────────────────────────────────

class ImperialSession:
    def __init__(self, engine: str = "auto", proxy: str = None, 
                 use_proxy_rotation: bool = True, custom_proxies: List[str] = None):
        self.engine = engine
        self.proxy = proxy
        self.use_proxy_rotation = use_proxy_rotation
        self.proxy_pool = ProxyPool(custom_proxies)
        self.session = None
        self.cf_bypass = None
        self.cookie_jar_path = os.path.expanduser("~/.imperial_reader/cookies.json")
        os.makedirs(os.path.dirname(self.cookie_jar_path), exist_ok=True)
        self._init_session()

    def _get_headers(self) -> Dict[str, str]:
        chrome_versions = ["120","121","122","123","124","125","126","127","128","129","130","131","132","133"]
        ver = random.choice(chrome_versions)
        return {
            "User-Agent": f"Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{ver}.0.0.0 Mobile Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Sec-Ch-Ua": f'"Not_A Brand";v="8", "Chromium";v="{ver}", "Google Chrome";v="{ver}"',
            "Sec-Ch-Ua-Mobile": "?1",
            "Sec-Ch-Ua-Platform": '"Android"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "Connection": "keep-alive",
        }

    def _init_session(self):
        headers = self._get_headers()
        current_proxy = self.proxy
        if self.use_proxy_rotation and not current_proxy:
            current_proxy = self.proxy_pool.get_next()

        if self.engine == "curl_cffi" and CF_AVAILABLE:
            self.session = cf_requests.Session(impersonate="chrome")
            self.session.headers.update(headers)
            if current_proxy:
                self.session.proxies = {"http": current_proxy, "https": current_proxy}
            print("[+] Engine: curl_cffi (TLS impersonation)")
        elif self.engine == "httpx" and HTTPX_AVAILABLE:
            self.session = httpx.Client(http2=True, headers=headers, timeout=30.0, follow_redirects=True)
            if current_proxy:
                self.session.proxies = {"http://": current_proxy, "https://": current_proxy}
            print("[+] Engine: httpx (HTTP/2)")
        else:
            self.session = requests.Session()
            self.session.headers.update(headers)
            retry = Retry(total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
            adapter = HTTPAdapter(max_retries=retry)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)
            if current_proxy:
                self.session.proxies = {"http": current_proxy, "https": current_proxy}
            print("[+] Engine: requests (standard)")

        self._load_cookies()
        self.cf_bypass = CloudflareBypass(self.session)

    def _load_cookies(self):
        if os.path.exists(self.cookie_jar_path):
            try:
                with open(self.cookie_jar_path, 'r') as f:
                    cookies = json.load(f)
                for name, value in cookies.items():
                    self.session.cookies.set(name, value)
                print(f"[+] Loaded {len(cookies)} saved cookies")
            except Exception as e:
                print(f"[!] Cookie load error: {e}")

    def _save_cookies(self):
        try:
            cookies = {c.name: c.value for c in self.session.cookies}
            with open(self.cookie_jar_path, 'w') as f:
                json.dump(cookies, f)
        except Exception as e:
            print(f"[!] Cookie save error: {e}")

    def get(self, url: str, **kwargs):
        max_retries = kwargs.pop('max_retries', 3)
        for attempt in range(max_retries):
            try:
                response = self.session.get(url, timeout=kwargs.get('timeout', 30), **kwargs)
                if self.cf_bypass.is_cloudflare_blocked(response):
                    print(f"[!] Cloudflare detected on attempt {attempt + 1}")
                    if self.cf_bypass.apply_bypass(url):
                        response = self.session.get(url, timeout=kwargs.get('timeout', 30), **kwargs)
                        if response.status_code == 200:
                            self._save_cookies()
                            return response
                    if self.use_proxy_rotation:
                        new_proxy = self.proxy_pool.get_next()
                        if new_proxy:
                            print(f"[*] Rotating to proxy: {new_proxy}")
                            self.session.proxies = {"http": new_proxy, "https": new_proxy}
                elif response.status_code == 200:
                    return response
                elif response.status_code == 429:
                    wait = 2 ** attempt + random.uniform(1, 3)
                    print(f"[!] Rate limited. Waiting {wait:.1f}s...")
                    time.sleep(wait)
            except Exception as e:
                print(f"[!] Request error (attempt {attempt + 1}): {e}")
                if self.use_proxy_rotation:
                    new_proxy = self.proxy_pool.get_next()
                    if new_proxy:
                        self.session.proxies = {"http": new_proxy, "https": new_proxy}
                time.sleep(2 ** attempt)
        return None

    def get_page_content(self, url: str) -> str:
        resp = self.get(url)
        if resp:
            return resp.text
        raise Exception(f"Failed to fetch {url} after all retries")

    def close(self):
        self._save_cookies()
        if hasattr(self.session, 'close'):
            self.session.close()

_session_instance = None

def get_session(engine="auto", proxy=None, use_proxy_rotation=True, custom_proxies=None):
    global _session_instance
    if _session_instance is None:
        _session_instance = ImperialSession(engine=engine, proxy=proxy, use_proxy_rotation=use_proxy_rotation, custom_proxies=custom_proxies)
    return _session_instance

def add_proxy_to_imperial(proxy_url: str):
    config_dir = os.path.expanduser("~/.imperial_reader")
    os.makedirs(config_dir, exist_ok=True)
    proxy_file = os.path.join(config_dir, "proxies.json")
    proxies = []
    if os.path.exists(proxy_file):
        with open(proxy_file, 'r') as f:
            proxies = json.load(f)
    if proxy_url not in proxies:
        proxies.append(proxy_url)
        with open(proxy_file, 'w') as f:
            json.dump(proxies, f, indent=2)
        print(f"[+] Proxy added: {proxy_url}")
    else:
        print(f"[*] Proxy already exists: {proxy_url}")
