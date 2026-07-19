"""
Example Imperial Reader Extension
Save to extensions/ folder or load via repo.json
"""

from core.source_api import ParsedHttpSource, SManga, SChapter, Page, MangasPage
import re

class MangaDemo(ParsedHttpSource):
    name = "MangaDemo"
    base_url = "https://example-manga-site.com"
    lang = "en"

    def popular_manga_request(self, page: int) -> str:
        return f"{self.base_url}/popular?page={page}"

    def popular_manga_parse(self, soup) -> MangasPage:
        mangas = []
        for item in soup.select(".manga-item"):
            mangas.append(SManga(
                title=item.select_one(".title").text.strip() if item.select_one(".title") else "Unknown",
                url=item.select_one("a")["href"] if item.select_one("a") else "",
                thumbnail_url=item.select_one("img")["src"] if item.select_one("img") else "",
                source_id=self.id
            ))
        has_next = bool(soup.select_one(".next-page"))
        return MangasPage(mangas=mangas, has_next_page=has_next)

    def latest_updates_request(self, page: int) -> str:
        return f"{self.base_url}/latest?page={page}"

    def latest_updates_parse(self, soup) -> MangasPage:
        return self.popular_manga_parse(soup)

    def search_manga_request(self, page, query, filters) -> str:
        return f"{self.base_url}/search?q={query}&page={page}"

    def search_manga_parse(self, soup) -> MangasPage:
        return self.popular_manga_parse(soup)

    def manga_details_parse(self, soup, manga: SManga) -> SManga:
        desc = soup.select_one(".description")
        manga.description = desc.text.strip() if desc else ""
        auth = soup.select_one(".author")
        manga.author = auth.text.strip() if auth else ""
        art = soup.select_one(".artist")
        manga.artist = art.text.strip() if art else ""
        genre_el = soup.select(".genre a")
        manga.genre = ", ".join(a.text for a in genre_el) if genre_el else ""
        status_el = soup.select_one(".status")
        if status_el:
            manga.status = self.parse_status(status_el.text)
        manga.initialized = True
        return manga

    def chapter_list_parse(self, soup, manga) -> list:
        chapters = []
        for item in soup.select(".chapter-item"):
            link = item.select_one("a")
            name_el = item.select_one(".name")
            ch = SChapter(
                url=link["href"] if link else "",
                name=name_el.text.strip() if name_el else "Chapter",
                chapter_number=float(re.findall(r"[\d.]+", item.text)[0]) if re.findall(r"[\d.]+", item.text) else 0,
                date_upload=0,
                manga_url=manga.url
            )
            chapters.append(ch)
        return chapters

    def page_list_parse(self, soup, chapter) -> list:
        pages = []
        for i, img in enumerate(soup.select(".page-image")):
            src = img.get("src", "")
            pages.append(Page(index=i, image_url=src, url=src))
        return pages
