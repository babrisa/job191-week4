"""Link Shortener — starter app for Week 5.

A deliberately tiny FastAPI service you will make *agent-native*. Run it, read it,
then use your coding agent (Antigravity by default) plus the tasks in docs/TASKS.md.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
Test:
    pytest
"""
import re
import sqlite3
import string
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

DB_PATH = Path(__file__).parent / "links.db"
ALPHABET = string.ascii_letters + string.digits

ALIAS_RE = re.compile(r"[A-Za-z0-9_-]{1,32}")
# Single-segment paths the app serves (or will, for task 2). Case-sensitive like routes.
RESERVED_ALIASES = {"shorten", "docs", "redoc", "stats"}
MAX_AUTO_ATTEMPTS = 1000  # defensive bound; each alias can block at most one id

app = FastAPI(title="Link Shortener")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_db()) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS links (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                url  TEXT NOT NULL
            )"""
        )
        conn.commit()


init_db()


def encode(n: int) -> str:
    """Base62-encode a row id into a short code."""
    base = len(ALPHABET)
    if n == 0:
        return ALPHABET[0]
    chars = []
    while n > 0:
        n, r = divmod(n, base)
        chars.append(ALPHABET[r])
    return "".join(reversed(chars))


class ShortenRequest(BaseModel):
    url: str
    alias: str | None = None


@app.post("/shorten")
def shorten(req: ShortenRequest):
    if not req.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="url must start with http:// or https://")
    if req.alias is not None:
        if not ALIAS_RE.fullmatch(req.alias):
            raise HTTPException(
                status_code=400,
                detail="alias must be 1-32 characters of letters, digits, '_' or '-'",
            )
        if req.alias in RESERVED_ALIASES:
            raise HTTPException(status_code=409, detail="alias is reserved")
        with closing(get_db()) as conn:
            try:
                conn.execute("INSERT INTO links (code, url) VALUES (?, ?)", (req.alias, req.url))
                conn.commit()
            except sqlite3.IntegrityError:
                raise HTTPException(status_code=409, detail="alias already in use")
        return {"code": req.alias, "short_url": f"/{req.alias}"}
    with closing(get_db()) as conn:
        for _ in range(MAX_AUTO_ATTEMPTS):
            cur = conn.execute("INSERT INTO links (url) VALUES (?)", (req.url,))
            row_id = cur.lastrowid
            code = encode(row_id)
            try:
                conn.execute("UPDATE links SET code = ? WHERE id = ?", (code, row_id))
            except sqlite3.IntegrityError:
                # code already claimed as a custom alias: drop this id and try the next
                conn.execute("DELETE FROM links WHERE id = ?", (row_id,))
                continue
            conn.commit()
            return {"code": code, "short_url": f"/{code}"}
        conn.rollback()
    raise HTTPException(status_code=500, detail="could not generate a free code")


@app.get("/{code}")
def redirect(code: str):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown code")
    return RedirectResponse(url=row["url"], status_code=307)
