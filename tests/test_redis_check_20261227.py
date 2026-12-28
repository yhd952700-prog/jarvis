"""redis-check guards: exact/secret/bounded redis residual shapes."""
import json

import pytest

from src.distribution.coordination import (
    CoordinationUnavailableError, FencingToken, RedisLease)
from src.performance.cache import RedisCacheTier, _redact_url

SECRET = "sk-1234567890abcdefghijklmnopqrstuv"


class Fake:
    def __init__(self, **kw):
        self.kw = kw
        self.calls = []

    def ping(self):
        value = self.kw.get("ping", True)
        if isinstance(value, Exception):
            raise value
        return value

    def eval(self, *args):
        value = self.kw.get("eval")
        if isinstance(value, Exception):
            raise value
        return value

    def get(self, key):
        value = self.kw.get("get", {})
        if isinstance(value, Exception):
            raise value
        return value.get(key) if isinstance(value, dict) else value

    def pttl(self, key):
        return self.kw.get("pttl", 1000)

    def incr(self, key):
        value = self.kw.get("incr", 1)
        if isinstance(value, Exception):
            raise value
        return value

    def scan_iter(self, match=None, count=None):
        self.calls.append(("scan", match))
        return iter(self.kw.get("scan", []))

    def keys(self, pattern):
        self.calls.append(("keys", pattern))
        return self.kw.get("keys", [])

    def delete(self, *keys):
        self.calls.append(("delete", keys))
        return len(keys)

    def set(self, key, value):
        self.calls.append(("set", key, value))

    def setex(self, key, ttl, value):
        self.calls.append(("setex", key, ttl, value))


def lease(fake, url="redis://user:pass123@localhost:6379/0"):
    return RedisLease(name="n", url=url, client=fake,
                      prefix="jarvis:lease:")


def test_connect_and_command_errors_never_echo_url_or_secret():
    with pytest.raises(CoordinationUnavailableError) as caught:
        lease(Fake(ping=RuntimeError(SECRET))).connect()
    assert SECRET not in str(caught.value)
    assert "pass123" not in str(caught.value)
    # "false" ping is not a connection.
    with pytest.raises(CoordinationUnavailableError):
        lease(Fake(ping="false")).connect()
    with pytest.raises(CoordinationUnavailableError) as caught:
        lease(Fake(eval=RuntimeError(SECRET))).validate("o", 1)
    assert SECRET not in str(caught.value)
    # Garbage / non-redis urls refuse at construction, neutrally.
    for bad in (SECRET, "file:///etc/passwd", "redis://", "redis://h o"):
        with pytest.raises(ValueError) as caught:
            lease(Fake(), url=bad)
        assert SECRET not in str(caught.value)


def test_lua_reply_shapes_are_exact_and_fail_closed():
    assert lease(Fake(eval=[1, "7", "acquired"])).acquire("o") == (
        True, FencingToken(7))
    for garbage in (["x"], "1|999", [1, "-5", "acquired"],
                    [1, str(10 ** 30), "acquired"],
                    [1, "5", "whatever"], [True, "5", "acquired"],
                    [1, "5"], None):
        with pytest.raises(CoordinationUnavailableError):
            lease(Fake(eval=garbage)).acquire("o")
    assert lease(Fake(eval=[0, "", ""])).acquire("o") == (False, None)
    for garbage in (True, "1", ["x"], 2, None):
        with pytest.raises(CoordinationUnavailableError):
            lease(Fake(eval=garbage)).validate("o", 1)
    assert lease(Fake(eval=1)).validate("o", 1) is True
    assert lease(Fake(eval=0)).validate("o", 1) is False
    with pytest.raises(CoordinationUnavailableError):
        lease(Fake(eval="x")).consume("e", 1, "c")
    with pytest.raises(Exception) as caught:
        lease(Fake()).consume(SECRET, "garbage", "c")
    assert SECRET not in str(caught.value)


