"""Local document versions and immutable, offset-addressed text evidence."""
from dataclasses import dataclass, asdict
import hashlib
import json
from pathlib import Path
import sqlite3


@dataclass(frozen=True)
class Evidence:
    source_id: str
    title: str
    page: int
    start: int
    end: int
    quote: str
    score: float = 0.0

    @property
    def id(self):
        return f"{self.source_id}:p{self.page}:{self.start}-{self.end}"

    def to_dict(self):
        return {**asdict(self), "id": self.id}


class Library:
    def __init__(self, path="scholartrace.sqlite"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS sources (
          id TEXT PRIMARY KEY, title TEXT NOT NULL, doi TEXT, locator TEXT,
          kind TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS pages (
          source_id TEXT REFERENCES sources(id), number INTEGER NOT NULL,
          text TEXT NOT NULL, PRIMARY KEY(source_id, number)
        );
        """)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    def add(self, title, pages, doi=None, locator=None, kind="local_text"):
        if not title.strip() or not pages or not any(p.strip() for p in pages):
            raise ValueError("A title and nonempty extracted text are required")
        if not all(isinstance(p, str) for p in pages):
            raise ValueError("Each page must be text")
        digest = hashlib.sha256(json.dumps(pages, ensure_ascii=False).encode()).hexdigest()
        # Identical extracted content is one version; do not silently replace metadata.
        sid = "S-" + digest
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO sources(id,title,doi,locator,kind,digest) VALUES(?,?,?,?,?,?)",
                            (sid, title.strip(), doi, locator, kind, digest))
            self.db.executemany("INSERT OR IGNORE INTO pages VALUES(?,?,?)",
                                [(sid, i, text) for i, text in enumerate(pages, 1)])
        return sid

    def ingest_bytes(self, name, data, title=None, doi=None):
        if len(data) > 25 * 1024 * 1024:
            raise ValueError("Document exceeds 25 MiB limit")
        suffix = Path(name).suffix.lower()
        if suffix == ".pdf":
            from io import BytesIO
            try:
                from pypdf import PdfReader
            except ImportError as exc:
                raise ValueError("Install the pdf extra to import PDF files") from exc
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported")
            pages = [page.extract_text() or "" for page in reader.pages]
            kind = "local_pdf"
        elif suffix in (".txt", ".md"):
            pages = [data.decode("utf-8-sig")]
            kind = "local_text"
        else:
            raise ValueError("Supported file types: .pdf, .txt, .md")
        return self.add(title or Path(name).stem, pages, doi, Path(name).name, kind)

    def ingest(self, path, title=None, doi=None):
        path = Path(path)
        if path.stat().st_size > 25 * 1024 * 1024:
            raise ValueError("Document exceeds 25 MiB limit")
        return self.ingest_bytes(path.name, path.read_bytes(), title, doi)

    def sources(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM sources ORDER BY title,id")]

    def pages(self):
        return [dict(r) for r in self.db.execute("""SELECT pages.*, sources.title FROM pages
               JOIN sources ON sources.id=pages.source_id ORDER BY source_id,number""")]

    def source(self, sid):
        row = self.db.execute("SELECT * FROM sources WHERE id=?", (sid,)).fetchone()
        return dict(row) if row else None

    def verify(self, e):
        row = self.db.execute("SELECT text FROM pages WHERE source_id=? AND number=?",
                              (e.source_id, e.page)).fetchone()
        source = self.source(e.source_id)
        return bool(row and source and source["title"] == e.title and
                    0 <= e.start < e.end <= len(row["text"]) and
                    row["text"][e.start:e.end] == e.quote)
