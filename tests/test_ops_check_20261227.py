"""ops-check 20261227: tech_ops residual shapes fail-closed."""
from __future__ import annotations

import sqlite3

import httpx
import pytest

import src.dual_engine.log_cluster as log_contract
import src.dual_engine.tech_api_debug_judgement as api_contract
import src.dual_engine.tech_db_guard_judgement as db_contract
from src.tech_ops import api_debug, db_guard, log_analysis

SECRET = "SECRET-OPS-CHECK"


def _fake_api_judge(captured):
    def judge(method, envelope, facts):
        captured.append((method, dict(facts)))
        if method == "request_gate":
            return {}
        if method == "target_gate":
            if not facts["is_loopback"] and not facts["in_allowlist"]:
                raise api_contract.ApiDebugRefusalError(
                    "host_not_allowlisted", "x")
            if not facts["is_loopback"] and not facts["approved"]:
                raise api_contract.ApiDebugRefusalError(
                    "approval_required", "x")
            return {"needs_dns": not facts["is_loopback"]}
        if method == "address_gate":
            return {"timeout_s": facts["timeout_s"]}
        if method == "result_gate":
            return {"body_take": min(facts["body_len"], 65536),
                    "keep_header_indices": [
                        i for i, c in enumerate(
                            facts["header_is_set_cookie"]) if not c],
                    "body_truncated": False}
        if method == "assertion_gate":
            items = []
            if facts["has_status"]:
                items.append({"kind_code": 0,
                              "passed": facts["status_equal"]})
            if facts["has_json_path"]:
                items.append({"kind_code": 1,
                              "passed": facts["json_equal"]})
            if facts["has_body_contains"]:
                items.append({"kind_code": 2,
                              "passed": facts["body_contains"]})
            return {"assertions": items,
                    "assertions_passed": all(
                        i["passed"] for i in items)}
        raise AssertionError(method)
    return judge


@pytest.fixture()
def api(monkeypatch):
    captured = []
    monkeypatch.setattr(api_contract, "judge",
                        _fake_api_judge(captured))
    monkeypatch.setattr(api_debug, "_resolve",
                        lambda host: ["93.184.216.34"])
    return captured


def _transport():
    return httpx.MockTransport(lambda r: httpx.Response(
        200, json={"ok": True},
        headers={"X-A": "1", "Set-Cookie": "s=1"}))


def test_approved_false_string_never_executes(api):
    for approved in ("false", 1, "yes", [True]):
        with pytest.raises(api_debug.ApprovalRequired):
            api_debug.execute(
                "sp-a", {"url": "https://api.example.com/v1"},
                allowlist=("api.example.com",), approved=approved,
                transport=_transport())
    facts = [f for m, f in api if m == "target_gate"]
    assert facts and all(f["approved"] is False for f in facts)


def test_allowlist_bare_string_is_one_host(api):
    with pytest.raises(api_debug.ApiDebugError):
        api_debug.execute(
            "sp-a", {"url": "https://a/v1"},
            allowlist="api.example.com", approved=True,
            transport=_transport())
    out = api_debug.execute(
        "sp-a", {"url": "https://api.example.com/v1"},
        allowlist="api.example.com", approved=True,
        transport=_transport())
    assert out["status"] == 200


def test_spec_shapes_neutral_no_echo(api):
    cases = [
        ({"x": SECRET}, {"url": "http://127.0.0.1/"}),
        ("sp-a", ["url"]),
        ("sp-a", {"method": {"api_key": SECRET},
                  "url": "http://127.0.0.1/"}),
        ("sp-a", {"url": {"api_key": SECRET}}),
        ("sp-a", {"url": "http://127.0.0.1/" + "x" * 9000}),
        ("sp-a", {"url": "http://127.0.0.1/",
                  "headers": ["x"]}),
        ("sp-a", {"url": "http://127.0.0.1/",
                  "headers": {"X": {"api_key": SECRET}}}),
        ("sp-a", {"url": "http://127.0.0.1/",
                  "headers": {"X\r\nInjected": "1"}}),
        ("sp-a", {"url": "http://127.0.0.1/", "params": ["x"]}),
    ]
    for space, spec in cases:
        with pytest.raises(api_debug.ApiDebugError) as err:
            api_debug.execute(space, spec, transport=_transport())
        assert SECRET not in str(err.value)


def test_timeout_garbage_neutral(api):
    for timeout in (float("nan"), float("inf"), "5", True,
                    {"api_key": SECRET}):
        with pytest.raises(api_debug.ApiDebugError) as err:
            api_debug.execute(
                "sp-a", {"url": "http://127.0.0.1/",
                         "timeout": timeout},
                transport=_transport())
        assert SECRET not in str(err.value)


