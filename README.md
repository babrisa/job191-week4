# Starter — Link Shortener

A tiny FastAPI + SQLite service that you will make easier for a coding agent to understand and modify. The application already works; you will add repository guidance, one scoped instruction, one reusable workflow, and complete one feature.

## Setup

```bash
pip install -r requirements.txt
pytest                       # 3 tests should pass
uvicorn main:app --reload    # http://localhost:8000  (docs at /docs)
```

## Try it

```bash
curl -X POST localhost:8000/shorten -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
# -> {"code":"b","short_url":"/b"}  then GET localhost:8000/<code> redirects

# optional custom alias (1-32 chars of [A-Za-z0-9_-], case-sensitive; 409 if taken or reserved)
curl -X POST localhost:8000/shorten -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com","alias":"my-link"}'
# -> {"code":"my-link","short_url":"/my-link"}
```

## Files

- `main.py` — the app (`POST /shorten` with optional `alias`, `GET /{code}`)
- `tests/test_main.py` — the existing pytest suite
- `docs/TASKS.md` — choose one feature to implement

Start by running the existing tests, then read all three files before adding agent guidance.
