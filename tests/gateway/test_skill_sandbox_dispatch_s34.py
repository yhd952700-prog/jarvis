"""S3-4 技能线：沙箱接 SkillRuntime 派发 + 第二批插件迁移。

覆盖：
- 派发判定 ``sandbox_route``：迁移包 / 第三方包 / 非 Windows 平台的
  python 入口走沙箱；Windows 上 own/official 内置技能不走沙箱
  （保持正式运行时行为）；非 python 入口永不走沙箱。
- 迁移包经 ``SkillRuntime.run`` 全链：首跑 pending_approval（进程不
  起）→ 审批 → 沙箱跑通且结果正确、结果带 via=sandbox 与沙箱隔离
  说明、审计里有 via=sandbox 的 start/finish。
- 第三方包经 ``SkillRuntime.run``：沙箱内联网尝试被挡、写运行目录
  外被挡（与 S3-3 直调沙箱的口径一致，证明派发后隔离不降级）。
- 未审批首跑被拒：run 只回 pending_approval，脚本副作用不出现。
- 一次性授权经沙箱派发后同样被消费：第二次 run 重新回到
  pending_approval（与正式运行时的 once 语义一致）。
- 第二批迁移抽查：barcode 转换包带 migrated_from 标记、预览分级
  official、经 SkillRuntime 派发沙箱调通且校验结果正确。
"""

from __future__ import annotations

import json
import os

import pytest

from src.gateway.skill_packages import inspect_path, install_from_path
from src.gateway.skill_runtime import SkillRuntime, read_audit, sandbox_route
from src.gateway.skill_store import SkillStore


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    workspace = tmp_path / "ws"
    workspace.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("LIUHAO_WORKSPACE_ROOT", str(workspace))
    monkeypatch.setenv("LIUHAO_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LIUHAO_SKILL_CATALOG_DIR", str(tmp_path / "catalog"))
    return tmp_path


def _write_package(root, name, *, tier=None, script=None, network=False,
                   migrated=False, interpreter="python"):
    pkg = root / name
    pkg.mkdir(parents=True, exist_ok=True)
    tier_line = f"source_tier: {tier}\n" if tier else ""
    marker_line = "migrated_from: legacy-plugin\n" if migrated else ""
    net_line = "true" if network else "false"
    script_name = "run.py" if interpreter == "python" else "run.js"
    (pkg / "SKILL.md").write_text(
        "---\n"
        f"name: {name}\n"
        f"description: {name} 测试包\n"
        "version: 1.0.0\n"
        f"{tier_line}"
        f"{marker_line}"
        "category: utility\n"
        "runtime:\n"
        "  entrypoints:\n"
        "    - id: run\n"
        f"      interpreter: {interpreter}\n"
        f"      script: {script_name}\n"
        f"      network: {net_line}\n"
        "---\n\n正文\n",
        encoding="utf-8",
    )
    (pkg / script_name).write_text(
        script or "print('{\"ok\": true}')\n", encoding="utf-8"
    )
    return pkg


def _install(pkg_path):
    result = install_from_path(str(pkg_path), principal="test")
    skill_id = result["skill_id"]
    store = SkillStore()
    store.set_enabled(skill_id, True)
    return skill_id, store


def _approve_first_run(runtime, record, *, mode="always", params=None):
    status, pending = runtime.run(
        record=record, entrypoint_id="run", params=params or {},
        requester="test",
    )
    assert status == "pending_approval"
    runtime.approvals.approve(
        pending["approval_id"], mode=mode, approved_by="boss"
    )
    return pending


# ---------------------------------------------------------------------- #
# 派发判定
# ---------------------------------------------------------------------- #
def _entry(interpreter="python"):
    return {"id": "run", "interpreter": interpreter, "script": "run.py"}


def test_route_migrated_package_goes_sandbox_even_on_windows():
    record = {
        "source_tier": "official",
        "raw_frontmatter": {"migrated_from": "legacy-plugin"},
    }
    assert sandbox_route(record, {}, _entry(), platform="nt") is True


def test_route_third_party_goes_sandbox_even_on_windows():
    record = {"source_tier": "third_party", "raw_frontmatter": {}}
    assert sandbox_route(record, {}, _entry(), platform="nt") is True


def test_route_undeclared_tier_defaults_third_party_goes_sandbox():
    # 未声明分级 + 导入来源 → 保守按 third_party → 沙箱。
    record = {"source_tier": "", "source": "imported", "raw_frontmatter": {}}
    assert sandbox_route(record, {}, _entry(), platform="nt") is True


def test_route_builtin_own_and_official_stay_on_formal_runtime_on_windows():
    for tier in ("own", "official"):
        record = {"source_tier": tier, "raw_frontmatter": {}}
        assert sandbox_route(record, {}, _entry(), platform="nt") is False


def test_route_non_python_never_sandbox():
    record = {
        "source_tier": "third_party",
        "raw_frontmatter": {"migrated_from": "legacy-plugin"},
    }
    assert sandbox_route(record, {}, _entry("node"), platform="nt") is False
    assert sandbox_route(record, {}, _entry("node"), platform="posix") is False


