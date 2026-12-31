"""技术组薄切片：日志分析 / API 调试 / 数据库只读守卫。

负测重点：跨 Space 日志不混入、SSRF（私网/元数据/重绑定）拒绝、
外发无审批拒绝、写语句拒绝、跨 Space 数据库路径拒绝。
"""
import sqlite3

import httpx
import pytest

from src.tech_ops import api_debug, db_guard, log_analysis


# ---- 日志分析 ----
def test_log_clusters_normalize_and_count():
    lines = [
        "2026-12-21T01:00:00 ERROR worker failed id=123 took 45ms",
        "2026-12-21T01:01:00 ERROR worker failed id=987 took 12ms",
        "2026-12-21T01:02:00 INFO worker ok",
        '{"level":"ERROR","message":"db timeout after 3000ms","space_id":"sp-a"}',
        '{"level":"ERROR","message":"db timeout after 5000ms","space_id":"sp-a"}',
    ]
    out = log_analysis.analyze("sp-a", lines)
    assert out["total"] == 5
    assert out["levels"]["ERROR"] == 4
    top = out["clusters"][0]
    assert top["count"] == 2
    sigs = {c["signature"] for c in out["clusters"]}
    assert any("worker failed" in s for s in sigs)
    assert any("db timeout" in s for s in sigs)
    assert out["error_rate"] == pytest.approx(0.8)


def test_log_cross_space_records_dropped():
    lines = [
        '{"level":"ERROR","message":"mine boom","space_id":"sp-a"}',
        '{"level":"ERROR","message":"theirs boom","space_id":"sp-b"}',
    ]
    out = log_analysis.analyze("sp-a", lines)
    assert out["total"] == 1
    assert out["dropped_cross_space"] == 1
    assert "theirs" not in str(out["clusters"])


def test_log_requires_space_and_caps_input():
    with pytest.raises(log_analysis.LogAnalysisError):
        log_analysis.analyze("", ["ERROR x"])
    out = log_analysis.analyze("sp-a", ["INFO hi"] * 6000)
    assert out["truncated"] is True
    assert out["total"] <= log_analysis.MAX_LINES


def test_log_sample_redacted():
    out = log_analysis.analyze(
        "sp-a", ["ERROR auth failed token=" + "sk" + "-" + "secret" + "value123456"])
    assert "secret" + "value123456" not in str(out)


# ---- API 调试 ----
def _transport(handler):
    return httpx.MockTransport(handler)


def test_api_loopback_execute_and_assertions():
    def handler(request):
        return httpx.Response(200, json={"ok": True, "n": 3})

    out = api_debug.execute(
        "sp-a",
        {"method": "GET", "url": "http://127.0.0.1:8765/health"},
        expect={"status": 200, "json_path": "ok", "json_equals": True},
        transport=_transport(handler),
    )
    assert out["status"] == 200
    assert out["assertions_passed"] is True


def test_api_assertion_failure_reported_not_raised():
    def handler(request):
        return httpx.Response(500, text="boom")

    out = api_debug.execute(
        "sp-a", {"method": "GET", "url": "http://localhost:9/x"},
        expect={"status": 200}, transport=_transport(handler))
    assert out["assertions_passed"] is False
    assert out["assertions"][0]["passed"] is False


@pytest.mark.parametrize("url", [
    "http://169.254.169.254/latest/meta-data/",
    "http://10.0.0.5/admin",
    "http://192.168.1.1/",
    "file:///etc/passwd",
    "http://user:pass@127.0.0.1:8765/",
    "https://evil.example.com/",
])
def test_api_ssrf_rejected(url):
    with pytest.raises(api_debug.ApiDebugError):
        api_debug.execute("sp-a", {"method": "GET", "url": url},
                          transport=_transport(lambda r: httpx.Response(200)))


def test_api_external_allowlisted_needs_approval():
    spec = {"method": "GET", "url": "https://api.example.com/v1"}
    with pytest.raises(api_debug.ApprovalRequired):
        api_debug.execute("sp-a", spec, allowlist=("api.example.com",),
                          transport=_transport(lambda r: httpx.Response(200)))


