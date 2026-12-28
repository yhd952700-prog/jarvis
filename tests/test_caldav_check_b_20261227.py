"""caldav-check-b: plaintext credential, numeric host garbage,
unbounded sync, evil iteration/count, credential shapes.

sync_caldav (gateway path) accepted http://example.com and sent
the password in plaintext while the tool gate required https
except localhost -- two gates, weaker one reachable. Numeric
garbage hosts (999.999.999.999, 1.2.3.4.5) passed as names.
Sync walked 100 calendars x 10000 events with no total bound,
encoded giant event text before the size cap, let a fake
import count (10**9) ride into the result, and let mid-iteration
exceptions echo upstream text. Username variation-selector
shadow spellings and control-char passwords connected.
"""
from __future__ import annotations

import sys
import types

import pytest

from src.common.calendar_value import caldav_url_or_none

S = "sk-" + "SECRETXYZ1234567890abcdef"


def test_http_only_loopback_any_spelling():
    assert caldav_url_or_none("http://example.com/cal") is None
    assert caldav_url_or_none("http://192.168.1.10/cal") is None
    assert caldav_url_or_none("http://10.0.0.5/cal") is None
    assert caldav_url_or_none("http://3232235521/cal") is None
    for url in ("http://localhost:5232/cal", "http://127.0.0.1/cal",
                "http://127.1/cal", "http://2130706433/cal",
                "http://0x7f000001/cal", "http://sub.localhost/cal",
                "http://[::1]/cal",
                # discovery-check-e: embedded-IPv4 loopback
                # spellings classify as loopback, same authority.
                "http://[::ffff:127.0.0.1]/cal",
                "http://[64:ff9b::7f00:1]/cal"):
        assert caldav_url_or_none(url) == url
    assert caldav_url_or_none("https://example.com/cal") \
        == "https://example.com/cal"
    assert caldav_url_or_none("https://192.168.1.10/cal") \
        == "https://192.168.1.10/cal"


def test_numeric_garbage_host_refused():
    assert caldav_url_or_none("https://999.999.999.999/cal") is None
    assert caldav_url_or_none("https://1.2.3.4.5/cal") is None
    assert caldav_url_or_none("https://256.1.1.1/cal") is None
    assert caldav_url_or_none("https://4294967296/cal") is None
    assert caldav_url_or_none("https://8.8.8.8/cal") \
        == "https://8.8.8.8/cal"
    assert caldav_url_or_none("https://192.168.1/cal") \
        == "https://192.168.1/cal"


class _Ev:
    def __init__(self, data):
        self.data = data


class _Cal:
    def __init__(self, events):
        self._events = events

    def events(self):
        return self._events


def _install(monkeypatch, calendars):
    module = types.ModuleType("caldav")

    class DAVClient:
        def __init__(self, **kwargs):
            pass

        def principal(self):
            outer = calendars

            class Principal:
                def calendars(self):
                    return outer

            return Principal()

    module.DAVClient = DAVClient
    monkeypatch.setitem(sys.modules, "caldav", module)


def _store(tmp_path):
    from src.calendar_ledger.calendar_store import CalendarStore

    return CalendarStore(tmp_path / "cal.db")


def test_sync_total_bound_giant_and_fake_count(tmp_path, monkeypatch):
    from src.calendar_ledger.calendar_store import sync_caldav

    store = _store(tmp_path)
    calls = []
    store.import_ics = lambda data, source="x", account_id="": \
        calls.append(len(data)) or 10 ** 9
    _install(monkeypatch, [_Cal([_Ev(b"x")])])
    assert sync_caldav("https://example.com/cal", "u", "p",
                       store=store, account_id="alice") == 0

    calls.clear()
    store.import_ics = lambda data, source="x", account_id="": \
        calls.append(len(data)) or 1
    _install(monkeypatch, [_Cal([_Ev("x" * 6_000_000)])])
    assert sync_caldav("https://example.com/cal", "u", "p",
                       store=store, account_id="alice") == 0
    assert calls == []  # giant text never encoded/imported

    calls.clear()
    _install(monkeypatch,
             [_Cal([_Ev(b"x")] * 6000) for _ in range(3)])
    imported = sync_caldav("https://example.com/cal", "u", "p",
                           store=store, account_id="alice")
    assert imported == len(calls) <= 10000


def test_sync_evil_iteration_neutral(tmp_path, monkeypatch):
    from src.calendar_ledger.calendar_store import sync_caldav

    store = _store(tmp_path)
    store.import_ics = lambda data, source="x", account_id="": 1

    def gen():
        yield _Ev(b"x")
        raise RuntimeError(S)

    _install(monkeypatch, [_Cal(gen())])
    with pytest.raises(ValueError) as exc:
        sync_caldav("https://example.com/cal", "u", "p",
                    store=store, account_id="alice")
    assert S not in str(exc.value)

    def cgen():
        yield _Cal([_Ev(b"x")])
        raise RuntimeError(S)

    _install(monkeypatch, cgen())
    with pytest.raises(ValueError) as exc:
        sync_caldav("https://example.com/cal", "u", "p",
                    store=store, account_id="alice")
    assert S not in str(exc.value)


def test_sync_credential_shapes(tmp_path, monkeypatch):
    from src.calendar_ledger.calendar_store import sync_caldav

    store = _store(tmp_path)
    _install(monkeypatch, [_Cal([])])
    for username, password in (("alice\ufe0f", "p"),
                               ("alice", "p\nInjected: x"),
                               ("alice", "p\ud800")):
        with pytest.raises(ValueError):
            sync_caldav("https://example.com/cal", username, password,
                        store=store, account_id="alice")
    assert sync_caldav("http://127.1/cal", "alice", "p",
                       store=store, account_id="alice") == 0
    with pytest.raises(ValueError):
        sync_caldav("http://example.com/cal", "alice", "p",
                    store=store, account_id="alice")


def test_tool_gate_delegates_same_judgement(monkeypatch):
    from src.ai.tools.oss_tools import caldav_calendar_sync

    assert caldav_calendar_sync(
        "http://example.com/cal", "u", "secretpw")["success"] is False
    assert caldav_calendar_sync(
        "https://999.999.999.999/cal", "u", "p")["success"] is False

    class EvilStr(str):
        def strip(self):
            raise RuntimeError(S)

    out = caldav_calendar_sync(EvilStr("https://example.com/cal"),
                               "u", "p")
    assert out["success"] is False and S not in str(out)
