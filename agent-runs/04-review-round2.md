# Stage 3 — Review, round 2 (read-only Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are a code reviewer for the repository job191-week4 (a FastAPI link shortener). Do NOT edit any files. You may run read-only commands, including `git -C job191-week4 log --oneline`, `git show`, `git diff`, and `.venv/bin/pytest -q` from that directory.

A previous review (agent-runs/03-review-round1.md) returned REVISE for the Task 1 "Custom alias" change. The latest commit (HEAD) addresses those findings. Review the full feature as it stands now (diff from the commit "Add agent-readiness layer..." to HEAD, excluding agent-runs/), judged against AGENTS.md, tests/AGENTS.md and docs/TASKS.md. Check specifically whether each round-1 finding is resolved, and whether the regression test now genuinely exercises the collision path.

Return exactly this format:
VERDICT: ACCEPT or REVISE
Then a short explanation, then a numbered list of any remaining findings (file:line, severity blocker/minor/nit, recommended fix), or "No blocking findings."
```

## Agent output (verbatim)

VERDICT: ACCEPT

All round-1 findings are resolved, and the regression test now genuinely exercises the collision path. `pytest -q` gives 25 passed. Round 1 counted 26, but the "DOCS" case was removed from the reserved-name parametrization, which accounts for the difference.

Round-1 finding status:
1. Vacuous collision test (blocker): fixed.
   - tests/test_main.py `test_auto_code_skips_alias_that_collides_with_next_id` now claims `enc(decode(current)+2)`. The alias row takes id N+1, so the next auto row gets id N+2 and its code equals the alias.
   - I checked this by mutation in the scratchpad. I copied main.py and the tests, reverted the auto-code loop to the original naive insert-then-update, and ran the suite. Only this test failed (1 failed, 24 passed). The unmutated tree passes, so the test catches the bug it is named for.
   - The reason for the local base62 re-implementation is now commented.
2. Reserved check used `.lower()` (minor): fixed.
   - main.py:84 now does an exact `req.alias in RESERVED_ALIASES`. The "DOCS" parametrized case is gone, and the comment says the check is case-sensitive like routes.
   - This matches the AGENTS.md "case-sensitive" rule and `test_alias_is_case_sensitive`.
3. Dead reserved entries `openapi.json` and `favicon.ico` (nit): fixed. The set is now `{"shorten", "docs", "redoc", "stats"}`. Keeping "stats" is reasonable for Task 2.
4. Exhaustion bound (nit): addressed with the `MAX_AUTO_ATTEMPTS` constant and a comment saying it is a defensive bound.
5. Local encode/decode in the test (nit): addressed by the explanatory comment.
6. agent-runs transcripts (nit): out of scope for this review and harmless.

Compliance with AGENTS.md, tests/AGENTS.md and docs/TASKS.md:
- Task 1 behavior is correct: an available alias is used as the code and a taken alias returns 409. A 400 is returned for an invalid alias or URL, and a 422 for a non-string alias.
- SQL is parameterized, there are no new dependencies, and the change stays in main.py.
- Tests use only the public API through `TestClient`, with uuid-based unique values and no fixed-code dependence.
- There are happy-path and failure tests, and they assert both status and body or header.
- Names follow `test_<feature>_<outcome>`.

No blocking findings.

Remaining nits, none blocking:
1. README.md "Files" section (nit): it lists `test_main.py`, but the file is at `tests/test_main.py`. This predates the feature, so it is optional to fix.
2. tests/test_main.py collision test (nit): it assumes no concurrent writers between the first POST and the alias claim. That is fine for a single-process TestClient run.
