# 🏛️ Imperial Reader v1.0

A Tachiyomi/Mihon-inspired manga reader for Android, built on the Duke2 Enhanced scraping engine.

![Theme](assets/preview.png)

## Features

- **Black & Gold UI** — Premium dark theme with rose-gold accents
- **Pixel-style Icons** — Retro manga reader aesthetic
- **Cloudflare Bypass** — Mihon/Tachiyomi WebView cookie method + TLS impersonation
- **Proxy Rotation** — Built-in proxy pool with auto-fallback
- **Extension System** — repo.json compatible (like Tachiyomi/Mihon)
- **Library Management** — SQLite-based with reading history
- **Offline Reading** — Download chapters for offline access
- **IP Protection** — Uses your real IP by default with proxy fallback

## 📁 Project Structure

```
imperial_reader/
├── main.py                 # Entry point
├── buildozer.spec          # Android build config
├── requirements.txt        # Python dependencies
├── core/
│   ├── network.py          # HTTP engine + CF bypass + proxies
│   ├── database.py         # SQLite library DB
│   ├── source_api.py       # Extension interface (Tachiyomi-style)
│   └── extension_manager.py # repo.json loader
├── ui/
│   └── app.py              # Kivy UI (all screens)
├── extensions/
│   └── mangademo.py        # Example extension
└── assets/
    └── icons/              # Pixel icons
```

## 🚀 Build Instructions

### Prerequisites

```bash
# Install Python 3.8+
pip install --upgrade pip

# Install buildozer for Android
pip install buildozer cython

# Install dependencies
pip install -r requirements.txt
```

### Run on Desktop (Testing)

```bash
cd imperial_reader
python main.py
```

### Build for Android

```bash
cd imperial_reader

# Initialize buildozer (first time only)
buildozer init

# Build APK
buildozer android debug

# Deploy to connected device
buildozer android debug deploy run

# Release build
buildozer android release
```

The APK will be at: `bin/imperialreader-1.0.0-arm64-v8a-debug.apk`

### Build with Docker (Recommended)

```bash
docker run --rm -v $(pwd):/home/user/app   kivy/buildozer buildozer android debug
```

## 🔗 How to Add Proxies

### Method 1: Settings UI
1. Open Imperial Reader
2. Go to **⚙️ More → Settings**
3. Enter proxy URL in "Proxy Configuration"
4. Tap "Save Proxy"

### Method 2: Config File
Create/edit `~/.imperial_reader/proxies.json`:

```json
[
  "http://proxy1.example.com:8080",
  "http://user:pass@proxy2.com:3128",
  "socks5://127.0.0.1:1080"
]
```

### Method 3: Environment Variable
```bash
export IMPERIAL_PROXY="http://user:pass@host:port"
```

### Method 4: In Code
```python
from core.network import add_proxy_to_imperial
add_proxy_to_imperial("http://your-proxy:8080")
```

### Recommended Proxy Services
| Service | Type | Best For |
|---------|------|----------|
| Bright Data | Residential | Serious scraping |
| Smartproxy | Rotating | Geo-targeting |
| Oxylabs | Residential | Large pools |
| Webshare | Datacenter | Free tier |
| PacketStream | P2P | Cheapest |

## 🧩 How to Add Extensions

### Via repo.json (Tachiyomi-compatible)
1. Go to **🧩 Extensions**
2. Enter repo URL in "Extension Repos"
3. Tap "Add Repo"

Example repo.json format:
```json
{
  "meta": {"name": "My Repo", "version": 1},
  "extensions": [{
    "name": "MySource",
    "pkg": "imperial.extension.en.mysource",
    "apk": "https://example.com/mysource.py",
    "lang": "en",
    "version": {"code": 1, "name": "1.0"}
  }]
}
```

### Manual Extension
Create a Python file in `~/.imperial_reader/extensions/`:

```python
from core.source_api import ParsedHttpSource, SManga, SChapter, Page, MangasPage

class MySource(ParsedHttpSource):
    name = "MySource"
    base_url = "https://manga-site.com"
    lang = "en"

    def popular_manga_parse(self, soup) -> MangasPage:
        # Parse HTML with BeautifulSoup
        pass

    def manga_details_parse(self, soup, manga) -> SManga:
        pass

    def chapter_list_parse(self, soup, manga) -> list:
        pass

    def page_list_parse(self, soup, chapter) -> list:
        pass
```

## 🛡️ Cloudflare Bypass

Imperial Reader implements **Mihon/Tachiyomi's method**:

1. **Detect** CF challenge (403/503 + `Server: cloudflare`)
2. **Launch WebView** to solve JS challenge
3. **Extract cookies** (`cf_clearance`, `__cf_bm`)
4. **Inject** into HTTP session
5. **Retry** request

Combined with Duke2's:
- Proxy rotation
- TLS fingerprint impersonation (curl_cffi)
- Exponential backoff

## 📦 Dependencies

- `kivy==2.2.1` — UI framework
- `requests` — HTTP client
- `beautifulsoup4` — HTML parsing
- `lxml` — Fast HTML parser
- `Pillow` — Image handling
- `urllib3` — HTTP utilities

Optional (for enhanced bypass):
- `curl_cffi` — TLS impersonation
- `httpx` — HTTP/2 support
- `pyppeteer` — Headless browser fallback

## 📄 License

Built on Duke2 Enhanced Media Scraper.
Extension architecture inspired by Tachiyomi/Mihon.
