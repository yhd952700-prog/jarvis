"""rss-check 20261227 guards: subscription residual shapes.

Write face, ledger read face, fetch-result shape and feed
text/link shapes fail closed; garbage never stringifies into
the ledger, a response, or a notification. Probes ran in temp
dirs only; fake secrets throughout.
"""
from __future__ import annotations

import json

import pytest

from src.ai import rss_monitor as rss

FEED = (b"<rss version='2.0'><channel><item><title>t</title>"
        b"<link>https://e.com/1</link></item></channel></rss>")


def _store(tmp_path, subs=None, entries=None, seen=None):
    store = tmp_path / "rss.json"
    store.write_text(json.dumps({
        "subscriptions": subs if subs is not None else [{
            "id": "a", "space_id": "s1", "name": "n",
            "url": "https://e.com/f", "enabled": True,
            "interval_seconds": 3600}],
        "entries": entries or [], "seen_keys": seen or []}))
    return store


def test_write_face_exact_shapes(tmp_path):
    store = tmp_path / "rss.json"
    base = dict(space_id="s1", name="n",
                url="https://example.com/f.xml", path=store)
    for kw in ({"enabled": "false"}, {"enabled": 2},
               {"name": {"api_key": "SECRET"}},
               {"name": "x" * 100000},
               {"space_id": {"api_key": "SECRET"}},
               {"space_id": "s" * 100000},
               {"interval_seconds": "3600"},
               {"interval_seconds": True},
               {"url": {"api_key": "SECRET"}}):
        with pytest.raises(rss.RssError):
            rss.add_subscription(**{**base, **kw})
    assert not store.exists() or \
        "SECRET" not in store.read_text()
    sub = rss.add_subscription(**base, enabled=False)
    assert sub["enabled"] is False
    with pytest.raises(rss.RssError):
        rss.update_subscription(sub["id"], space_id="s1",
                                enabled="false", path=store)
    with pytest.raises(rss.RssError):
        rss.update_subscription({"api_key": "SECRET"},
                                space_id="s1", enabled=True,
                                path=store)


def test_evil_str_url_hook_never_runs():
    class Evil(str):
        def __str__(self):
            raise RuntimeError("SECRET hook")

        def strip(self):
            raise RuntimeError("SECRET hook")

    with pytest.raises(rss.RssError):
        rss.validate_feed_url(Evil("https://example.com/f"))
    with pytest.raises(rss.RssError):
        rss.validate_feed_url("https://example.com/f\u202eevil")
    with pytest.raises(rss.RssError):
        rss.validate_feed_url("https://example.com\\f")


def test_ledger_strict_and_clean(tmp_path):
    store = tmp_path / "rss.json"
    store.write_text(
        '{"subscriptions":[{"id":"a","space_id":"s1"}],'
        '"subscriptions":[],"entries":[],"seen_keys":[]}')
    with pytest.raises(rss.RssError):
        rss.list_subscriptions(space_id="s1", path=store)
    store.write_text(
        '{"subscriptions":[],"entries":[{"id":"e","space_id":"s1",'
        '"title":"t","fetched_at":NaN}],"seen_keys":[]}')
    with pytest.raises(rss.RssError):
        rss.list_entries(space_id="s1", path=store)
    store = _store(
        tmp_path,
        subs=[{"id": "a", "space_id": "s1", "name": "n",
               "url": "https://e.com/f", "enabled": True,
               "api_key": "SECRET"}],
        entries=[{"id": "e", "space_id": "s1",
                  "title": {"api_key": "SECRET"},
                  "fetched_at": 1.0, "token": "SECRET"}])
    raw = json.loads(store.read_text())
    raw["api_key"] = "SECRET"
    store.write_text(json.dumps(raw))
    rows = rss.list_subscriptions(space_id="s1", path=store)
    assert "SECRET" not in json.dumps(rows)
    entries = rss.list_entries(space_id="s1", path=store)
    assert "SECRET" not in json.dumps(entries)
    assert "SECRET" not in json.dumps(
        rss.status(space_id="s1", path=store))


def test_fetch_result_garbage_never_crashes_or_stores(tmp_path):
    store = _store(tmp_path)

    def mk(**kw):
        def fetch(url, **_kw):
            result = rss.FetchResult(status=304, headers={})
            for key, value in kw.items():
                setattr(result, key, value)
            return result
        return fetch

    out = rss.fetch_subscription(
        "a", space_id="s1", path=store,
        fetcher=mk(headers={"etag": {"api_key": "SECRET"}}))
    assert out["status"] == "not_modified"
    ledger = json.loads(store.read_text())
    assert "SECRET" not in json.dumps(ledger)
    for fetcher in (mk(headers=["etag"]), mk(status="200"),
                    mk(status=True), mk(truncated="false"),
                    lambda url, **kw: None):
        out = rss.fetch_subscription("a", space_id="s1",
                                     path=store, fetcher=fetcher)
        assert out["status"] in rss.FAILURE_STATUSES
    assert "SECRET" not in store.read_text()


def test_feed_text_link_and_body_shapes():
    assert rss._clean_validator({"api_key": "SECRET"}) is None
    assert rss._clean_link("https://e.com/a\r\nInjected: x",
                           None) == ""
    assert rss._clean_link("https://e.com/\u202eevil", None) == ""
    assert "\u202e" not in rss._plain_text("hi\u202eevil")
    with pytest.raises(rss.RssError):
        rss.parse_feed("<rss/>")  # type: ignore[arg-type]
    with pytest.raises(rss.RssError):
        rss.parse_feed(b"x" * (rss._MAX_BODY_BYTES + 1))


def test_poll_future_and_api_strict(tmp_path):
    store = _store(tmp_path, subs=[{
        "id": "a", "space_id": "s1", "name": "n",
        "url": "https://e.com/f", "enabled": True,
        "interval_seconds": 300, "last_fetch_at": 99999999999,
        "consecutive_failures": -5}])

    def fetch(url, **kw):
        return rss.FetchResult(status=304, headers={})

    report = rss.poll_due(path=store, fetcher=fetch,
                          now=1700000000.0)
    assert report["polled"] == 1
    from src.gateway.rss_api import SubscriptionCreate

    for payload in ({"enabled": "yes"}, {"enabled": 1},
                    {"interval_seconds": 3600.0}):
        with pytest.raises(Exception):
            SubscriptionCreate(
                space_id="s", name="n",
                url="https://e.com/f", **payload)
