# Stage 3 — Review, round 1 (read-only Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are a code reviewer for the repository /Users/baris/Documents/job191-assignments/job191-week4 (a FastAPI link shortener). Do NOT edit any files. You may run read-only commands, including `git -C /Users/baris/Documents/job191-assignments/job191-week4 show HEAD` / `git diff HEAD~1` and `.venv/bin/pytest -q` from that directory.

Review the most recent commit (HEAD), which implements Task 1 "Custom alias" from docs/TASKS.md. Judge it against AGENTS.md, tests/AGENTS.md, and docs/TASKS.md: correctness (including SQLite transaction / AUTOINCREMENT behavior in the collision-safe auto-code loop), status codes, test quality (public API only, success + failure, independence, whether each test would actually catch the bug it is named for), and scope (no unrelated changes, no new dependencies).

Return exactly this format:
VERDICT: ACCEPT or REVISE
Then a short explanation, then a numbered list of findings (each with file:line, severity blocker/minor/nit, and the concrete fix you recommend).
```

## Agent output (verbatim)

VERDICT: REVISE

The implementation in main.py is correct. One test is vacuous: it is named for the collision-safe auto-code loop but never exercises that loop. pytest -q gives 26 passed.

Correctness:
- Transaction and AUTOINCREMENT behavior is sound. Python's sqlite3 opens an implicit transaction on the INSERT. A failed UPDATE (UNIQUE violation) aborts only that statement, so the transaction stays open. The DELETE of the orphan row does not reset sqlite_sequence, because AUTOINCREMENT never reuses ids and the counter only rolls back if the transaction rolls back. The next loop iteration therefore gets row_id+1.
- On exhaustion, `conn.rollback()` cleanly undoes everything. Any other exception leaves the connection closed uncommitted, which also rolls back.
- Status codes are right: 400 for bad URL or alias, 409 for taken or reserved, 422 for a non-string alias (pydantic v2 does not coerce int to str), 200 on success. Parameterized SQL is used throughout. There are no new dependencies and requirements.txt is untouched.
- Scope: AGENTS.md and README.md edits are appropriate. The agent-runs/*.md transcripts are extra but harmless.

Findings:

1. tests/test_main.py:122-143 (blocker). `test_auto_code_skips_alias_that_collides_with_next_id` would pass even with the original naive code, so it would not catch a broken collision loop.
   - Why it is vacuous: the custom-alias INSERT itself consumes an AUTOINCREMENT id. After auto code `current` (id N), claiming alias `enc(N+1)` creates row id N+1 with code `enc(N+1)`. The next auto request gets id N+2 and code `enc(N+2)`, so there is no collision.
   - Fix: claim `enc(decode(current) + 2)`, so the alias row takes id N+1 and the next auto insert gets id N+2, whose code equals the alias.
   - Keep the assertions that the alias still redirects to its own URL and that the auto code differs and redirects correctly.
   - Optionally claim N+2 and N+3 to force two skips.
   - Reproduce before accepting. Mutate the loop to drop the IntegrityError handling and confirm the fixed test fails, or run the fixed test on a fresh DB.

2. main.py:26 and :80 (minor). The reserved check uses `.lower()`, so `DOCS` returns 409. Starlette routes are case-sensitive, so `/DOCS` would not collide with `/docs`.
   - This contradicts the stated "case-sensitive" alias rule and is pinned by the "DOCS" case at tests/test_main.py:86.
   - Fix: compare exactly (`req.alias in RESERVED_ALIASES`) and drop "DOCS" from the parametrized test.

3. main.py:26 (nit). "openapi.json" and "favicon.ico" contain `.`, so ALIAS_RE already rejects them with 400 and they never reach the 409 check. "stats" is reserved for a route that does not exist yet. Drop the two dead entries. Keeping "stats" is defensible for Task 2 (it is not required for Task 1).

4. main.py:90-103 (nit). Exhaustion returns 500 after up to 1000 insert/delete round trips on one connection. It is unreachable in practice and has no test. Acceptable, but add a comment that this is a defensive bound.

5. tests/test_main.py:122-143 (nit). The test re-implements encode/decode locally. That respects the "no private helpers" rule but couples the test to the base62 scheme. Acceptable once finding 1 is fixed, with a comment saying why.

6. agent-runs/01-plan.md and agent-runs/02-implement.md (nit, scope). These are process transcripts outside the task scope. The commit message mentions them, so they are not unrelated changes. Confirm the assignment expects them; otherwise leave them out.

Everything else meets tests/AGENTS.md: public API only via TestClient, unique values via uuid4, success and failure cases covered, status plus body or header asserted, and test names follow the convention.
