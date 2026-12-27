"""web-check guards: preview web shapes fail-closed (2026-12-26)."""

import pytest

from src.ai.preview_server import (
    PreviewServerManager,
    _has_parent_segment,
    _idle_seconds,
    _self_check,
)


@pytest.fixture()
def site(tmp_path):
    (tmp_path / "index.html").write_text("<title>T</title>hi", encoding="utf-8")
    return tmp_path


def test_root_entry_garbage_rejected_without_repr(site):
    m = PreviewServerManager()
    for kw in (
        dict(root=["SECRET"]),
        dict(root=b"/tmp"),
        dict(root="\ud800"),
        dict(root=str(site), entry=["SECRET"]),
        dict(root=str(site), entry="\ud800.html"),
        dict(root=str(site), entry="a\x00.html"),
    ):
        result = m.start(**kw)
        assert result["success"] is False
        assert "SECRET" not in str(result)
        assert m.active() == []
    assert _has_parent_segment([".."]) is True
    assert _has_parent_segment("a/../b") is True
    assert _has_parent_segment("index.html") is False


def test_idle_garbage_rejected_before_server_leak(site, monkeypatch):
    m = PreviewServerManager()
    for bad in ("x", ["x"], True, float("nan"), float("inf"), 10**18):
        result = m.start(str(site), idle_seconds=bad)
        assert result["success"] is False, bad
        assert m.active() == []
    monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "inf")
    assert _idle_seconds() == 600.0
    monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "nan")
    assert _idle_seconds() == 600.0
    monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "0")
    assert _idle_seconds() == 0.0
    # explicit disable still works
    result = m.start(str(site), idle_seconds=0)
    assert result["success"] is True
    assert m.stop(result["preview_id"]) == [result["preview_id"]]


def test_self_check_only_local_http(site):
    for bad in (
        "file:///etc/hostname",
        "https://example.com/",
        "http://user:pass@127.0.0.1:9/",
        "http://127.0.0.1:99999/",
        ["http://127.0.0.1/"],
        "http://127.0.0.1/\ud800",
    ):
        result = _self_check(bad)
        assert result["reachable"] is False, bad
        assert "SECRET" not in str(result)
    result = _self_check("http://127.0.0.1:9/", timeout=float("nan"))
    assert result["reachable"] is False
    m = PreviewServerManager()
    started = m.start(str(site))
    try:
        assert started["success"] is True
        check = _self_check(started["entry_url"])
        assert check["reachable"] is True and check["title"] == "T"
    finally:
        m.stop(None)


def test_stop_and_files_garbage(site):
    m = PreviewServerManager()
    assert m.stop(["SECRET"]) == []
    assert m.stop({"token": "SECRET"}) == []
    assert m.stop(123) == []
    assert m._html_files(str(site), limit="x") == ["index.html"]
    assert m._html_files(str(site), limit=-1) == ["index.html"]
    assert m._html_files(["SECRET"]) == []
    assert m._html_files(str(site), limit=0) == ["index.html"]


def test_active_and_watchdog_tampered_records(site):
    m = PreviewServerManager()
    started = m.start(str(site))
    assert started["success"] is True
    record = m._servers[started["preview_id"]]
    record["port"] = ["SECRET"]
    record["root"] = {"token": "SECRET"}
    record["last_access"] = "x"
    assert m.active() == []
    assert "SECRET" not in str(m.active())
    delay = m._watchdog_delay_ms()
    assert 0 <= delay <= 60_000
    m._watchdog_tick()  # garbage last_access reads expired, stops it
    assert started["preview_id"] not in m._servers


def test_reason_container_not_logged_repr(site, caplog):
    m = PreviewServerManager()
    started = m.start(str(site))
    assert started["success"] is True
    with caplog.at_level("INFO"):
        stopped = m.stop(None, reason={"token": "SECRET"})
    assert stopped == [started["preview_id"]]
    assert "SECRET" not in caplog.text
