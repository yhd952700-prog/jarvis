"""NVIDIA 三类登记：garak 开发期、Nemotron 选项、技能逐件。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_nemotron_provider_option_registered_unverified():
    from src.model_gateway.provider_normalization import normalize_provider_id
    from src.model_hub.service import KNOWN_ADAPTER_TYPES, provider_defaults
    from src.ai.vendor_presets import find_preset

    assert normalize_provider_id("Nemotron") == "nvidia"
    assert "nvidia" in KNOWN_ADAPTER_TYPES
    assert provider_defaults("nvidia") == (
        "openai_chat", "https://integrate.api.nvidia.com/v1")
    preset = find_preset("nvidia_nemotron")
    assert preset["base_url"] == "https://integrate.api.nvidia.com/v1"
    assert preset["model"] == "nvidia/nemotron-3-super-120b-a12b"
    assert "未验证" in preset["label"]


def test_garak_dev_only_pinned_and_registered():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"garak==0.18.0"' in pyproject
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: garak" in registry
    assert "shipped: false" in registry.split("name: garak", 1)[1][:300]
