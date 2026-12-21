"""Dual-engine RSS status core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.rss_status import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.rss_status as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _store(tmp_path):
    path = tmp_path / "rss-monitor.json"
    path.write_text(json.dumps({
        "subscriptions": [
            {"id": "s1", "space_id": "sp-a", "enabled": True,
             "last_status": "http_error"},
            {"id": "s2", "space_id": "sp-a", "enabled": False,
             "last_status": "ok"},
            {"id": "s3", "space_id": "sp-b", "enabled": True,
             "last_status": "parse_error"},
        ],
        "entries": [
            {"space_id": "sp-a", "title": "old", "published_at": 10,
             "fetched_at": 30},
            {"space_id": "sp-a", "title": "new", "published_at": 20,
             "fetched_at": 1},
            {"space_id": "sp-b", "title": "other", "published_at": 99,
             "fetched_at": 99},
            {"space_id": "sp-a", "title": "tie", "published_at": 20,
             "fetched_at": 5},
        ],
    }), encoding="utf-8")
    return path


def test_list_entries_through_ts_core(ts_core, tmp_path):
    from src.ai import rss_monitor as rss

    rows = rss.list_entries(space_id="sp-a", limit=2, path=_store(tmp_path))
    assert [row["title"] for row in rows] == ["tie", "new"]
    assert rss.list_entries(space_id="sp-a", limit=0,
                            path=_store(tmp_path)) == []
    assert rss.list_entries(space_id="sp-c", path=_store(tmp_path)) == []


def test_status_through_ts_core(ts_core, tmp_path):
    from src.ai import rss_monitor as rss

    out = rss.status(space_id="sp-a", path=_store(tmp_path))
    assert out == {
        "subscriptions": 2,
        "enabled": 1,
        "entries": 3,
        "failing": 1,
        "latest_title": "tie",
        "latest_at": 20,
    }


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.rss_status import RssStatusRefusalError

    with pytest.raises(RssStatusRefusalError):
        ts_core.call("entries", "sp-a",
                     {"space_id": "other-space", "entries": [],
                      "space_code": 0,
                      "limit": {"truthy": True, "value": "1",
                                "error": None}})


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.rss_status as contract
    from src.ai import rss_monitor as rss

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        rss.status(space_id="sp-a", path=_store(tmp_path))
    with pytest.raises(RuntimeError):
        rss.list_entries(space_id="sp-a", path=_store(tmp_path))
