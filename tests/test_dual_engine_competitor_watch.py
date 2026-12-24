"""Competitor-watch judgement sole authority is the
TS core (dual272 A): src/data_ops/competitor_watch.py
judges through
sidecar/src/competitor-watch-judgement.ts via the
resident test transport injected in conftest; only
typed facts cross IPC (space/name/url/snapshot text
and lines stay local) and a core outage fails
closed."""
from __future__ import annotations

import json

import pytest

import src.dual_engine.competitor_watch_judgement as contract
from src.data_ops.competitor_watch import (
    WatchError,
    add_watch,
    delete_watch,
    list_watches,
    record_snapshot,
    validate_watch_url,
)


def test_url_gates_in_legacy_order():
    assert validate_watch_url(
        " https://example.com/pricing ") == \
        "https://example.com/pricing"
    for url, message in [
        ("http://example.com", "公开 https"),
        ("https://user:pw@example.com", "不得带凭据"),
        ("https://localhost/x", "本机/内网"),
        ("https://127.0.0.1/x", "私网/元数据"),
        ("https://www.amazon.com/x", "电商平台不自动监控"),
        ("", "公开 https"),
        (None, "公开 https"),
    ]:
        with pytest.raises(WatchError, match=message):
            validate_watch_url(url)


def test_add_list_snapshot_delete_roundtrip(tmp_path):
    path = tmp_path / "watch.json"
    watch = add_watch(space_id="s1", name=" Rival ",
                      url="https://example.com/a", path=path)
    assert watch["name"] == "Rival"
    assert watch["space_id"] == "s1"
    add_watch(space_id="s2", name="Other",
              url="https://example.org/b", path=path)
    listed = list_watches(space_id="s1", path=path)
    assert [row["id"] for row in listed] == [watch["id"]]
    assert listed[0]["has_snapshot"] is False
    first = record_snapshot(watch["id"], space_id="s1",
                            text="alpha\nbeta\n", path=path)
    assert first["changed"] is True
    assert first["first"] is True
    assert first["added_lines"] == ["alpha", "beta"]
    again = record_snapshot(watch["id"], space_id="s1",
                            text="beta\ngamma", path=path)
    assert again["changed"] is True
    assert again["first"] is False
    assert again["added_lines"] == ["gamma"]
    assert again["removed_lines"] == ["alpha"]
    same = record_snapshot(watch["id"], space_id="s1",
                           text="beta\ngamma", path=path)
    assert same["changed"] is False
    assert same["added_lines"] == []
    assert same["removed_lines"] == []
    with pytest.raises(WatchError, match="不存在"):
        record_snapshot(watch["id"], space_id="s2",
                        text="x", path=path)
    delete_watch(watch["id"], space_id="s1", path=path)
    assert list_watches(space_id="s1", path=path) == []


def test_space_name_and_size_refusals(tmp_path):
    path = tmp_path / "watch.json"
    with pytest.raises(WatchError, match="space_id"):
        add_watch(space_id=" ", name="x",
                  url="https://example.com", path=path)
    with pytest.raises(WatchError, match="名称不能为空"):
        add_watch(space_id="s1", name=" ",
                  url="https://example.com", path=path)
    watch = add_watch(space_id="s1", name="x",
                      url="https://example.com", path=path)
    with pytest.raises(WatchError, match="超过上限"):
        record_snapshot(watch["id"], space_id="s1",
                        text="x" * 200_001, path=path)


def test_cap_refusal(tmp_path):
    path = tmp_path / "watch.json"
    rows = [{"id": f"cw_{i}", "space_id": "s1", "name": "n",
             "url": "https://example.com", "snapshot_hash": None,
             "snapshot_lines": [], "created_at": 0.0,
             "last_checked_at": None} for i in range(100)]
    path.write_text(json.dumps({"watches": rows}),
                    encoding="utf-8")
    with pytest.raises(WatchError, match="已达上限"):
        add_watch(space_id="s1", name="x",
                  url="https://example.com", path=path)


def test_contract_and_fail_closed(monkeypatch):
    assert frozenset({"competitor_watch"}) == contract.METHODS
    req = contract.build_request(
        "competitor_watch", "s1", {})
    assert req["method"] == "competitor_watch"
    with pytest.raises(contract.CompetitorWatchContractError):
        contract.build_request("nope", "s1", {})

    def down(_request):
        raise RuntimeError("core down")

    client = contract.CompetitorWatchClient(down)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(contract.SidecarUnavailableError):
        validate_watch_url("https://example.com")
