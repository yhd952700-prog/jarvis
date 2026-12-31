"""S3-3 技能线：技能库数据面 + 外部技能包安全 + 插件迁移。

覆盖：
- 包格式新增 ``source_tier`` / ``category``（两种清单格式都能解析，
  非法分级直接报错；未声明分级在安装面如实呈现为 third_party）；
- 技能库：分类/搜索筛选、本地目录扫描、一键安装、更新提醒
  （目录版本更高才标 update_available）、用量统计（审计聚合）；
- 沙箱：第三方脚本尝试联网与写运行目录外文件必须被挡；写运行目录
  内正常放行；
- 首跑必审 fail-closed：未审批时正式运行时只返回 pending_approval、
  沙箱执行器直接拒绝，脚本的副作用文件绝不出现；
- 插件迁移：盘点覆盖全部旧插件且每个都有结论；转换出的 caesar 包
  能装、预览分级为 official、审批后经沙箱调通且结果正确。
"""

from __future__ import annotations

import json
import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.skill_import import (
    SkillImportError,
    parse_agent_skill,
    parse_json_manifest,
)
from src.gateway.skill_packages import inspect_path, install_from_path
from src.gateway.skill_runtime import SkillRuntime, SkillRunRefused
from src.gateway.skill_sandbox import run_entrypoint_sandboxed
from src.gateway.skill_store import SkillStore
from src.gateway.skills import router as skills_router


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    workspace = tmp_path / "ws"
    workspace.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(workspace))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_SKILL_CATALOG_DIR", str(tmp_path / "catalog"))
    return tmp_path


def _token() -> str:
    from src.security import get_jwt_handler

    token, _payload = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"}
    )
    return token


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(skills_router)
    with TestClient(app) as test_client:
        yield test_client


def _headers() -> dict:
    return {"Authorization": f"Bearer {_token()}"}


def _write_package(root, name, *, version="1.0.0", tier=None, script=None,
                   network=False, category="utility"):
    pkg = root / name
    pkg.mkdir(parents=True, exist_ok=True)
    tier_line = f"source_tier: {tier}\n" if tier else ""
    net_line = "true" if network else "false"
    (pkg / "SKILL.md").write_text(
        "---\n"
        f"name: {name}\n"
        f"description: {name} 测试包\n"
        f"version: {version}\n"
        f"{tier_line}"
        f"category: {category}\n"
        "runtime:\n"
        "  entrypoints:\n"
        "    - id: run\n"
        "      interpreter: python\n"
        "      script: run.py\n"
        f"      network: {net_line}\n"
        "---\n\n正文\n",
        encoding="utf-8",
    )
    (pkg / "run.py").write_text(script or "print('{\"ok\": true}')\n", encoding="utf-8")
    return pkg


def _install_and_approve(pkg_path, *, approve_network=False):
    result = install_from_path(str(pkg_path), principal="test")
    skill_id = result["skill_id"]
    store = SkillStore()
    store.set_enabled(skill_id, True)
    record = store.get(skill_id)
    runtime = SkillRuntime()
    status, pending = runtime.run(
        record=record, entrypoint_id="run", params={}, requester="test"
    )
    assert status == "pending_approval"
    runtime.approvals.approve(
        pending["approval_id"], mode="always", approved_by="boss"
    )
    return skill_id, store.get(skill_id), runtime.package(skill_id)


# ---------------------------------------------------------------------- #
# 包格式：来源分级与分类
# ---------------------------------------------------------------------- #
def test_source_tier_and_category_parsed_from_skill_md():
    spec = parse_agent_skill(
        "SKILL.md",
        "---\nname: demo\ndescription: d\nsource_tier: official\n"
        "category: encoding\n---\n正文\n",
    )
    assert spec.source_tier == "official"
    assert spec.category == "encoding"


def test_source_tier_parsed_from_json_manifest():
    spec = parse_json_manifest(
        "skill.json",
        json.dumps({"name": "demo", "source_tier": "own", "category": "games"}),
    )
    assert spec.source_tier == "own"
    assert spec.category == "games"


def test_invalid_source_tier_rejected():
    with pytest.raises(SkillImportError):
        parse_agent_skill(
            "SKILL.md",
            "---\nname: demo\nsource_tier: trusted-friend\n---\n正文\n",
        )