def test_api_external_approved_but_dns_rebinding_rejected(monkeypatch):
    monkeypatch.setattr(api_debug, "_resolve",
                        lambda host: ["10.1.2.3"])
    with pytest.raises(api_debug.ApiDebugError):
        api_debug.execute(
            "sp-a", {"method": "GET", "url": "https://api.example.com/v1"},
            allowlist=("api.example.com",), approved=True,
            transport=_transport(lambda r: httpx.Response(200)))


def test_api_external_approved_public_ok(monkeypatch):
    monkeypatch.setattr(api_debug, "_resolve",
                        lambda host: ["93.184.216.34"])
    out = api_debug.execute(
        "sp-a", {"method": "POST", "url": "https://api.example.com/v1",
                 "json": {"a": 1}},
        allowlist=("api.example.com",), approved=True,
        transport=_transport(lambda r: httpx.Response(201, json={"id": 1})))
    assert out["status"] == 201


def test_api_v6_loopback_allowed():
    out = api_debug.execute(
        "sp-a", {"method": "GET", "url": "http://[::1]:8765/health"},
        transport=_transport(lambda r: httpx.Response(200, json={"ok": True})))
    assert out["status"] == 200


def test_api_no_redirect_follow():
    def handler(request):
        return httpx.Response(302, headers={"Location": "http://169.254.169.254/"})

    out = api_debug.execute(
        "sp-a", {"method": "GET", "url": "http://127.0.0.1:8765/redir"},
        transport=_transport(handler))
    assert out["status"] == 302


# ---- 数据库只读守卫 ----
def _seed_db(tmp_path, space="sp-a"):
    d = tmp_path / space
    d.mkdir(parents=True)
    p = d / "app.db"
    con = sqlite3.connect(p)
    con.execute("CREATE TABLE t (id INTEGER, name TEXT)")
    con.executemany("INSERT INTO t VALUES (?,?)",
                    [(i, f"n{i}") for i in range(10)])
    con.commit()
    con.close()
    return p


def test_db_readonly_select_with_row_cap(tmp_path):
    _seed_db(tmp_path)
    out = db_guard.query("sp-a", "app.db", "SELECT id, name FROM t ORDER BY id",
                         base_dir=tmp_path, max_rows=3)
    assert out["columns"] == ["id", "name"]
    assert len(out["rows"]) == 3
    assert out["truncated"] is True


@pytest.mark.parametrize("sql", [
    "INSERT INTO t VALUES (99,'x')",
    "UPDATE t SET name='x'",
    "DELETE FROM t",
    "DROP TABLE t",
    "SELECT 1; DELETE FROM t",
    "WITH x AS (SELECT 1) DELETE FROM t",
    "PRAGMA writable_schema=ON",
    "ATTACH 'other.db' AS o",
    "CREATE TABLE x (a INT)",
    "REPLACE INTO t VALUES (1,'x')",
    "VACUUM",
])
def test_db_write_statements_rejected(tmp_path, sql):
    _seed_db(tmp_path)
    with pytest.raises(db_guard.DbGuardError):
        db_guard.query("sp-a", "app.db", sql, base_dir=tmp_path)


def test_db_cross_space_path_rejected(tmp_path):
    _seed_db(tmp_path, "sp-a")
    _seed_db(tmp_path, "sp-b")
    with pytest.raises(db_guard.DbGuardError):
        db_guard.query("sp-a", "../sp-b/app.db", "SELECT 1", base_dir=tmp_path)
    with pytest.raises(db_guard.DbGuardError):
        db_guard.query("sp-a", "/etc/passwd", "SELECT 1", base_dir=tmp_path)


def test_db_missing_file_honest_error(tmp_path):
    (tmp_path / "sp-a").mkdir()
    with pytest.raises(db_guard.DbGuardError):
        db_guard.query("sp-a", "nope.db", "SELECT 1", base_dir=tmp_path)
