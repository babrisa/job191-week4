import string
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_shorten_and_redirect():
    r = client.post("/shorten", json={"url": "https://example.com"})
    assert r.status_code == 200
    code = r.json()["code"]
    assert code
    r2 = client.get(f"/{code}", follow_redirects=False)
    assert r2.status_code == 307
    assert r2.headers["location"] == "https://example.com"


def test_rejects_bad_url():
    r = client.post("/shorten", json={"url": "ftp://nope"})
    assert r.status_code == 400


def test_unknown_code_404():
    r = client.get("/does-not-exist", follow_redirects=False)
    assert r.status_code == 404


# --- Task 1: custom alias -------------------------------------------------

def _uid():
    return uuid4().hex[:8]


def test_alias_is_used_as_code():
    alias = f"a{_uid()}"
    r = client.post("/shorten", json={"url": "https://example.com/a", "alias": alias})
    assert r.status_code == 200
    assert r.json() == {"code": alias, "short_url": f"/{alias}"}


def test_alias_redirects_to_url():
    alias = f"a{_uid()}"
    url = f"https://example.com/{_uid()}"
    client.post("/shorten", json={"url": url, "alias": alias})
    r = client.get(f"/{alias}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == url


def test_alias_duplicate_returns_409():
    alias = f"a{_uid()}"
    first = f"https://example.com/{_uid()}"
    assert client.post("/shorten", json={"url": first, "alias": alias}).status_code == 200
    r = client.post("/shorten", json={"url": "https://example.com/other", "alias": alias})
    assert r.status_code == 409
    assert r.json()["detail"]
    r2 = client.get(f"/{alias}", follow_redirects=False)
    assert r2.headers["location"] == first


def test_alias_taken_by_auto_code_returns_409():
    code = client.post("/shorten", json={"url": "https://example.com"}).json()["code"]
    r = client.post("/shorten", json={"url": "https://example.com/x", "alias": code})
    assert r.status_code == 409


@pytest.mark.parametrize("bad", ["", "a b", "a/b", "a?b", "a#b", "caf\u00e9", " abc", "x" * 33])
def test_alias_invalid_returns_400(bad):
    r = client.post("/shorten", json={"url": "https://example.com", "alias": bad})
    assert r.status_code == 400
    assert r.json()["detail"]


def test_alias_max_length_is_accepted():
    alias = "L" + _uid() + "x" * 23  # 32 chars
    assert len(alias) == 32
    r = client.post("/shorten", json={"url": "https://example.com", "alias": alias})
    assert r.status_code == 200
    assert r.json()["code"] == alias


@pytest.mark.parametrize("name", ["shorten", "docs", "redoc", "stats"])
def test_alias_reserved_name_returns_409(name):
    r = client.post("/shorten", json={"url": "https://example.com", "alias": name})
    assert r.status_code == 409
    assert r.json()["detail"]


def test_alias_with_bad_url_returns_400_and_alias_stays_free():
    alias = f"a{_uid()}"
    r = client.post("/shorten", json={"url": "ftp://nope", "alias": alias})
    assert r.status_code == 400
    ok = client.post("/shorten", json={"url": "https://example.com", "alias": alias})
    assert ok.status_code == 200


def test_alias_non_string_returns_422():
    r = client.post("/shorten", json={"url": "https://example.com", "alias": 123})
    assert r.status_code == 422


def test_alias_is_case_sensitive():
    uid = _uid()
    upper, lower = f"Abc{uid}", f"abc{uid}"
    assert client.post("/shorten", json={"url": "https://example.com/up", "alias": upper}).status_code == 200
    assert client.post("/shorten", json={"url": "https://example.com/low", "alias": lower}).status_code == 200
    assert client.get(f"/{upper}", follow_redirects=False).headers["location"] == "https://example.com/up"
    assert client.get(f"/{lower}", follow_redirects=False).headers["location"] == "https://example.com/low"


def test_no_alias_still_autogenerates():
    omitted = client.post("/shorten", json={"url": "https://example.com"})
    null = client.post("/shorten", json={"url": "https://example.com", "alias": None})
    assert omitted.status_code == 200 and null.status_code == 200
    assert omitted.json()["code"] != null.json()["code"]


def test_auto_code_skips_alias_that_collides_with_next_id():
    alphabet = string.ascii_letters + string.digits

    def decode(code):
        n = 0
        for ch in code:
            n = n * 62 + alphabet.index(ch)
        return n

    def enc(n):
        out = ""
        while n:
            n, r = divmod(n, 62)
            out = alphabet[r] + out
        return out or alphabet[0]

    # Base62 is re-implemented here on purpose: tests may not import private helpers.
    # The alias row itself consumes id N+1, so the next *auto* row gets id N+2;
    # claiming enc(N+2) as an alias forces a real collision on that next auto code.
    current = client.post("/shorten", json={"url": "https://example.com/c0"}).json()["code"]
    next_code = enc(decode(current) + 2)
    claim = client.post("/shorten", json={"url": "https://example.com/mine", "alias": next_code})
    assert claim.status_code == 200
    auto = client.post("/shorten", json={"url": "https://example.com/auto"})
    assert auto.status_code == 200
    assert auto.json()["code"] != next_code
    assert client.get(f"/{next_code}", follow_redirects=False).headers["location"] == "https://example.com/mine"
    assert client.get(f"/{auto.json()['code']}", follow_redirects=False).headers["location"] == "https://example.com/auto"
    # auto-shortening keeps working afterwards
    assert client.post("/shorten", json={"url": "https://example.com/again"}).status_code == 200