def test_current_stored_shapes_never_crash_or_ride():
    base = {"jarvis:lease:n": b"holder|5|2",
            "jarvis:lease:n:epoch": b"3",
            "jarvis:lease:n:caps": b'["a"]'}
    view = lease(Fake(get=dict(base))).current()
    assert (view.holder, int(view.token), view.epoch, view.era) == (
        "holder", 5, 3, 2)
    assert view.granted_capabilities == ("a",)
    cases = []
    for key, value in (
            ("jarvis:lease:n:epoch", b"garbage"),
            ("jarvis:lease:n", b"holder|5|eraX"),
            ("jarvis:lease:n:caps", b'"abc"'),
            ("jarvis:lease:n:caps", json.dumps([SECRET]).encode()),
            ("jarvis:lease:n:caps", b'{"a":1}'),
            ("jarvis:lease:n:caps", b'[["a"]]'),
            ("jarvis:lease:n", (SECRET + "|5|2").encode()),
            ("jarvis:lease:n", "holder\u202e|5|".encode()),
            ("jarvis:lease:n", 123),
            ("jarvis:lease:n", b"|5|"),
            ("jarvis:lease:n", b"holder|0|")):
        row = dict(base)
        row[key] = value
        cases.append(row)
    for row in cases:
        view = lease(Fake(get=row)).current()
        assert SECRET not in repr(view)
        assert view.state == "free" or view.granted_capabilities == ()
    for pttl in ("x", 10 ** 18, True):
        view = lease(Fake(get=dict(base), pttl=pttl)).current()
        assert view.expires_at is None
    with pytest.raises(CoordinationUnavailableError):
        lease(Fake(get={"jarvis:lease:n:epoch": b"x"})).current_epoch()
    for garbage in (-3, "x", True, 10 ** 30):
        with pytest.raises(CoordinationUnavailableError):
            lease(Fake(incr=garbage)).force_new_era()


def test_count_live_pattern_is_literal_and_scan_bounded():
    fake = Fake(scan=[b"jarvis:lease:a", b"jarvis:lease:b:caps",
                      123, b"other:c"],
                get={b"jarvis:lease:a": b"x", 123: b"x",
                     b"other:c": b"x"})
    assert lease(fake).count_live(prefix="*") == 0
    assert fake.calls[0][1] == "jarvis:lease:\\**"
    with pytest.raises(CoordinationUnavailableError):
        lease(Fake()).count_live(prefix=["x"])

    class ScanFake(Fake):
        def scan_iter(self, match=None, count=None):
            return (f"jarvis:lease:{i}".encode()
                    for i in range(200000))

        def get(self, key):
            return b"x"

    with pytest.raises(CoordinationUnavailableError):
        lease(ScanFake()).count_live()


def test_cache_tier_url_redact_put_and_glob_shapes():
    assert SECRET not in _redact_url(
        f"redis://{SECRET}:pass@host:6379/0?password={SECRET}")
    assert SECRET not in _redact_url(SECRET)
    assert _redact_url("redis://user:pass@host:6379/0") == \
        "redis://***@host:6379/0"
    for bad in (SECRET, "file:///etc/passwd", "redis://"):
        with pytest.raises(ValueError):
            RedisCacheTier(url=bad, client=Fake())
    deep = {}
    cursor = deep
    for _ in range(10000):
        cursor["a"] = {}
        cursor = cursor["a"]
    with pytest.raises(ValueError):
        RedisCacheTier(client=Fake()).put("k", deep)

    class EvilDict(dict):
        def items(self):
            return [("x", SECRET)]

    fake = Fake()
    with pytest.raises(ValueError):
        RedisCacheTier(client=fake).put("k", EvilDict(a=1))
    assert fake.calls == []
    # Glob characters in the prefix are literal for clear/stats:
    # stats counts only literal-prefix keys, clear deletes only those.
    fake = Fake(keys=[b"other:1", b"jarvis:*literal", b"jarvis:other"])
    tier = RedisCacheTier(client=fake, prefix="jarvis:*")
    assert tier.stats_snapshot().current_size == 1
    tier.clear()
    assert fake.calls[-1] == ("delete", (b"jarvis:*literal",))
    assert fake.calls[0][1] == "jarvis:\\**"
