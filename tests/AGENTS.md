# AGENTS.md — tests/

These rules apply only when you read or change files in `tests/`.

- **Public API only.** Drive the app through `TestClient(app)` HTTP calls.
  Don't import or call private helpers (`get_db`, `encode`) or query
  `links.db` directly from a test.
- **Success and failure.** Every feature gets at least one happy-path test
  and at least one failure or edge-case test (bad input, unknown code,
  conflict, expired, ...). Assert the status code *and* the relevant body
  or header.
- **Independent tests.** Each test creates the data it needs. Never depend
  on test order, on a code created by another test, or on a fixed code like
  `"b"` (the DB persists between runs, so ids keep growing). Use unique
  values (e.g. `uuid4().hex[:8]`) for aliases and URLs.
- **Behavior, not implementation.** Assert what a client sees, not how it is
  stored. Redirect checks use `follow_redirects=False` and the `location`
  header.
- **Names describe behavior**: `test_<feature>_<expected_outcome>`.
- Run `pytest -q` from the repo root; tests import the app with `from main import app`.