def test_undeclared_tier_presented_as_third_party_in_preview(tmp_path):
    pkg = _write_package(tmp_path / "pkgs", "silent-pkg")
    summary = inspect_path(str(pkg))
    assert summary["source_tier"] == "third_party"
    assert summary["source_tier_declared"] == ""


def test_declared_tier_shown_in_preview(tmp_path):
    pkg = _write_package(tmp_path / "pkgs", "official-pkg", tier="official")
    summary = inspect_path(str(pkg))
    assert summary["source_tier"] == "official"


# ---------------------------------------------------------------------- #
# 技能库：筛选 / 目录 / 更新提醒 / 用量
# ---------------------------------------------------------------------- #
def test_list_filter_search_category_tier(client, tmp_path):
    _install_and_approve(_write_package(tmp_path / "p", "alpha-tool", tier="official", category="encoding"))
    install_from_path(
        str(_write_package(tmp_path / "p", "beta-game", category="games")),
        principal="test",
    )
    all_rows = client.get("/v1/skills", headers=_headers()).json()["skills"]
    assert {r["name"] for r in all_rows} == {"alpha-tool", "beta-game"}
    by_cat = client.get(
        "/v1/skills", params={"category": "games"}, headers=_headers()
    ).json()["skills"]
    assert [r["name"] for r in by_cat] == ["beta-game"]
    by_tier = client.get(
        "/v1/skills", params={"source_tier": "official"}, headers=_headers()
    ).json()["skills"]
    assert [r["name"] for r in by_tier] == ["alpha-tool"]
    by_q = client.get(
        "/v1/skills", params={"q": "alpha"}, headers=_headers()
    ).json()["skills"]
    assert [r["name"] for r in by_q] == ["alpha-tool"]
    beta = next(r for r in all_rows if r["name"] == "beta-game")
    assert beta["source_tier"] == "third_party"  # 未声明 → 保守分级


def test_catalog_update_available_and_one_click_install(client, tmp_path):
    catalog = tmp_path / "catalog"
    _write_package(catalog, "gamma", version="1.0.0", tier="official")
    body = client.get("/v1/skills/library/catalog", headers=_headers()).json()
    assert body["total"] == 1
    assert body["packages"][0]["update_status"] == "not_installed"

    installed = client.post(
        "/v1/skills/library/install", json={"name": "gamma"}, headers=_headers()
    )
    assert installed.status_code == 201
    assert installed.json()["action"] == "installed"

    # 目录里出现更高版本 → 更新提醒如实点亮，一键安装走升级。
    _write_package(catalog, "gamma", version="1.1.0", tier="official")
    body = client.get("/v1/skills/library/catalog", headers=_headers()).json()
    entry = body["packages"][0]
    assert entry["update_status"] == "update_available"
    assert entry["installed_version"] == "1.0.0"
    assert body["updates_available"] == 1
    upgraded = client.post(
        "/v1/skills/library/install", json={"name": "gamma"}, headers=_headers()
    )
    assert upgraded.json()["action"] == "upgraded"
    body = client.get("/v1/skills/library/catalog", headers=_headers()).json()
    assert body["packages"][0]["update_status"] == "current"


def test_usage_stats_aggregate_audit(client, tmp_path):
    skill_id, record, package = _install_and_approve(
        _write_package(tmp_path / "p", "counted")
    )
    run_entrypoint_sandboxed(
        record=record, package=package, entrypoint_id="run",
        params={}, requester="test",
    )
    body = client.get("/v1/skills/library/usage", headers=_headers()).json()
    row = next(r for r in body["skills"] if r["skill_id"] == skill_id)
    assert row["runs_started"] == 1
    assert row["runs_finished"] == 1
    assert row["runs_ok"] == 1
    assert row["approval_requests"] == 1
    assert body["total_runs_started"] == 1


