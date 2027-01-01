"""E21 许可清单：与锁定依赖/SBOM 对齐 + 漂移检出 + 协议只列章节。"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _module():
    spec = importlib.util.spec_from_file_location(
        "license_inventory", ROOT / "scripts" / "license_inventory.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_inventory_matches_lock_and_sbom():
    mod = _module()
    pins = mod.parse_requirements()
    sbom = mod.parse_sbom()
    committed = json.loads(
        (ROOT / "compliance" / "LICENSE-INVENTORY.json").read_text(encoding="utf-8")
    )
    assert mod.check_drift(pins, sbom, committed) == []
    # SBOM = 锁定钉 + 7 native 组件（license_inventory.NATIVE_COMPONENTS）
    # + 五家上游移植模块（各家 SBOM-<family>.json 真相源）
    # + dual-engine 组件（compliance/DUAL-ENGINE-SBOM.json append 项）
    # + frontend 组件（generate_sbom FRONTEND_COMPONENTS 单一真相）
    # + dev-gate 组件（bandit/pip-audit scope=excluded，2026-12-20
    #   第二轮语义合并双口径并集）
    # + trimmed 组件（headroom-ai --no-deps 裁剪式随包，2026-12-22
    #   tier1 新增类别，真相源 generate_sbom TRIMMED_COMPONENTS）
    # + oss-face 组件（逐面换开源 npm 预置/可选 extra/CI 门禁，
    #   真相源 generate_sbom OSS_FACE_COMPONENTS，CI#458 shard9）。
    assert committed["count"] == len(pins)
    assert len(sbom) == (
        len(pins) + len(mod.NATIVE_COMPONENTS) + len(mod.ported_components())
        + len(mod.dual_engine_components()) + len(mod.frontend_components())
        + len(mod.DEV_GATE_COMPONENTS) + len(mod.trimmed_components())
        + len(mod.oss_face_components())
    )
    # 未登记如实标 UNREGISTERED，不编造许可证
    for item in committed["items"]:
        if not item["registered"]:
            assert item["license"] == "UNREGISTERED"
    md = (ROOT / "compliance" / "LICENSE-INVENTORY.md").read_text(encoding="utf-8")
    assert f"共 {len(pins)} 项" in md


def test_drift_detection():
    mod = _module()
    pins = {"fastapi": "0.1", "httpx": "0.2"}
    # 合成集只核 pip/native 口径：显式 ported={}/dual={}/frontend={}
    # （真实口径默认读各家 SBOM-<family>.json、DUAL-ENGINE-SBOM.json
    # 与 generate_sbom FRONTEND_COMPONENTS，见
    # test_inventory_matches_lock_and_sbom）。
    assert mod.check_drift(pins, {"fastapi": "0.1"}, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []  # SBOM 缺项
    assert mod.check_drift(pins, {"fastapi": "0.9", "httpx": "0.2"}, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []  # 版本漂移
    # SBOM 合成集须含 native 组件，否则按设计报缺项。
    assert mod.check_drift(pins, {**pins, **mod.NATIVE_COMPONENTS}, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) == []
    stale = {"items": [{"name": "fastapi", "version": "0.1"}]}
    assert mod.check_drift(pins, dict(pins), stale, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []  # 清单过期
    # 移植模块：SBOM 缺登记项 / 版本（commit）漂移 / 未登记多出都报漂移。
    ported = {"hermes/bounded-memory": "abc123"}
    full = {**pins, **mod.NATIVE_COMPONENTS, **ported}
    assert mod.check_drift(pins, full, ported=ported, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) == []
    assert mod.check_drift(pins, {**pins, **mod.NATIVE_COMPONENTS}, ported=ported, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []
    assert mod.check_drift(pins, {**full, "hermes/bounded-memory": "def456"}, ported=ported, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []
    assert mod.check_drift(pins, full, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []  # 未登记移植组件不放行
    # dual-engine 组件：同口径缺项 / 版本漂移 / 未登记多出都报漂移。
    dual = {"node": "24.24.0", "jarvis-node-sidecar": "1.0.0"}
    full_dual = {**pins, **mod.NATIVE_COMPONENTS, **dual}
    assert mod.check_drift(pins, full_dual, ported={}, dual=dual, frontend={}, dev_gate={}, trimmed={}, oss_face={}) == []
    assert mod.check_drift(pins, {**pins, **mod.NATIVE_COMPONENTS}, ported={}, dual=dual, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []
    assert mod.check_drift(pins, {**full_dual, "node": "22.0.0"}, ported={}, dual=dual, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []
    assert mod.check_drift(pins, full_dual, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []  # 未登记 dual 组件不放行


def test_terms_outline_chapters_only():
    text = (ROOT / "compliance" / "TERMS-OUTLINE.md").read_text(encoding="utf-8")
    assert "无法律效力" in text and "只列章节" in text
    chapters = [line for line in text.splitlines() if line[:2].rstrip(".").isdigit()]
    assert len(chapters) >= 10


def test_frontend_drift_detection():
    mod = _module()
    pins = {"fastapi": "0.1"}
    frontend = {"react-markdown": "10.1.0", "@tanstack/react-table": "8.21.3"}
    full = {**pins, **mod.NATIVE_COMPONENTS, **frontend}
    assert mod.check_drift(
        pins, full, ported={}, dual={}, frontend=frontend, dev_gate={}, trimmed={}, oss_face={}) == []
    # SBOM 缺 frontend 登记项 / 版本漂移 / 未登记多出都报漂移。
    missing = {k: v for k, v in full.items() if k != "react-markdown"}
    assert mod.check_drift(
        pins, missing, ported={}, dual={}, frontend=frontend, dev_gate={}, trimmed={}, oss_face={}) != []
    drifted = {**full, "react-markdown": "9.0.0"}
    assert mod.check_drift(
        pins, drifted, ported={}, dual={}, frontend=frontend, dev_gate={}, trimmed={}, oss_face={}) != []
    assert mod.check_drift(
        pins, full, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={}) != []


def test_trimmed_drift_detection():
    mod = _module()
    pins = {"fastapi": "0.1"}
    trimmed = {"headroom-ai": "0.46.0"}
    full = {**pins, **mod.NATIVE_COMPONENTS, **trimmed}
    assert mod.check_drift(
        pins, full, ported={}, dual={}, frontend={}, dev_gate={},
        trimmed=trimmed, oss_face={}) == []
    # SBOM 缺 trimmed 登记项 / 版本漂移 / 未登记多出都报漂移。
    missing = {k: v for k, v in full.items() if k != "headroom-ai"}
    assert mod.check_drift(
        pins, missing, ported={}, dual={}, frontend={}, dev_gate={},
        trimmed=trimmed, oss_face={}) != []
    drifted = {**full, "headroom-ai": "0.45.0"}
    assert mod.check_drift(
        pins, drifted, ported={}, dual={}, frontend={}, dev_gate={},
        trimmed=trimmed, oss_face={}) != []
    assert mod.check_drift(
        pins, full, ported={}, dual={}, frontend={}, dev_gate={},
        trimmed={}, oss_face={}) != []