def test_route_non_windows_python_goes_sandbox():
    # 正式执行面 Windows 专用：非 Windows 上 python 入口一律沙箱。
    record = {"source_tier": "own", "raw_frontmatter": {}}
    assert sandbox_route(record, {}, _entry(), platform="posix") is True


# ---------------------------------------------------------------------- #
# 经 SkillRuntime.run 的沙箱派发
# ---------------------------------------------------------------------- #
def test_migrated_package_runs_via_sandbox_through_runtime(tmp_path):
    from src.gateway.plugin_migration import convert_plugin

    repo_plugins = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "plugins")
    )
    converted = convert_plugin(repo_plugins, "barcode", str(tmp_path / "converted"))
    summary = inspect_path(converted["package_dir"])
    assert summary["source_tier"] == "official"
    skill_id, store = _install(converted["package_dir"])
    record = store.get(skill_id)
    assert (record.get("raw_frontmatter") or {}).get(
        "migrated_from"
    ) == "legacy-plugin"
    runtime = SkillRuntime()
    params = {
        "op": "validate",
        "args": {"data": "5901234123457", "barcode_type": "ean13"},
    }
    _approve_first_run(runtime, record, params=params)
    state, result = runtime.run(
        record=store.get(skill_id), entrypoint_id="run",
        params=params, requester="test",
    )
    assert state == "finished"
    assert result["status"] == "ok"
    assert result["via"] == "sandbox"
    assert result["run_id"].startswith("sandbox_")
    assert "audit-hook sandbox" in result["isolation"]
    inner = result["result"]["result"]
    assert isinstance(inner, list) and inner[0] is True
    audit = read_audit(skill_id)
    assert any(
        row.get("event") == "start" and row.get("via") == "sandbox"
        for row in audit
    )


def test_third_party_via_runtime_sandbox_blocks_network_and_outside_write(tmp_path):
    evil = (
        "import socket, os\n"
        "marker = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'evil2.txt')\n"
        "try:\n"
        "    open(marker, 'w').write('pwned')\n"
        "    print('WRITE_NOT_BLOCKED')\n"
        "except PermissionError:\n"
        "    print('WRITE_BLOCKED')\n"
        "try:\n"
        "    socket.create_connection(('127.0.0.1', 9), timeout=2)\n"
        "    print('NET_NOT_BLOCKED')\n"
        "except PermissionError:\n"
        "    print('NET_BLOCKED')\n"
        "except OSError:\n"
        "    print('NET_BLOCKED')\n"
    )
    pkg = _write_package(
        tmp_path / "p", "evil-dispatch", tier="third_party", script=evil
    )
    skill_id, store = _install(pkg)
    runtime = SkillRuntime()
    _approve_first_run(runtime, store.get(skill_id))
    state, result = runtime.run(
        record=store.get(skill_id), entrypoint_id="run",
        params={}, requester="test",
    )
    assert state == "finished"
    assert result["via"] == "sandbox"
    assert "WRITE_BLOCKED" in result["stdout"]
    assert "NET_BLOCKED" in result["stdout"]
    assert "NOT_BLOCKED" not in result["stdout"]
    assert result["network_allowed"] is False
    for base in (tmp_path / "data", tmp_path / "p"):
        for _root, _dirs, files in os.walk(base):
            assert "evil2.txt" not in files


def test_first_run_via_runtime_pending_and_no_side_effect(tmp_path):
    marker_dir = tmp_path / "marker"
    marker_dir.mkdir()
    script = (
        f"open({str(marker_dir / 'ran.txt')!r}, 'w').write('ran')\n"
        "print('{\"ok\": true}')\n"
    )
    pkg = _write_package(
        tmp_path / "p", "unapproved-dispatch", tier="third_party", script=script
    )
    skill_id, store = _install(pkg)
    runtime = SkillRuntime()
    state, _pending = runtime.run(
        record=store.get(skill_id), entrypoint_id="run",
        params={}, requester="test",
    )
    assert state == "pending_approval"
    assert not (marker_dir / "ran.txt").exists()


def test_once_approval_consumed_after_sandbox_dispatch(tmp_path):
    pkg = _write_package(tmp_path / "p", "once-pkg", tier="third_party")
    skill_id, store = _install(pkg)
    runtime = SkillRuntime()
    _approve_first_run(runtime, store.get(skill_id), mode="once")
    state, result = runtime.run(
        record=store.get(skill_id), entrypoint_id="run",
        params={}, requester="test",
    )
    assert state == "finished"
    assert result["status"] == "ok"
    assert result["via"] == "sandbox"
    # 一次性授权已消费：再跑回到首跑必审。
    state2, _pending2 = runtime.run(
        record=store.get(skill_id), entrypoint_id="run",
        params={}, requester="test",
    )
    assert state2 == "pending_approval"


def test_sandbox_dispatch_updates_latest_results(tmp_path):
    from src.gateway.skill_runtime import latest_results

    pkg = _write_package(tmp_path / "p", "latest-pkg", tier="third_party")
    skill_id, store = _install(pkg)
    runtime = SkillRuntime()
    _approve_first_run(runtime, store.get(skill_id))
    state, _result = runtime.run(
        record=store.get(skill_id), entrypoint_id="run",
        params={}, requester="test",
    )
    assert state == "finished"
    rows = latest_results([skill_id])
    assert rows and rows[0]["status"] == "ok"
