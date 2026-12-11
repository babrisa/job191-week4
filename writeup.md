# Week 4 Writeup — Structuring a Repo for Agents

**Name:** Barış Yıldız
**Agent:** Claude Code (Opus as the driving session; each stage ran as a separate
Claude Code subagent on claude-sonnet with a fresh context)
**Task chosen:** 1 — Custom alias
**Result:** `pytest -q` → 25 passed (3 original + 22 new)

The stage transcripts are in [`agent-runs/`](agent-runs/): plan, implement, review round 1
(REVISE), and review round 2 (ACCEPT).

## 1. What's in `AGENTS.md`, and why it's broadly available
[`AGENTS.md`](AGENTS.md) is 48 lines and covers:
- what the service does, with the API contract
- a file map
- install, test, and run commands
- product boundaries (no auth, ORM, frontend, or new deps)
- a few conventions: parameterized SQL, backward-compatible schema changes in `init_db()`, status-code vocabulary, fixed routes before `/{code}`
- the understand → test → implement → verify → summarize workflow

Every task needs all of this, whatever area it touches. The boundaries and conventions are
also the rules an unfamiliar agent is most likely to break by accident.

## 2. The scoped instruction, and when it loads
[`tests/AGENTS.md`](tests/AGENTS.md) holds test-writing rules:
- public API through `TestClient` only
- success and failure coverage
- independent tests using unique values (the SQLite DB persists between runs, so a fixed code like `"b"` breaks)
- assert behavior, not storage

I moved `test_main.py` into `tests/` so the rule has a directory to scope to, and added
`pytest.ini` (`pythonpath = .`). The rule activates when the agent reads or edits files
under `tests/`. It isn't loaded for every task because a docs change or a route refactor
doesn't need it. Loading it everywhere only spends context and dilutes the rules that do
apply.

## 3. The reusable workflow
[`.claude/skills/implement-feature/SKILL.md`](.claude/skills/implement-feature/SKILL.md) is
an Agent Skill, `$ARGUMENTS` = task. It encodes these seven steps:
1. Read the task and guidance.
2. Inspect the code and tests.
3. State the behavior and affected files before editing.
4. Add failing behavioral tests and confirm they fail for the right reason.
5. Make the smallest implementation.
6. Run `pytest -q`.
7. Give a fixed-format summary with remaining risks.

## 4. How Claude Code discovers each artifact
| Artifact | Discovery |
|---|---|
| `AGENTS.md` | Claude Code reads `CLAUDE.md`, not `AGENTS.md`. The root `CLAUDE.md` is one line, `@AGENTS.md`, which imports it at session start, so other agents that read `AGENTS.md` see the same text. |
| `tests/AGENTS.md` | `tests/CLAUDE.md` contains `@AGENTS.md`. Claude Code loads subdirectory `CLAUDE.md` files lazily, only when it reads files in that directory. |
| Skill | Claude Code scans `.claude/skills/*/SKILL.md`. The `description` lets it auto-select the skill, and `/implement-feature <task>` invokes it explicitly. |

## 5. What planning and review caught
- **Planning** found a latent bug the feature would trigger. Aliases share the `code`
  column with auto codes (`encode(id)`). If someone claims alias `c` and the counter later
  reaches the id that encodes to `c`, the `UPDATE` hits the UNIQUE constraint. That rolls
  back the AUTOINCREMENT too, so every later auto-shorten fails forever. The plan made a
  collision-safe auto path part of the task. It also flagged that aliases like `docs` would
  be unreachable behind FastAPI's built-in routes.
- **Review round 1 returned REVISE.** The regression test for that bug was vacuous: the
  alias row itself consumes id N+1, so claiming `enc(N+1)` never collided, and the test
  passed even against the naive code. I changed it to claim `enc(N+2)` and checked it by
  mutation: with the `IntegrityError` handling removed, the test fails with
  `UNIQUE constraint failed`. The review also caught a case-insensitive reserved-name check
  that contradicted the case-sensitive alias rule. **Round 2 returned ACCEPT**, and the
  reviewer re-ran the mutation check independently.

## 6. What I learned
Repository guidance pays off most when it encodes knowledge the code doesn't show. "Route
order matters" and "the DB persists between test runs" are both invisible from reading
`main.py` once, and both shaped the agent's output. Separating plan, implement, and review
into fresh contexts was the most valuable part. The implementing agent reported a green
suite and moved on. Only a reviewer with no stake in the code asked whether the test could
fail at all. I'll keep "prove the regression test fails without the fix" as a standard
review question, and I'd add it to the skill's step 4.
