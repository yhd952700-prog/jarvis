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
    # SBOM = 194 钉 + 7 native 组件（见 license_inventory.NATIVE_COMPONENTS）。
    assert committed["count"] == len(pins)
    assert len(sbom) == len(pins) + len(mod.NATIVE_COMPONENTS)
    # 未登记如实标 UNREGISTERED，不编造许可证
    for item in committed["items"]:
        if not item["registered"]:
            assert item["license"] == "UNREGISTERED"
    md = (ROOT / "compliance" / "LICENSE-INVENTORY.md").read_text(encoding="utf-8")
    assert f"共 {len(pins)} 项" in md


def test_drift_detection():
    mod = _module()
    pins = {"fastapi": "0.1", "httpx": "0.2"}
    assert mod.check_drift(pins, {"fastapi": "0.1"}) != []  # SBOM 缺项
    assert mod.check_drift(pins, {"fastapi": "0.9", "httpx": "0.2"}) != []  # 版本漂移
    # SBOM 合成集须含 native 组件，否则按设计报缺项。
    assert mod.check_drift(pins, {**pins, **mod.NATIVE_COMPONENTS}) == []
    stale = {"items": [{"name": "fastapi", "version": "0.1"}]}
    assert mod.check_drift(pins, dict(pins), stale) != []  # 清单过期


def test_terms_outline_chapters_only():
    text = (ROOT / "compliance" / "TERMS-OUTLINE.md").read_text(encoding="utf-8")
    assert "无法律效力" in text and "只列章节" in text
    chapters = [line for line in text.splitlines() if line[:2].rstrip(".").isdigit()]
    assert len(chapters) >= 10
