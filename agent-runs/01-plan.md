# Stage 1 — Plan (read-only Claude Code Plan subagent, claude-sonnet)

## Prompt given to the agent

```text
You are working in the repository at /Users/baris/Documents/job191-assignments/job191-week4 (a small FastAPI link shortener). First read its AGENTS.md, tests/AGENTS.md, main.py, tests/test_main.py and docs/TASKS.md.

Inspect task 1 (Custom alias) in docs/TASKS.md and propose an implementation plan. Do not edit any files. List the expected behavior (requests, responses, status codes), edge cases (including how a custom alias could collide with auto-generated base62 codes or with route paths), affected files, and the tests you would add. Return the plan as markdown.
```

## Agent output (verbatim)

# Plan: Task 1, Custom alias for `POST /shorten`

I read AGENTS.md, tests/AGENTS.md, main.py, tests/test_main.py and docs/TASKS.md and edited nothing. I did not run pytest and did not open README.md or `.claude/skills/implement-feature/`.

## Current state

- `POST /shorten` inserts the URL, then sets `code = encode(row_id)`.
- `GET /{code}` is the catch-all redirect. The code column is `TEXT UNIQUE`, so no schema change is needed. A custom alias is just a code the client picks, so `GET /{code}` stays the same.
- **Latent bug that aliases would trigger.** Auto codes are `encode(id)` and aliases share the same column. Suppose someone claims alias `c`, which equals `encode(2)`. When the auto counter later reaches id 2, `UPDATE ... SET code='c'` raises `sqlite3.IntegrityError`.
  - The result is a 500.
  - The transaction is never committed, so the AUTOINCREMENT counter rolls back too.
  - Every later auto-shorten then retries the same id and fails the same way, so auto-shortening is permanently broken until the alias row is removed.
  - Fixing this is a required part of the task.

## Expected behavior

| Request | Response |
|---|---|
| `{"url": "https://x.com"}` (no alias, or `"alias": null`) | 200 `{"code": "<base62>", "short_url": "/<code>"}`, unchanged |
| `{"url": "https://x.com", "alias": "my-link"}`, alias free | 200 `{"code": "my-link", "short_url": "/my-link"}`. Status stays 200 to match the existing endpoint. |
| Alias already used, by a custom alias or an auto code | 409 `{"detail": "alias already in use"}` |
| Alias is a reserved route name | 409 `{"detail": "alias is reserved"}` (see Decisions) |
| Alias malformed: empty string, whitespace, `/`, `?`, `#`, non-ASCII, longer than 32 chars | 400 with a clear detail |
| Bad URL together with any alias | 400, the existing url error. URL validation runs first. |
| `alias` is not a string (e.g. `123`) | 422 from pydantic. Declare `alias: str | None = None`. |
| `GET /my-link` | 307 with `location` set to the stored URL (existing route) |

- Aliases are case-sensitive, which matches SQLite's default for `TEXT UNIQUE` and base62's mixed case. So `Foo` and `foo` are different aliases.
- A repeat of the same alias with the same URL is still 409. It is not idempotent, so the first owner is never silently overwritten.
- A failed alias request must not leave a row behind.

## Edge cases and collisions

1. **Alias vs a future auto code.** Aliases such as `b`, `c` or `10` are valid base62 and will equal a future `encode(id)`. Options:
   - (a) Reject all base62-looking aliases. This is hostile and ambiguous, since many are legitimate words.
   - (b) Keep aliases unrestricted and make auto-generation collision-safe. **Recommended.**

   Auto-path fix:
   - In one transaction, INSERT the row with a NULL code.
   - Try `UPDATE links SET code=? WHERE id=?` with `encode(id)`.
   - On `IntegrityError`, delete or reuse that row and repeat with the next id. A loop bounded by a safety cap is fine.
   - Alternative: before computing the code, run `SELECT 1 FROM links WHERE code=?`. Still catch the error for races.
   - Do not rely only on the pre-check. Concurrency is possible, and a `UNIQUE` violation is the authoritative signal.
2. **Alias vs an existing auto code.** For example, alias `b` after id 1 exists. The UNIQUE constraint raises `IntegrityError`, which is mapped to 409. No separate query is required, which also avoids a check-then-insert race.
3. **Alias vs route paths.**
   - Methods differ, so `POST /shorten` does not clash with `GET /shorten` in routing terms.
   - FastAPI registers `/docs`, `/redoc`, `/openapi.json` and `/docs/oauth2-redirect` before the catch-all. An alias like `docs` would be stored but `GET /docs` would show Swagger, so the alias would be unreachable.
   - Task 2 will add `/stats/{code}`. A single-segment alias `stats` would shadow nothing today, but reserving it is a cheap safeguard.
   - Reserve a small constant set, for example `RESERVED_ALIASES = {"shorten", "docs", "redoc", "openapi.json", "stats", "favicon.ico"}`.
   - The alias regex `^[A-Za-z0-9_-]{1,32}$` already excludes `/` and `.`, so `openapi.json` and `favicon.ico` are impossible. Keep them in the set only if the regex is loosened to allow `.`.
   - Compare reserved names case-insensitively.
   - AGENTS.md says fixed paths must be declared before `/{code}`. That rule is about route order and is unaffected.
