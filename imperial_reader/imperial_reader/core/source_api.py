"""
Imperial Reader - Source API
Mimics Tachiyomi/Mihon's extension architecture.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import IntEnum

class MangaStatus(IntEnum):
    UNKNOWN = 0
    ONGOING = 1
    COMPLETED = 2
    LICENSED = 3
    PUBLISHING_FINISHED = 4
    CANCELLED = 5
    ON_HIATUS = 6

@dataclass
class SManga:
    url: str = ""
    title: str = ""
    thumbnail_url: str = ""
    author: str = ""
    artist: str = ""
    description: str = ""
    genre: str = ""
    status: int = MangaStatus.UNKNOWN
    initialized: bool = False
    source_id: str = ""
    source_name: str = ""

@dataclass
class SChapter:
    url: str = ""
    name: str = ""
    chapter_number: float = 0.0
    date_upload: float = 0.0
    date_fetch: float = 0.0
    scanlator: str = ""
    manga_url: str = ""

@dataclass
class Page:
    index: int = 0
    url: str = ""
    image_url: str = ""
    uri: str = ""

@dataclass
class MangasPage:
    mangas: List[SManga] = field(default_factory=list)
    has_next_page: bool = False

@dataclass
class Filter:
    name: str = ""
    type: str = "text"
    state: Any = None
    values: List[str] = field(default_factory=list)

class Source(ABC):
    name: str = "Unknown Source"
    base_url: str = ""
    lang: str = "en"
    id: str = ""
    supports_latest: bool = True
    is_nsfw: bool = False

    def __init__(self):
        if not self.id:
            import hashlib
            self.id = hashlib.md5(f"{self.name}/{self.lang}".encode()).hexdigest()[:16]

    @abstractmethod
    def fetch_popular_manga(self, page: int = 1) -> MangasPage:
        pass

    @abstractmethod
    def fetch_latest_updates(self, page: int = 1) -> MangasPage:
        pass

    @abstractmethod
    def fetch_search_manga(self, page: int = 1, query: str = "", filters: List[Filter] = None) -> MangasPage:
        pass

    @abstractmethod
    def get_manga_details(self, manga: SManga) -> SManga:
        pass

    @abstractmethod
    def get_chapter_list(self, manga: SManga) -> List[SChapter]:
        pass

    @abstractmethod
    def get_page_list(self, chapter: SChapter) -> List[Page]:
        pass

    def get_filter_list(self) -> List[Filter]:
        return []

    def get_manga_url(self, manga: SManga) -> str:
        return manga.url if manga.url.startswith("http") else self.base_url + manga.url

    def get_chapter_url(self, chapter: SChapter) -> str:
        return chapter.url if chapter.url.startswith("http") else self.base_url + chapter.url

    def parse_status(self, status_str: str) -> int:
        s = status_str.lower()
        if any(x in s for x in ['ongoing', 'publishing', 'serializ']):
            return MangaStatus.ONGOING
        elif any(x in s for x in ['completed', 'finished', 'complete']):
            return MangaStatus.COMPLETED
        elif any(x in s for x in ['licensed', 'license']):
            return MangaStatus.LICENSED
        elif any(x in s for x in ['hiatus', 'on hiatus']):
            return MangaStatus.ON_HIATUS
        elif any(x in s for x in ['cancelled', 'canceled']):
            return MangaStatus.CANCELLED
        return MangaStatus.UNKNOWN

class ParsedHttpSource(Source):
    def __init__(self):
        super().__init__()
        from core.network import get_session
        self.session = get_session()

    def fetch_popular_manga(self, page: int = 1) -> MangasPage:
        url = self.popular_manga_request(page)
        html = self.session.get_page_content(url)
        soup = self._to_soup(html)
        return self.popular_manga_parse(soup)

    def fetch_latest_updates(self, page: int = 1) -> MangasPage:
        url = self.latest_updates_request(page)
        html = self.session.get_page_content(url)
        soup = self._to_soup(html)
        return self.latest_updates_parse(soup)

    def fetch_search_manga(self, page: int = 1, query: str = "", filters: List[Filter] = None) -> MangasPage:
        url = self.search_manga_request(page, query, filters)
        html = self.session.get_page_content(url)
        soup = self._to_soup(html)
        return self.search_manga_parse(soup)

    def get_manga_details(self, manga: SManga) -> SManga:
        url = self.manga_details_request(manga)
        html = self.session.get_page_content(url)
        soup = self._to_soup(html)
        return self.manga_details_parse(soup, manga)

    def get_chapter_list(self, manga: SManga) -> List[SChapter]:
        url = self.chapter_list_request(manga)
        html = self.session.get_page_content(url)
        soup = self._to_soup(html)
        return self.chapter_list_parse(soup, manga)

    def get_page_list(self, chapter: SChapter) -> List[Page]:
        url = self.page_list_request(chapter)
        html = self.session.get_page_content(url)
        soup = self._to_soup(html)
        return self.page_list_parse(soup, chapter)

    def _to_soup(self, html: str):
        from bs4 import BeautifulSoup
        return BeautifulSoup(html, 'html.parser')

    def popular_manga_request(self, page: int) -> str:
        return f"{self.base_url}/popular?page={page}"
    def popular_manga_parse(self, soup) -> MangasPage:
        raise NotImplementedError
    def latest_updates_request(self, page: int) -> str:
        return f"{self.base_url}/latest?page={page}"
    def latest_updates_parse(self, soup) -> MangasPage:
        raise NotImplementedError
    def search_manga_request(self, page: int, query: str, filters: List[Filter]) -> str:
        return f"{self.base_url}/search?q={query}&page={page}"
    def search_manga_parse(self, soup) -> MangasPage:
        raise NotImplementedError
    def manga_details_request(self, manga: SManga) -> str:
        return manga.url if manga.url.startswith("http") else self.base_url + manga.url
    def manga_details_parse(self, soup, manga: SManga) -> SManga:
        raise NotImplementedError
    def chapter_list_request(self, manga: SManga) -> str:
        return self.manga_details_request(manga)
    def chapter_list_parse(self, soup, manga: SManga) -> List[SChapter]:
        raise NotImplementedError
    def page_list_request(self, chapter: SChapter) -> str:
        return chapter.url if chapter.url.startswith("http") else self.base_url + chapter.url
    def page_list_parse(self, soup, chapter: SChapter) -> List[Page]:
        raise NotImplementedError
