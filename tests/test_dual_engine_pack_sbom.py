"""双引擎第二批 B：sidecar 入安装包清单 + 总 SBOM/NOTICES + Node 钉版。

钉住四件事，任一漂移即红：
* Node 钉版面统一为 24.24.0（满足 Rakazo ^24.24）：manifest /
  sidecar package.json engines / .nvmrc / sidecar/.nvmrc /
  toolchain PINNED；本机 v24.22.1 差距如实登记，不假称已升。
* sidecar 入 payload 组装机制（stage_payload.copy_sidecar）与
  13 项必备文件清单（diagnostics/PS1/NSI/stage 四处同步由
  test_installer_required_files 钉住，这里钉内容在位）。
* compliance/DUAL-ENGINE-SBOM.json（bundled）并入总 SBOM：
  generate_sbom 派生 7 件、union 无重复（cpython 不重复追加），
  verify 对缺失/重复 fatal；NOTICES 第 8 节双处在位。
* copy_sidecar 真复制：源码入树、测试文件不入、Node 运行时
  缺失时 Windows 口径 fail-closed、暂存版不符拒绝。
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PIN = "24.24.0"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _manifest() -> dict:
    return json.loads(
        (ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))


def test_node_pin_surfaces_unified():
    manifest = _manifest()
    assert manifest["node"]["version"] == PIN
    assert manifest["node"]["engines"] == ">=24.24.0 <25"
    assert "24.22.1" in manifest["node"]["local_gap"]  # 本机差距如实登记
    package = json.loads(
        (ROOT / "sidecar/package.json").read_text(encoding="utf-8"))
    assert package["engines"]["node"] == ">=24.24.0 <25"
    assert not package.get("dependencies")
    assert (ROOT / ".nvmrc").read_text(encoding="utf-8").strip() == PIN
    assert (ROOT / "sidecar/.nvmrc").read_text(
        encoding="utf-8").strip() == PIN
    toolchain = _load("pack_toolchain", "packaging/toolchain.py")
    assert toolchain.PINNED["node"] == PIN
    assert PIN in (ROOT / "packaging/TOOLCHAIN.md").read_text(
        encoding="utf-8")
    # sidecar 版本/入口与 manifest、协议常量同口径（旧 0.1.0/dist 已订正）
    assert manifest["sidecar"]["version"] == package["version"] == "1.0.0"
    assert manifest["sidecar"]["entry"] == "sidecar/src/server.ts"
    assert manifest["bundling"]["status"] == "bundled"
    assert manifest["bundling"]["formal_package_built"] is False


def test_root_sbom_contains_dual_engine_union_no_duplicates():
    gen = _load("pack_generate_sbom", "scripts/generate_sbom.py")
    dual = gen.dual_engine_components()
    assert len(dual) == 10  # node + sidecar + 五家移植件 + rakazo idle/wake + rakazo routines schedule + paperclip budget policy
    data = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    names = [c["name"] for c in data["components"]]
    assert len(names) == len(set(names)), "总 SBOM 组件名重复"
    by_name = {c["name"]: c for c in data["components"]}
    assert by_name["node"]["version"] == PIN
    assert by_name["node"]["licenses"][0]["license"]["id"] == "MIT"
    assert by_name["jarvis-node-sidecar"]["version"] == "1.0.0"
    # cpython 只登记一次（native），dual-engine 不重复追加
    assert names.count("cpython") == 1
    assert by_name["cpython"]["version"] == _manifest()["python"]["version"]
    for component in dual:
        assert by_name[component["name"]]["version"] == component["version"]
    assert gen.verify(ROOT / "docs/compliance/sbom-cyclonedx.json") == 0


def test_sbom_verify_rejects_missing_or_duplicate_dual(tmp_path):
    gen = _load("pack_generate_sbom2", "scripts/generate_sbom.py")
    data = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    missing = dict(data, components=[
        c for c in data["components"] if c["name"] != "node"])
    path = tmp_path / "missing.json"
    path.write_text(json.dumps(missing), encoding="utf-8")
    assert gen.verify(path) == 1
    duplicate = dict(data, components=data["components"] + [
        next(c for c in data["components"] if c["name"] == "node")])
    path.write_text(json.dumps(duplicate), encoding="utf-8")
    assert gen.verify(path) == 1
    # append 幂等：对已并入的 SBOM 再追加字节不变
    candidate = tmp_path / "sbom.json"
    candidate.write_bytes(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_bytes())
    gen.append_dual_engine_components(candidate)
    assert candidate.read_bytes() == (
        ROOT / "docs/compliance/sbom-cyclonedx.json").read_bytes()


def test_notices_section8_both_surfaces():
    for rel in ("packaging/third-party-notices.template.txt",
                "docs/compliance/THIRD-PARTY-NOTICES.txt"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "## 8. 双引擎（Node sidecar）随包组件" in text, rel
        assert "Node.js 24.24.0" in text, rel
        assert "runtime-node/LICENSE" in text, rel
    notices = _load("pack_notices", "packaging/third_party_notices.py")
    assert notices.DUAL_ENGINE_MARKERS


def test_copy_sidecar_stages_sources_and_registration(tmp_path):
    stage = _load("pack_stage_payload", "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    info = stage.copy_sidecar(app, require_node_runtime=False)
    assert info["status"] == "bundled"
    assert info["node_pinned"] == PIN
    assert (app / "sidecar/src/server.ts").is_file()
    assert (app / "sidecar/package.json").is_file()
    assert (app / "sidecar/NOTICE.md").is_file()
    assert not list((app / "sidecar").rglob("*.test.ts")), "测试文件不入包"
    assert (app / "packaging/dual-engine-manifest.json").is_file()
    registration = json.loads(
        (app / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    assert registration["status"] == "bundled"
    assert "sidecar/src/server.ts" in stage._INSTALL_REQUIRED_PATHS
    assert "runtime-node/node.exe" in stage._INSTALL_REQUIRED_PATHS
    assert len(stage._INSTALL_REQUIRED_PATHS) == 13


def test_copy_sidecar_windows_runtime_fail_closed(tmp_path):
    stage = _load("pack_stage_payload2", "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    # 暂存目录为空：Windows payload 口径必须中止，不出无 Node 的包
    with pytest.raises(SystemExit, match="Node"):
        stage.copy_sidecar(
            app, require_node_runtime=True,
            node_runtime_dir=tmp_path / "empty")
    # 暂存了可执行文件但版本不符（本机 node v24.22.1 冒充钉版）也拒绝；
    # 跨平台 exe 无法执行校验时如实记 unverified，不冒充已校验。
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text("MIT\n" * 200, encoding="utf-8")
    if sys.platform == "win32":
        pytest.skip("Windows 上需真 node.exe 暂存，另行真机验证")
    (staging / "node").write_text(
        "#!/bin/sh\necho v24.22.1\n", encoding="utf-8")
    (staging / "node").chmod(0o755)
    with pytest.raises(SystemExit, match="24.24.0"):
        stage.copy_sidecar(
            app, require_node_runtime=True, node_runtime_dir=staging)
    (staging / "node").write_text(
        "#!/bin/sh\necho v24.24.0\n", encoding="utf-8")
    info = stage.copy_sidecar(
        app, require_node_runtime=True, node_runtime_dir=staging)
    assert info["node_runtime"] == "bundled-version-verified"
    assert (app / "runtime-node/node").is_file()
    assert (app / "runtime-node/LICENSE").is_file()
