---
name: implement-feature
description: Implement one task from docs/TASKS.md in this link-shortener repo, test-first. Use when asked to implement, build, or add a feature/task from the backlog.
argument-hint: "<task number or name from docs/TASKS.md>"
---

# Implement a feature (test-first)

Task to implement: **$ARGUMENTS**

Follow these steps in order. Do not skip a step, and do not start editing
before step 3 is written out.

1. **Read the task and the guidance.**
   - Find the task in `docs/TASKS.md`.
   - Re-read `AGENTS.md` (boundaries, conventions) and `tests/AGENTS.md`
     (test rules).

2. **Inspect the related code and tests.**
   - Read `main.py` end to end and `tests/test_main.py`.
   - Note the routes, the `links` table schema, and any route-order issues.

3. **State the expected behavior and affected files** before editing:
   - Each request/response you will support, with status codes.
   - Each failure/edge case and its status code.
   - The files you will touch (normally only `main.py` and `tests/test_main.py`).

4. **Add a failing behavioral test.**
   - Add tests to `tests/test_main.py` covering the success path and at least
     one failure/edge case, following `tests/AGENTS.md`.
   - Run `pytest -q` and confirm the new tests fail for the expected reason
     (not an import or syntax error).
   - For a regression test, make sure it would fail against the buggy code
     path it is named for, not just against a missing feature.

5. **Implement the smallest change that satisfies the task.**
   - Edit `main.py` only as much as needed. Keep schema changes in `init_db()`
     and backward compatible with an existing `links.db`.
   - No new dependencies, no unrelated refactors.

6. **Run `pytest -q`.** All original and new tests must pass. If something
   fails, fix the code (not the test) unless the test itself is wrong, and
   say so.

7. **Summarize** in this format:
   ```
   ## Summary
   - Task: ...
   - Files changed: ...
   - Behavior added: ...
   - Tests added: ...
   - pytest: N passed
   - Remaining risks: ...
   ```