def test_expect_shapes_neutral_no_echo(api):
    for expect in (["status"], {"status": "200"},
                   {"status": True},
                   {"json_path": {"api_key": SECRET}},
                   {"body_contains": {"api_key": SECRET}},
                   {"body_contains": "x" * 5000}):
        with pytest.raises(api_debug.ApiDebugError) as err:
            api_debug.execute(
                "sp-a", {"url": "http://127.0.0.1/"},
                expect=expect, transport=_transport())
        assert SECRET not in str(err.value)


def test_api_verdict_refill_judged(api, monkeypatch):
    real = _fake_api_judge([])

    def judge(method, envelope, facts):
        if method == "result_gate":
            return {"body_take": -5, "keep_header_indices": [-1],
                    "body_truncated": "false"}
        return real(method, envelope, facts)

    monkeypatch.setattr(api_contract, "judge", judge)
    with pytest.raises(api_debug.ApiDebugError):
        api_debug.execute(
            "sp-a", {"url": "http://127.0.0.1/"},
            transport=_transport())


@pytest.fixture()
def logfake(monkeypatch):
    def plan(space_id, raw_count):
        return {"take": raw_count}

    def analyze(space_id, raw_count, records):
        clusters = []
        seen = {}
        for i, rec in enumerate(records):
            if rec["present"] and not rec["cross_space"] \
                    and rec["signature_index"] >= 0:
                seen.setdefault(rec["signature_index"], []).append(i)
        for idx, rows in seen.items():
            clusters.append({
                "signature_index": idx, "count": len(rows),
                "levels": [["ERROR", len(rows)]],
                "first_ts_index": rows[0],
                "last_ts_index": rows[-1]})
        dropped = sum(1 for r in records if r["cross_space"])
        total = sum(c["count"] for c in clusters)
        return {"clusters": clusters, "total": total,
                "levels": [["ERROR", total]], "error_count": total,
                "error_rate": 1.0 if total else 0.0,
                "cluster_total": len(clusters),
                "dropped_cross_space": dropped, "capped": False}

    monkeypatch.setattr(log_contract, "judge_plan", plan)
    monkeypatch.setattr(log_contract, "judge_analyze", analyze)


def test_log_duplicate_keys_cannot_flip_space(logfake):
    out = log_analysis.analyze("sp-a", [
        '{"level":"ERROR","message":"boom",'
        '"space_id":"sp-b","space_id":"sp-a"}',
        '{"level":"ERROR","message":"other",'
        '"space_id":"sp-b"}',
        '{"level":"ERROR","message":"mine",'
        '"space_id":"sp-a"}',
    ])
    assert out["total"] == 1
    assert out["clusters"][0]["sample"] == "mine"


def test_log_malformed_structured_line_dropped(logfake):
    out = log_analysis.analyze("sp-a", [
        '{"space_id":"sp-b","message":"' + SECRET + '"',
        "ERROR mine",
    ])
    assert SECRET not in str(out)
    assert out["total"] == 1


def test_log_verdict_refill_judged(logfake, monkeypatch):
    def analyze(space_id, raw_count, records):
        return {"clusters": [{
                    "signature_index": -1, "count": 999,
                    "levels": [["ERROR", 999]],
                    "first_ts_index": -1, "last_ts_index": 999}],
                "total": 999, "levels": [["ERROR", 999]],
                "error_count": 999, "error_rate": 9.9,
                "cluster_total": 1, "dropped_cross_space": 0,
                "capped": "false"}

    monkeypatch.setattr(log_contract, "judge_analyze", analyze)
    with pytest.raises(log_analysis.LogAnalysisError):
        log_analysis.analyze("sp-a", ["ERROR mine"])


def test_db_verdict_refill_judged(tmp_path, monkeypatch):
    space_dir = tmp_path / "sp-a"
    space_dir.mkdir()
    con = sqlite3.connect(space_dir / "app.db")
    con.execute("CREATE TABLE t (x TEXT)")
    con.execute("INSERT INTO t VALUES ('one')")
    con.commit()
    con.close()

    def judge(method, envelope, facts):
        if method == "query_gate":
            return {"cap": "false", "timeout_s": float("inf")}
        return {"row_count": -1, "truncated": "false"}

    monkeypatch.setattr(db_contract, "judge", judge)
    with pytest.raises(db_guard.DbGuardError):
        db_guard.query("sp-a", "app.db", "SELECT x FROM t",
                       base_dir=tmp_path)


def test_db_refusal_index_bool_no_wrap(tmp_path, monkeypatch):
    def judge(method, envelope, facts):
        raise db_contract.DbGuardRefusalError(
            "forbidden_keyword", "x", {"index": True})

    monkeypatch.setattr(db_contract, "judge", judge)
    with pytest.raises(db_guard.DbGuardError) as err:
        db_guard.query("sp-a", "app.db", "SELECT x FROM t",
                       base_dir=tmp_path)
    assert "x" not in str(err.value).split(":")[-1].strip().split()
