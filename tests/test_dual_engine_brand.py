"""Dual-engine 188A: brand judgement TS sole authority.

The brand verdicts (settings dict-or-empty selection, name
whitespace-collapse + empty/cap validation, custom/default
source + customized + lockup-form selection, english-name
choice) live only in sidecar/src/brand-judgement.ts; src/brand.py
is a thin adapter extracting typed facts. Names never cross IPC.
Core unavailable fails closed.
"""
from __future__ import annotations

import json

import pytest


@pytest.fixture
def isolated_settings(tmp_path, monkeypatch):
    settings_file = tmp_path / "workspace_settings.json"
    monkeypatch.setenv("JARVIS_WORKSPACE_SETTINGS_FILE", str(settings_file))
    return settings_file


def test_brand_contract_envelope_and_space_guard():
    from src.dual_engine import brand_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "brand_judgement", contract.GLOBAL_SPACE, {"phase": "resolve"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.BrandContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_resolve_and_set_through_ts_core(isolated_settings):
    from src.brand import resolve_brand, set_workspace_name

    assert resolve_brand()["lockup"] == "Jarvis · 贾维斯"
    assert resolve_brand()["customized"] is False
    result = set_workspace_name("  阿  强 ", " Ah   Qiang ")
    assert result["name_zh"] == "阿 强"
    assert result["name_en"] == "Ah Qiang"
    assert result["lockup"] == "Ah Qiang · 阿 强"
    assert result["customized"] is True
    assert json.loads(isolated_settings.read_text(encoding="utf-8")) == {
        "name_en": "Ah Qiang",
        "name_zh": "阿 强",
    }
    only_zh = set_workspace_name("阿强", "   ")
    assert only_zh["name_en"] == "阿强"
    assert only_zh["lockup"] == "阿强"


def test_clean_name_validation_messages(isolated_settings):
    from src.brand import set_workspace_name

    with pytest.raises(ValueError, match="中文名 不能为空"):
        set_workspace_name("   ")
    with pytest.raises(ValueError, match="中文名 最多 40 个字"):
        set_workspace_name("x" * 41)
    with pytest.raises(ValueError, match="英文名 最多 80 个字"):
        set_workspace_name("阿强", "y" * 81)
    with pytest.raises(ValueError, match="中文名 必须是文字"):
        set_workspace_name(123)  # type: ignore[arg-type]
    assert not isolated_settings.exists()


def test_load_settings_selection(isolated_settings):
    from src.brand import load_workspace_settings, resolve_brand

    isolated_settings.write_text("{ not json", encoding="utf-8")
    assert load_workspace_settings() == {}
    isolated_settings.write_text('["not", "a", "dict"]', encoding="utf-8")
    assert load_workspace_settings() == {}
    isolated_settings.write_text(
        json.dumps({"name_zh": "阿强"}), encoding="utf-8")
    assert load_workspace_settings() == {"name_zh": "阿强"}
    resolved = resolve_brand()
    assert resolved["name_zh"] == "阿强"
    assert resolved["name_en"] == "Jarvis"
    assert resolved["customized"] is True


def test_names_never_cross_ipc(isolated_settings, monkeypatch):
    import src.dual_engine.brand_judgement as contract
    from src.brand import resolve_brand, set_workspace_name

    seen = []
    real = contract.resident_test_client()

    class Spy:
        def call(self, method, space_id, params=None):
            seen.append(json.dumps(params, ensure_ascii=False))
            return real.call(method, space_id, params)

    monkeypatch.setattr(contract, "default_client", lambda: Spy())
    set_workspace_name("秘密名字", "Secret Name")
    resolve_brand()
    assert seen
    for payload in seen:
        assert "秘密名字" not in payload
        assert "Secret" not in payload
        assert "贾维斯" not in payload
        assert "Jarvis" not in payload


def test_core_unavailable_fails_closed(isolated_settings, monkeypatch):
    import src.dual_engine.brand_judgement as contract
    from src.brand import resolve_brand, set_workspace_name

    class Down:
        def call(self, method, space_id, params=None):
            raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(contract.SidecarUnavailableError):
        resolve_brand()
    with pytest.raises(contract.SidecarUnavailableError):
        set_workspace_name("阿强")
    assert not isolated_settings.exists()
