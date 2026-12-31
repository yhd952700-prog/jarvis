"""Dual-engine vendor preset core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.vendor_preset import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route vendor_presets adapter calls to the one-shot TS core."""
    import src.dual_engine.vendor_preset as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_builtin_tables_validate_clean(ts_core):
    from src.ai.vendor_presets import validate_vendor_presets

    assert validate_vendor_presets() == []


def test_validate_problems_exact_texts(ts_core):
    from src.ai.vendor_presets import validate_vendor_presets

    problems = validate_vendor_presets(
        provider_presets={
            "openai": {"label": "O", "base_url": "http://x.example",
                       "model": "", "api_key": "secret-value"},
            "unknown-x": {"label": "U", "base_url": "https://x.example",
                          "model": "m"},
        },
        compat_presets=[
            {"id": "openai", "base_url": "http://127.0.0.1:9", "model": "m"},
            {"id": "", "label": "L", "base_url": "https://x.example",
             "model": "m"},
        ],
        supported_providers=["openai"],
    )
    assert problems == [
        "预设 openai 带 api_key（预设永不带 Key）",
        "预设 openai 的 base_url 不是 https：http://x.example",
        "预设 openai 没有默认模型名",
        "预设 unknown-x 的 provider 不在 SUPPORTED_PROVIDERS 里",
        "兼容预设 id 重复：openai",
        "预设 openai 缺少 label",
        "预设 openai 的 base_url 不是 https：http://127.0.0.1:9",
        "兼容预设有空 id",
    ]


def test_api_key_value_never_crosses_ipc(ts_core):
    """Fact extraction sends key names only: a preset carrying a key
    is judged on presence; the value is not in the request params."""
    from src.ai.vendor_presets import _compat_facts, _provider_facts

    facts = _provider_facts(
        {"openai": {"label": "O", "api_key": "secret-value"}})
    facts += _compat_facts([{"id": "x", "api_key": "secret-value"}])
    assert "secret-value" not in json.dumps(facts)
    assert facts[0]["keys"] == ["label", "api_key"]


def test_register_custom_preset_roundtrip(ts_core, tmp_path, monkeypatch):
    import src.ai.vendor_presets as presets

    # B23: storage authority is the Model Hub DB table, not the legacy
    # JSON overlay (overlay is a one-time migration source only).
    monkeypatch.setenv("JARVIS_MODEL_HUB_DB", str(tmp_path / "model_hub.db"))
    overlay = tmp_path / "custom.json"
    monkeypatch.setattr(presets, "_custom_presets_path", lambda: overlay)
    candidate = presets.register_custom_preset({
        "id": " newco ", "label": " New ", "base_url": "https://x.example/v1",
        "model": "m1", "hint": "",
    })
    assert candidate["id"] == "newco"
    assert presets.load_custom_presets() == [candidate]
    assert not overlay.exists()
    with pytest.raises(ValueError, match="兼容预设 id 重复：newco"):
        presets.register_custom_preset({
            "id": "newco", "label": "N", "base_url": "https://x.example",
            "model": "m", "hint": "",
        })
    with pytest.raises(ValueError, match="预设永不带 Key"):
        presets.register_custom_preset({
            "id": "other", "label": "N", "base_url": "https://x.example",
            "model": "m", "hint": "", "api_key": "secret-value",
        })
    # Refusals never write the store.
    assert presets.load_custom_presets() == [candidate]


def test_space_mismatch_refused():
    from src.dual_engine.vendor_preset import VendorPresetRefusalError

    client = _oneshot()
    with pytest.raises(VendorPresetRefusalError) as excinfo:
        client.call(
            "validate", "global_legacy",
            {"provider_presets": [], "compat_presets": [],
             "supported_providers": [], "preset_space_id": "other-space"})
    assert excinfo.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    """No transport: validation raises, registration refuses before
    any overlay write -- never a fabricated problem list."""
    import src.ai.vendor_presets as presets
    import src.dual_engine.vendor_preset as contract
    from src.dual_engine.computer import SidecarUnavailableError

    def down_client():
        def transport(request):
            raise SidecarUnavailableError("sidecar down")

        return contract.VendorPresetClient(transport)

    monkeypatch.setattr(contract, "default_client", down_client)
    monkeypatch.setenv("JARVIS_MODEL_HUB_DB", str(tmp_path / "model_hub.db"))
    overlay = tmp_path / "custom.json"
    monkeypatch.setattr(presets, "_custom_presets_path", lambda: overlay)
    with pytest.raises(SidecarUnavailableError):
        presets.validate_vendor_presets()
    with pytest.raises(SidecarUnavailableError):
        presets.register_custom_preset({
            "id": "newco", "label": "N", "base_url": "https://x.example",
            "model": "m", "hint": "",
        })
    assert not overlay.exists()
