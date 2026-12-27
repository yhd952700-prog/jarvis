"""Cookie-check guards: storage_state shape + cookie redaction forms.

Before: garbage storage_state counted string chars/dict keys as
cookies/origins and reported saved, non-dict/int cookies crashed
AFTER the file was written, load accepted garbage cookie shapes
(str/int/container name) into Playwright, and redaction leaked
cookie pairs in space/plural/set_cookie/cookie=...;second forms.
"""
from __future__ import annotations


import pytest

from src.ai.tools.browser_tools import BrowserError, BrowserSession
from src.common.redaction import redact_text

SECRET = "SECRETVALUE12345"


class _Ctx:
    def __init__(self, state):
        self._s = state

    def storage_state(self):
        return self._s


def _session(tmp_path, state):
    p = tmp_path / "s.bin"
    bs = BrowserSession(storage_state_path=str(p))
    bs._context = _Ctx(state)
    return bs, p


GOOD = {"cookies": [{"name": "sid", "value": SECRET, "domain": "x.test",
                     "path": "/", "expires": 1893456000.0,
                     "httpOnly": True, "secure": True,
                     "sameSite": "Lax"}],
        "origins": [{"origin": "https://x.test",
                     "localStorage": [{"name": "k", "value": "v"}]}]}


def test_good_state_roundtrip_counts(tmp_path):
    bs, _p = _session(tmp_path, GOOD)
    assert bs.save_storage_state() == {"saved": True, "cookies": 1,
                                       "origins": 1}
    loaded = bs._load_storage_state()
    assert loaded["cookies"][0]["name"] == "sid"
    assert loaded["origins"][0]["origin"] == "https://x.test"


@pytest.mark.parametrize("state", [
    {"cookies": "abc", "origins": {"x": 1}},
    ["notdict"],
    {"cookies": 123, "origins": None},
    {"cookies": [{"name": {"api_key": SECRET}}], "origins": []},
    {"cookies": [{"name": "a", "value": 123}], "origins": []},
    {"cookies": [{"name": "a", "value": "v", "expires": True}],
     "origins": []},
    {"cookies": [], "origins": [{"origin": 123}]},
    {"cookies": [], "origins": [{"origin": "https://x",
                                 "localStorage": "abc"}]},
])
def test_garbage_state_refused_before_write(tmp_path, state):
    bs, p = _session(tmp_path, state)
    with pytest.raises(BrowserError):
        bs.save_storage_state()
    assert not p.exists()


def test_garbage_wrapped_state_refused_on_load(tmp_path):
    # Hand-wrap a garbage shape; load must judge, not hand to Playwright.
    import json

    from src.ai.tools.browser_tools import SESSION_STATE_PURPOSE
    from src.security.encryption import wrap_machine_bound

    p = tmp_path / "s.bin"
    p.write_bytes(wrap_machine_bound(
        json.dumps({"cookies": "abc", "origins": []}).encode(),
        purpose=SESSION_STATE_PURPOSE))
    bs = BrowserSession(storage_state_path=str(p))
    with pytest.raises(BrowserError):
        bs._load_storage_state()


@pytest.mark.parametrize("text", [
    f"Cookie: a={SECRET}; b={SECRET}",
    f"Cookie a={SECRET}; b={SECRET}",
    f"cookies: a={SECRET}; b={SECRET}",
    f"set_cookie=a={SECRET}; b={SECRET}",
    f"cookie=a={SECRET}; session={SECRET}",
    f"Set-Cookie a={SECRET}; Path=/",
])
def test_cookie_forms_redacted(text):
    assert SECRET not in redact_text(text)


def test_cookie_count_json_not_eaten():
    out = redact_text('{"cookies": 3, "origins": 1}')
    assert "3" in out and "origins" in out
