# Stage 2 — Implement via the implement-feature skill (Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are a coding agent working in the repository /Users/baris/Documents/job191-assignments/job191-week4 (cd there first; it has its own venv at .venv — run tests with `.venv/bin/pytest -q`). Only edit files inside that repository. Do not run git commands.

Invoke the repository's reusable workflow: read `.claude/skills/implement-feature/SKILL.md` and follow it exactly, with $ARGUMENTS = "Task 1 — Custom alias".

An approved plan for this task is in `agent-runs/01-plan.md`; use it. Decisions confirmed by the human: reserved aliases return 409; alias length 1–32; allowed characters [A-Za-z0-9_-]; aliases are case-sensitive; and the auto-generated code path must be made collision-safe so an alias that equals a future base62 code cannot break auto-shortening (include the regression test for that). Update the POST /shorten contract line in AGENTS.md and README.md to mention the optional alias.

End with the Summary block the skill asks for (step 7), plus the output of the failing test run from step 4 and the final pytest output.
```

## Agent output (verbatim)

I implemented Task 1 (custom alias) following the implement-feature skill, using the plan in `agent-runs/01-plan.md` and your confirmed decisions. All 26 tests pass.

## Step 3: behavior stated before editing
- No alias or `alias: null`: 200, auto code, unchanged.
- Free alias: 200 `{code: alias, short_url: "/alias"}`, and `GET /alias` returns 307.
- Alias already used (custom or auto code), or reserved (`shorten`, `docs`, `redoc`, `openapi.json`, `stats`, `favicon.ico`, compared case-insensitively): 409.
- Invalid alias (empty, whitespace, `/`, `?`, `#`, non-ASCII, longer than 32): 400.
- Bad URL together with an alias: 400, checked first.
- Non-string alias: 422.
- Aliases are case-sensitive.
- The auto-code path skips codes already claimed as aliases.

## Step 4: failing test run, before any `main.py` change
The new tests failed for behavioral reasons (wrong status, 404 or a missing `location` header), not import or syntax errors.
```
FAILED tests/test_main.py::test_alias_is_used_as_code - AssertionError: asser...
FAILED tests/test_main.py::test_alias_redirects_to_url - assert 404 == 307
FAILED tests/test_main.py::test_alias_duplicate_returns_409 - assert 200 == 409
FAILED tests/test_main.py::test_alias_taken_by_auto_code_returns_409 - assert...
FAILED tests/test_main.py::test_alias_invalid_returns_400[] - assert 200 == 400
FAILED tests/test_main.py::test_alias_invalid_returns_400[a b] - assert 200 =...
FAILED tests/test_main.py::test_alias_invalid_returns_400[a/b] - assert 200 =...
FAILED tests/test_main.py::test_alias_invalid_returns_400[a?b] - assert 200 =...
FAILED tests/test_main.py::test_alias_invalid_returns_400[a#b] - assert 200 =...
FAILED tests/test_main.py::test_alias_invalid_returns_400[caf\xe9] - assert 2...
FAILED tests/test_main.py::test_alias_invalid_returns_400[ abc] - assert 200 ...
FAILED tests/test_main.py::test_alias_invalid_returns_400[xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx]
FAILED tests/test_main.py::test_alias_max_length_is_accepted - AssertionError...
FAILED tests/test_main.py::test_alias_reserved_name_returns_409[shorten] - as...
FAILED tests/test_main.py::test_alias_reserved_name_returns_409[docs] - asser...
FAILED tests/test_main.py::test_alias_reserved_name_returns_409[redoc] - asser...
FAILED tests/test_main.py::test_alias_reserved_name_returns_409[stats] - asser...
FAILED tests/test_main.py::test_alias_reserved_name_returns_409[DOCS] - asser...
FAILED tests/test_main.py::test_alias_non_string_returns_422 - assert 200 == 422
FAILED tests/test_main.py::test_alias_is_case_sensitive - KeyError: 'location'
20 failed, 6 passed, 1 warning in 0.45s
```
The 6 that passed were the 3 original tests, `test_alias_with_bad_url_returns_400_and_alias_stays_free`, `test_no_alias_still_autogenerates`, and `test_auto_code_skips_alias_that_collides_with_next_id`. That last one is the collision regression test. It passes at this stage only because the old code ignores `alias`. I did not run it against "alias implemented but auto path not made collision-safe", so I can't show it failing for the intended reason.

## Step 6: final pytest output
```
.venv/bin/pytest -q
26 passed, 1 warning in 0.32s
```
The warning is the pre-existing Starlette `httpx` deprecation notice.

## Summary
- **Task:** 1, Custom alias for `POST /shorten`.
- **Files changed:**
  - `/Users/baris/Documents/job191-assignments/job191-week4/main.py`
  - `/Users/baris/Documents/job191-assignments/job191-week4/tests/test_main.py`
  - `/Users/baris/Documents/job191-assignments/job191-week4/AGENTS.md`
  - `/Users/baris/Documents/job191-assignments/job191-week4/README.md`
- **Behavior added:**
  - Optional `alias` (`str | None`) on `ShortenRequest`, with the status codes listed in Step 3.
  - Alias conflicts are detected through the UNIQUE constraint, so there is no check-then-insert race.
  - Collision-safe auto path: it inserts a row, tries to set `encode(id)` as the code, and on `IntegrityError` deletes that row and moves to the next id. It commits once at the end and caps at 1000 attempts, then returns 500.
  - The transaction is deliberately not rolled back after a collision, so the AUTOINCREMENT counter advances past the claimed code. As a result, auto codes can have gaps.
  - No schema change and no new dependencies.
- **Tests added** (all through `TestClient`, with unique values):
  - alias used as code
  - alias redirects
  - duplicate alias returns 409
  - alias taken by an auto code returns 409
  - invalid aliases return 400 (8 cases)
  - 32-character alias accepted
  - reserved names return 409 (5 cases, including `DOCS`)
  - bad URL with an alias returns 400 and the alias stays free
  - non-string alias returns 422
  - case sensitivity
  - no-alias autogeneration
  - the auto-code collision regression test, which uses a test-local base62 encoder and decoder and claims the next auto code as an alias
- **Docs:** I updated the `POST /shorten` contract line in `AGENTS.md`. In `README.md` I added an alias curl example and updated the files list; the README had no contract line of its own, so the example is the contract update there.
- **pytest:** 26 passed.
- **Remaining risks:**
  - The reserved set must be kept in sync when routes are added, for example Task 2's `/stats/...`.
  - `openapi.json` and `favicon.ico` in the reserved set can never match the alias regex today (no `.`). They are kept in case the regex is loosened.
  - The regression test assumes sequential, single-process execution against the persistent `links.db`.
