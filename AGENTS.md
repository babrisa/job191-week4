# AGENTS.md — Link Shortener

## What this is
A tiny FastAPI + SQLite service that turns long URLs into short codes.
- `POST /shorten` `{"url": "https://...", "alias": "my-link"}` (`alias` optional: 1-32 chars of `[A-Za-z0-9_-]`, case-sensitive) → `{"code": "b", "short_url": "/b"}`; `409` if the alias is taken or reserved
- `GET /{code}` → `307` redirect to the stored URL, `404` if the code is unknown

## Where things are
| Path | Purpose |
|---|---|
| `main.py` | The whole app: DB setup (`init_db`), base62 `encode`, request models, routes |
| `tests/test_main.py` | pytest suite using FastAPI `TestClient` (see `tests/AGENTS.md`) |
| `docs/TASKS.md` | The backlog of small features (pick one at a time) |
| `links.db` | SQLite file created at import time; gitignored, safe to delete |
| `.claude/skills/implement-feature/` | Reusable workflow for implementing a task |

## Commands
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                      # must stay green
uvicorn main:app --reload      # http://localhost:8000/docs
```

## Product boundaries
In scope: shortening, redirecting, and small per-link features (alias, stats, expiry).
Out of scope — do not add without asking:
- user accounts, auth, or API keys
- new services, queues, caches, or an ORM / migration framework
- a frontend or templates
- new dependencies beyond `requirements.txt`

## Conventions
- Keep everything in `main.py` unless it grows past ~300 lines.
- Use parameterized SQL (`?` placeholders) only; never format values into SQL.
- Schema changes go in `init_db()` and must be backward compatible with an
  existing `links.db` (add columns with defaults; don't drop tables).
- Validation errors use `HTTPException` with a clear `detail` string and the
  right status (400 bad input, 404 unknown, 409 conflict, 410 gone).
- Route order matters: fixed paths (e.g. `/stats/...`) must be declared
  before the catch-all `GET /{code}`.

## Change workflow
1. **Understand** — read the task, `main.py`, and the related tests.
2. **Test first** — add a failing behavioral test for the new behavior.
3. **Implement** — the smallest change in `main.py` that makes it pass.
4. **Verify** — run `pytest -q`; all old and new tests must pass.
5. **Summarize** — what changed, which files, and any remaining risks.
