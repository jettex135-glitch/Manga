"""
Imperial Reader - Database Layer
SQLite-based library management, reading progress, and history.
"""

import os
import sqlite3
import json
import time
from typing import List, Dict, Optional
from dataclasses import dataclass
from contextlib import contextmanager

DB_PATH = os.path.expanduser("~/.imperial_reader/library.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

@dataclass
class MangaEntry:
    id: int = None
    title: str = ""
    url: str = ""
    thumbnail_url: str = ""
    source_id: str = ""
    source_name: str = ""
    description: str = ""
    author: str = ""
    artist: str = ""
    status: int = 0
    genre: str = ""
    lang: str = "en"
    date_added: float = 0
    last_read: float = 0
    unread_count: int = 0
    total_chapters: int = 0
    favorite: bool = False
    categories: str = ""
    local_path: str = ""

@dataclass
class ChapterEntry:
    id: int = None
    manga_id: int = 0
    url: str = ""
    name: str = ""
    chapter_number: float = 0
    date_upload: float = 0
    date_fetch: float = 0
    read: bool = False
    bookmark: bool = False
    last_page_read: int = 0
    total_pages: int = 0
    download_path: str = ""

@dataclass
class HistoryEntry:
    id: int = None
    manga_id: int = 0
    chapter_id: int = 0
    chapter_name: str = ""
    manga_title: str = ""
    thumbnail_url: str = ""
    last_read: float = 0
    time_read: int = 0

@dataclass
class SearchHistoryEntry:
    id: int = None
    query: str = ""
    source_id: str = ""
    timestamp: float = 0

class ImperialDatabase:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS manga (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL, url TEXT UNIQUE NOT NULL,
                    thumbnail_url TEXT, source_id TEXT NOT NULL,
                    source_name TEXT, description TEXT,
                    author TEXT, artist TEXT, status INTEGER DEFAULT 0,
                    genre TEXT, lang TEXT DEFAULT 'en',
                    date_added REAL DEFAULT 0, last_read REAL DEFAULT 0,
                    unread_count INTEGER DEFAULT 0, total_chapters INTEGER DEFAULT 0,
                    favorite INTEGER DEFAULT 0, categories TEXT DEFAULT '[]',
                    local_path TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chapters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manga_id INTEGER NOT NULL, url TEXT NOT NULL,
                    name TEXT NOT NULL, chapter_number REAL DEFAULT 0,
                    date_upload REAL DEFAULT 0, date_fetch REAL DEFAULT 0,
                    read INTEGER DEFAULT 0, bookmark INTEGER DEFAULT 0,
                    last_page_read INTEGER DEFAULT 0, total_pages INTEGER DEFAULT 0,
                    download_path TEXT,
                    UNIQUE(manga_id, url)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manga_id INTEGER NOT NULL, chapter_id INTEGER NOT NULL,
                    chapter_name TEXT, manga_title TEXT,
                    thumbnail_url TEXT, last_read REAL DEFAULT 0,
                    time_read INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL, source_id TEXT,
                    timestamp REAL DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL, order_index INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                INSERT OR IGNORE INTO categories (name, order_index) VALUES 
                ('Reading', 0), ('Completed', 1), ('Plan to Read', 2), ('Dropped', 3)
            """)

    def add_manga(self, manga: MangaEntry) -> int:
        with self._connect() as conn:
            cursor = conn.execute("""
                INSERT OR REPLACE INTO manga 
                (title, url, thumbnail_url, source_id, source_name, description,
                 author, artist, status, genre, lang, date_added, favorite, categories)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (manga.title, manga.url, manga.thumbnail_url, manga.source_id,
                manga.source_name, manga.description, manga.author, manga.artist,
                manga.status, manga.genre, manga.lang, time.time(),
                int(manga.favorite), manga.categories or '[]'))
            return cursor.lastrowid

    def get_manga(self, manga_id: int) -> Optional[MangaEntry]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM manga WHERE id = ?", (manga_id,)).fetchone()
            return self._row_to_manga(row) if row else None

    def get_manga_by_url(self, url: str) -> Optional[MangaEntry]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM manga WHERE url = ?", (url,)).fetchone()
            return self._row_to_manga(row) if row else None

    def get_library(self, favorite_only: bool = False, category: str = None) -> List[MangaEntry]:
        with self._connect() as conn:
            query = "SELECT * FROM manga WHERE 1=1"
            params = []
            if favorite_only:
                query += " AND favorite = 1"
            if category:
                query += " AND categories LIKE ?"
                params.append(f'%"{category}"%')
            query += " ORDER BY last_read DESC"
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_manga(r) for r in rows]

    def update_manga(self, manga_id: int, **kwargs):
        with self._connect() as conn:
            fields = []
            values = []
            for k, v in kwargs.items():
                fields.append(f"{k} = ?")
                values.append(v)
            values.append(manga_id)
            conn.execute(f"UPDATE manga SET {', '.join(fields)} WHERE id = ?", values)

    def delete_manga(self, manga_id: int):
        with self._connect() as conn:
            conn.execute("DELETE FROM chapters WHERE manga_id = ?", (manga_id,))
            conn.execute("DELETE FROM history WHERE manga_id = ?", (manga_id,))
            conn.execute("DELETE FROM manga WHERE id = ?", (manga_id,))

    def _row_to_manga(self, row) -> MangaEntry:
        return MangaEntry(
            id=row['id'], title=row['title'], url=row['url'],
            thumbnail_url=row['thumbnail_url'], source_id=row['source_id'],
            source_name=row['source_name'], description=row['description'],
            author=row['author'], artist=row['artist'], status=row['status'],
            genre=row['genre'], lang=row['lang'], date_added=row['date_added'],
            last_read=row['last_read'], unread_count=row['unread_count'],
            total_chapters=row['total_chapters'], favorite=bool(row['favorite']),
            categories=row['categories'], local_path=row['local_path']
        )

    def add_chapters(self, chapters: List[ChapterEntry]):
        with self._connect() as conn:
            for ch in chapters:
                conn.execute("""
                    INSERT OR REPLACE INTO chapters
                    (manga_id, url, name, chapter_number, date_upload, date_fetch,
                     read, bookmark, last_page_read, total_pages, download_path)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (ch.manga_id, ch.url, ch.name, ch.chapter_number,
                    ch.date_upload, time.time(), int(ch.read), int(ch.bookmark),
                    ch.last_page_read, ch.total_pages, ch.download_path))

    def get_chapters(self, manga_id: int) -> List[ChapterEntry]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM chapters WHERE manga_id = ? ORDER BY chapter_number DESC", (manga_id,)).fetchall()
            return [self._row_to_chapter(r) for r in rows]

    def get_chapter(self, chapter_id: int) -> Optional[ChapterEntry]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM chapters WHERE id = ?", (chapter_id,)).fetchone()
            return self._row_to_chapter(row) if row else None

    def update_chapter(self, chapter_id: int, **kwargs):
        with self._connect() as conn:
            fields, values = [], []
            for k, v in kwargs.items():
                fields.append(f"{k} = ?")
                values.append(v)
            values.append(chapter_id)
            conn.execute(f"UPDATE chapters SET {', '.join(fields)} WHERE id = ?", values)

    def _row_to_chapter(self, row) -> ChapterEntry:
        return ChapterEntry(
            id=row['id'], manga_id=row['manga_id'], url=row['url'],
            name=row['name'], chapter_number=row['chapter_number'],
            date_upload=row['date_upload'], date_fetch=row['date_fetch'],
            read=bool(row['read']), bookmark=bool(row['bookmark']),
            last_page_read=row['last_page_read'], total_pages=row['total_pages'],
            download_path=row['download_path']
        )

    def add_history(self, entry: HistoryEntry):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO history
                (manga_id, chapter_id, chapter_name, manga_title, thumbnail_url, last_read, time_read)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (entry.manga_id, entry.chapter_id, entry.chapter_name,
                entry.manga_title, entry.thumbnail_url, entry.last_read, entry.time_read))

    def get_history(self, limit: int = 50) -> List[HistoryEntry]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM history ORDER BY last_read DESC LIMIT ?", (limit,)).fetchall()
            return [self._row_to_history(r) for r in rows]

    def _row_to_history(self, row) -> HistoryEntry:
        return HistoryEntry(
            id=row['id'], manga_id=row['manga_id'], chapter_id=row['chapter_id'],
            chapter_name=row['chapter_name'], manga_title=row['manga_title'],
            thumbnail_url=row['thumbnail_url'], last_read=row['last_read'],
            time_read=row['time_read']
        )

    def add_search_history(self, query: str, source_id: str = ""):
        with self._connect() as conn:
            conn.execute("INSERT INTO search_history (query, source_id, timestamp) VALUES (?, ?, ?)",
                        (query, source_id, time.time()))

    def get_search_history(self, source_id: str = "", limit: int = 20) -> List[SearchHistoryEntry]:
        with self._connect() as conn:
            if source_id:
                rows = conn.execute("SELECT * FROM search_history WHERE source_id = ? ORDER BY timestamp DESC LIMIT ?",
                                   (source_id, limit)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM search_history ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
            return [self._row_to_search_history(r) for r in rows]

    def clear_search_history(self):
        with self._connect() as conn:
            conn.execute("DELETE FROM search_history")

    def _row_to_search_history(self, row) -> SearchHistoryEntry:
        return SearchHistoryEntry(id=row['id'], query=row['query'], source_id=row['source_id'], timestamp=row['timestamp'])

    def get_stats(self) -> Dict:
        with self._connect() as conn:
            manga_count = conn.execute("SELECT COUNT(*) FROM manga").fetchone()[0]
            chapter_count = conn.execute("SELECT COUNT(*) FROM chapters").fetchone()[0]
            read_count = conn.execute("SELECT COUNT(*) FROM chapters WHERE read = 1").fetchone()[0]
            download_count = conn.execute("SELECT COUNT(*) FROM chapters WHERE download_path != ''").fetchone()[0]
            return {"manga_count": manga_count, "chapter_count": chapter_count,
                    "read_count": read_count, "download_count": download_count,
                    "unread_count": chapter_count - read_count}

db = ImperialDatabase()
