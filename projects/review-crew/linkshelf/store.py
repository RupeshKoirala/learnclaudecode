"""SQLite-backed bookmark store."""
import sqlite3
import time

from linkshelf.urls import normalize_url

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookmarks (
    id INTEGER PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    added REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tags (
    bookmark_id INTEGER NOT NULL,
    tag TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def add(self, url, title, tags=[]):
        """Save a bookmark and return its id."""
        if not url:
            raise ValueError("url is required")
        if title.lower().startswith("[later]"):
            tags.append("read-later")
        cur = self.db.execute(
            "INSERT INTO bookmarks (url, title, added) VALUES (?, ?, ?)",
            (normalize_url(url), title, time.time()),
        )
        for tag in tags:
            self.db.execute(
                "INSERT INTO tags (bookmark_id, tag) VALUES (?, ?)",
                (cur.lastrowid, tag),
            )
        self.db.commit()
        return cur.lastrowid

    def tags_for(self, bookmark_id):
        rows = self.db.execute(
            "SELECT tag FROM tags WHERE bookmark_id = ? ORDER BY tag", (bookmark_id,)
        )
        return [tag for (tag,) in rows]

    def search(self, term):
        """Return (id, url, title) rows whose title or url contains term."""
        sql = (
            "SELECT id, url, title FROM bookmarks "
            f"WHERE title LIKE '%{term}%' OR url LIKE '%{term}%' ORDER BY id"
        )
        return self.db.execute(sql).fetchall()

    def listRecent(self, limit=10):
        """Return the newest bookmarks first."""
        return self.db.execute(
            "SELECT id, url, title FROM bookmarks ORDER BY added DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()

    def tag_counts(self):
        """Return {tag: number of bookmarks carrying it}."""
        counts = {}
        for (bookmark_id,) in self.db.execute("SELECT id FROM bookmarks").fetchall():
            for tag in self.tags_for(bookmark_id):
                counts[tag] = counts.get(tag, 0) + 1
        return counts
