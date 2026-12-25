"""防陈旧守卫：新增/变更路由而 openapi.yaml 未同批 --write 重生时必须失败。

CI 已跑 scripts/verify_openapi_contract.py；本文件把同一守卫带进 pytest，
使本地/任何测试运行都能抓陈旧，并用合成契约证明守卫真的会抓
（缺失 / ghost / 方法变更 / schema 变更 / components 变更），
且对既有基线不误报。失败输出必须给出修复命令 --write。
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "verify_openapi_contract.py"
SPEC = importlib.util.spec_from_file_location("verify_openapi_contract", SCRIPT)
assert SPEC and SPEC.loader
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)

FIX_CMD = "python scripts/verify_openapi_contract.py --write"


def _spec(paths, components=None):
    out = {"paths": paths}
    if components is not None:
        out["components"] = components
    return out


# ---- 纯逻辑：合成漂移必须被抓 -------------------------------------------

def test_identical_contract_has_no_drift():
    rt = _spec({"/v1/a": {"get": {"responses": {"200": {}}}}}, {"schemas": {}})
    d = guard.compare_contracts(rt, _spec(dict(rt["paths"]), {"schemas": {}}))
    assert d["ghosts"] == d["absent"] == d["method_drift"] == d["schema_drift"] == []
    assert d["components_drift"] is False


def test_new_route_missing_from_contract_is_caught():
    rt = _spec({"/v1/a": {"get": {}}, "/v1/new": {"post": {}}})
    cm = _spec({"/v1/a": {"get": {}}})
    assert guard.compare_contracts(rt, cm)["absent"] == ["/v1/new"]


def test_deleted_route_still_documented_is_ghost():
    rt = _spec({"/v1/a": {"get": {}}})
    cm = _spec({"/v1/a": {"get": {}}, "/v1/gone": {"get": {}}})
    assert guard.compare_contracts(rt, cm)["ghosts"] == ["/v1/gone"]


def test_method_change_is_caught():
    rt = _spec({"/v1/a": {"get": {}, "delete": {}}})
    cm = _spec({"/v1/a": {"get": {}}})
    d = guard.compare_contracts(rt, cm)
    assert len(d["method_drift"]) == 1 and "/v1/a" in d["method_drift"][0]


def test_schema_change_same_path_and_method_is_caught():
    rt = _spec({"/v1/a": {"get": {"parameters": [{"name": "q", "in": "query"}]}}})
    cm = _spec({"/v1/a": {"get": {"parameters": []}}})
    d = guard.compare_contracts(rt, cm)
    assert d["schema_drift"] == ["/v1/a"] and d["method_drift"] == []


def test_components_change_is_caught():
    rt = _spec({"/v1/a": {"get": {}}}, {"schemas": {"X": {"type": "string"}}})
    cm = _spec({"/v1/a": {"get": {}}}, {"schemas": {"X": {"type": "integer"}}})
    assert guard.compare_contracts(rt, cm)["components_drift"] is True


def test_documented_schema_excluded_is_not_ghost_or_schema_drift():
    rt = _spec({"/v1/a": {"get": {}}})
    cm = _spec({"/v1/a": {"get": {}}, "/v1/startup": {"get": {"summary": "probe"}}})
    d = guard.compare_contracts(rt, cm, documented_excluded={"/v1/startup"})
    assert d["ghosts"] == [] and d["schema_drift"] == []


def test_key_order_is_not_drift():
    rt = _spec({"/v1/a": {"get": {"summary": "s", "responses": {"200": {}}}}})
    cm = _spec({"/v1/a": {"get": {"responses": {"200": {}}, "summary": "s"}}})
    assert guard.compare_contracts(rt, cm)["schema_drift"] == []


def _request_body_properties(committed, path):
    """解析某路径 POST 请求体的属性名集合（跟随 anyOf/$ref 一层）。"""
    schema = (
        committed["paths"][path]["post"]["requestBody"]["content"]
        ["application/json"]["schema"]
    )
    props = set()
    for branch in schema.get("anyOf", [schema]):
        ref = branch.get("$ref")
        if ref:
            branch = committed["components"]["schemas"][ref.rsplit("/", 1)[-1]]
        props.update((branch.get("properties") or {}).keys())
    return props


def test_plans_decision_request_bodies_declare_fields_handlers_read():
    """plans approve/reject 读 comment、cancel 读 reason：契约必须声明。

    此前三处都是无类型 Dict 请求体（additionalProperties），verify 只比
    runtime 与已提交快照、两边同为无类型时仍 PASS，字段缺口查不出来。
    本测试钉住已提交契约里字段在位，防回退成无类型。
    """
    committed = yaml.safe_load((REPO / "openapi.yaml").read_text(encoding="utf-8"))
    assert "comment" in _request_body_properties(
        committed, "/v1/plans/{plan_id}/approve")
    assert "comment" in _request_body_properties(
        committed, "/v1/plans/{plan_id}/reject")
    assert "reason" in _request_body_properties(
        committed, "/v1/plans/{plan_id}/cancel")


# ---- 端到端：真网关 + 真契约 ---------------------------------------------

def _run_verify(tmp_path: Path, contract: Path | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    # 隔离数据/审计目录：守卫不得因本机数据目录状态误报（实测 ~/LiuHao
    # 标记损坏时裸跑 exit 2，与契约陈旧无关）。
    env["JARVIS_DATA_DIR"] = str(tmp_path / "data")
    env["AUDIT_DB_PATH"] = str(tmp_path / "audit.db")
    cmd = [sys.executable, str(SCRIPT)]
    if contract is not None:
        cmd += ["--contract", str(contract)]
    return subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=600)


def test_committed_contract_is_fresh(tmp_path):
    r = _run_verify(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS" in r.stdout and "0 ghosts, 0 missing" in r.stdout


def test_stale_contract_fails_and_names_fix_command(tmp_path):
    """临时改动验证：删一条已登记路径（=新增路由未重生）+ 加一条 ghost，
    守卫必须失败、点名路径、给出 --write；改动只在 tmp 副本，不污染仓库。"""
    committed = yaml.safe_load((REPO / "openapi.yaml").read_text(encoding="utf-8"))
    victim = sorted(p for p in committed["paths"] if p != "/v1/startup")[0]
    del committed["paths"][victim]
    committed["paths"]["/v1/batchs-ghost-probe"] = {"get": {"responses": {"200": {}}}}
    stale = tmp_path / "openapi-stale.yaml"
    stale.write_text(yaml.safe_dump(committed, sort_keys=True), encoding="utf-8")

    r = _run_verify(tmp_path, contract=stale)
    assert r.returncode == 1, r.stdout + r.stderr
    assert victim in r.stdout
    assert "/v1/batchs-ghost-probe" in r.stdout
    assert FIX_CMD in r.stdout