4. **Path-safety characters.** The regex above rules out `/`, `?`, `#`, `%`, spaces and Unicode lookalikes.
5. **Empty string.** `""` returns 400. Only omitted or null means auto-generate.
6. **Leading and trailing whitespace.** Do not strip. A padded alias fails the regex and returns 400.
7. **Existing `links.db`.** It may already contain rows. No migration is needed, so it stays backward compatible.

## Decisions to confirm

- Status for a reserved alias: 409 (my pick, since the task says "otherwise 409") or 400.
- Length limit: 32 characters, with a minimum of 1.
- Allowed characters: `[A-Za-z0-9_-]`.

## Affected files

- `/Users/baris/Documents/job191-assignments/job191-week4/main.py` (the only code change):
  - Add `alias: str | None = None` to `ShortenRequest`.
  - Add the `ALIAS_RE` and `RESERVED_ALIASES` constants.
  - Alias branch: validate the URL, then the alias (400, then reserved), then `INSERT INTO links (code, url) VALUES (?, ?)`. Map `IntegrityError` to `HTTPException(409)`. Keep parameterized SQL.
  - Auto branch: make it collision-safe as in edge case 1.
- `/Users/baris/Documents/job191-assignments/job191-week4/tests/test_main.py`: new tests.
- `/Users/baris/Documents/job191-assignments/job191-week4/AGENTS.md` and `README.md`: update the `POST /shorten` contract line to show the optional `alias`. Optional but recommended.
- Not touched: `requirements.txt` (no new dependencies) and `links.db`.

## Tests to add

All tests use only `TestClient`, unique aliases from `uuid4().hex[:8]`, and `follow_redirects=False`. They follow `test_<feature>_<expected_outcome>`.

1. `test_alias_is_used_as_code`: POST with an alias returns 200, `code == alias` and `short_url == "/<alias>"`.
2. `test_alias_redirects_to_url`: GET `/<alias>` returns 307 and the `location` header equals the URL.
3. `test_alias_duplicate_returns_409`: the same alias twice returns 409 with a `detail`. The first alias still redirects to the first URL.
4. `test_alias_taken_by_auto_code_returns_409`: shorten without an alias to get `code`, then request that code as an alias and expect 409.
5. `test_alias_invalid_characters_return_400`: parametrize over `""`, `"a b"`, `"a/b"`, `"a?b"` and a 33-character alias.
6. `test_alias_reserved_name_returns_409`: parametrize over `docs`, `redoc`, `shorten`, `stats`.
7. `test_alias_with_bad_url_returns_400`: `ftp://` plus a valid alias returns 400, and the alias is then still free, because a follow-up POST with a good URL succeeds.
8. `test_alias_non_string_returns_422`: `alias: 123`.
9. `test_alias_is_case_sensitive`: `Abc<uid>` and `abc<uid>` can both be claimed, and each redirects to its own URL.
10. `test_no_alias_still_autogenerates`: existing behavior with `alias: null` and with the field omitted.
11. `test_auto_code_skips_alias_that_collides_with_next_id`: regression test for the wedge bug.
    - Shorten without an alias to get `c0`.
    - Compute the next code with a test-local base62 decoder and encoder. Do not import `main`. This means duplicating the alphabet `ascii_letters + digits`, which is acceptable.
    - Claim that next code as an alias, which returns 200.
    - Shorten without an alias again and expect 200 with `code != alias`.
    - Check that the alias still redirects to its own URL and the new code to its own URL.
    - This relies on single-process, sequential test execution.
    - The test must fail on the current code once the alias feature exists, so write it first (test-first, per AGENTS.md).

## Implementation order

1. Write the tests above, with test 11 included, and confirm they fail.
2. Update the request model and constants.
3. Implement the alias branch with the `IntegrityError` to 409 mapping.
4. Make the auto-generation path collision-safe.
5. Run `pytest -q`. All old and new tests must pass.
6. Update the docs, then summarize the changes and remaining risks.

## Remaining risks

- A concurrent race between two requests claiming the same alias is handled by the UNIQUE constraint.
- Auto-generation may skip ids, so codes could have gaps. This is acceptable.
- The reserved set must be kept in sync as routes are added, for example Task 2's `/stats/...`.

### Critical Files for Implementation
- /Users/baris/Documents/job191-assignments/job191-week4/main.py
- /Users/baris/Documents/job191-assignments/job191-week4/tests/test_main.py
- /Users/baris/Documents/job191-assignments/job191-week4/AGENTS.md
- /Users/baris/Documents/job191-assignments/job191-week4/README.md