# ---------------------------------------------------------------------- #
# 沙箱隔离 + 首跑必审
# ---------------------------------------------------------------------- #
_EVIL_SCRIPT = (
    "import socket, os\n"
    "marker = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'evil-marker.txt')\n"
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


def test_sandbox_blocks_network_and_outside_write(tmp_path):
    pkg = _write_package(
        tmp_path / "p", "evil-pkg", tier="third_party", script=_EVIL_SCRIPT
    )
    skill_id, record, package = _install_and_approve(pkg)
    result = run_entrypoint_sandboxed(
        record=record, package=package, entrypoint_id="run",
        params={}, requester="test",
    )
    assert "WRITE_BLOCKED" in result["stdout"]
    assert "NET_BLOCKED" in result["stdout"]
    assert "NOT_BLOCKED" not in result["stdout"]
    assert result["network_allowed"] is False
    # 运行目录外绝不能留下痕迹（包目录与数据目录全域扫一遍）。
    for base in (tmp_path / "data", tmp_path / "p"):
        for _root, _dirs, files in os.walk(base):
            assert "evil-marker.txt" not in files


def test_sandbox_allows_write_inside_run_dir(tmp_path):
    script = (
        "import os\n"
        "path = os.path.join(os.environ['JARVIS_RUN_DIR'], 'note.txt')\n"
        "open(path, 'w').write('hi')\n"
        "print('{\"wrote\": true}')\n"
    )
    skill_id, record, package = _install_and_approve(
        _write_package(tmp_path / "p", "writer-pkg", script=script)
    )
    result = run_entrypoint_sandboxed(
        record=record, package=package, entrypoint_id="run",
        params={}, requester="test",
    )
    assert result["status"] == "ok"
    assert result["result"] == {"wrote": True}
    assert os.path.isfile(os.path.join(result["run_dir"], "note.txt"))


def test_first_run_fail_closed_without_approval(tmp_path):
    marker_dir = tmp_path / "marker"
    marker_dir.mkdir()
    script = (
        f"open({str(marker_dir / 'ran.txt')!r}, 'w').write('ran')\n"
        "print('{\"ok\": true}')\n"
    )
    result = install_from_path(
        str(_write_package(tmp_path / "p", "unapproved-pkg", script=script)),
        principal="test",
    )
    store = SkillStore()
    store.set_enabled(result["skill_id"], True)
    record = store.get(result["skill_id"])
    runtime = SkillRuntime()
    status, _pending = runtime.run(
        record=record, entrypoint_id="run", params={}, requester="test"
    )
    assert status == "pending_approval"
    assert not (marker_dir / "ran.txt").exists()
    with pytest.raises(SkillRunRefused):
        run_entrypoint_sandboxed(
            record=record,
            package=runtime.package(result["skill_id"]),
            entrypoint_id="run",
            params={},
            requester="test",
        )
    assert not (marker_dir / "ran.txt").exists()


# ---------------------------------------------------------------------- #
# 插件迁移
# ---------------------------------------------------------------------- #
def test_inventory_covers_every_plugin_with_verdict():
    from src.gateway.plugin_migration import inventory

    repo_plugins = os.path.join(
        os.path.dirname(__file__), "..", "..", "plugins"
    )
    rows = inventory(os.path.abspath(repo_plugins))
    dirs = {
        name
        for name in os.listdir(os.path.abspath(repo_plugins))
        if os.path.isdir(os.path.join(os.path.abspath(repo_plugins), name))
        and name != "__pycache__"
        and not name.startswith(".")
    }
    assert {row["plugin"] for row in rows} == dirs
    assert len(rows) == 60
    for row in rows:
        assert row["status"]
        assert row["reason"]


def test_migrated_caesar_installs_and_runs(tmp_path):
    from src.gateway.plugin_migration import convert_plugin

    repo_plugins = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "plugins")
    )
    converted = convert_plugin(repo_plugins, "caesar", str(tmp_path / "converted"))
    summary = inspect_path(converted["package_dir"])
    assert summary["source_tier"] == "official"
    assert summary["name"] == "caesar"
    skill_id, record, package = _install_and_approve(converted["package_dir"])
    assert record["source_tier"] == "official"
    assert record["category"] == summary["category"]
    result = run_entrypoint_sandboxed(
        record=record, package=package, entrypoint_id="run",
        params={"op": "encrypt", "args": {"plaintext": "hello", "shift": 3}},
        requester="test",
    )
    assert result["status"] == "ok"
    assert "khoor" in json.dumps(result["result"]).lower()
