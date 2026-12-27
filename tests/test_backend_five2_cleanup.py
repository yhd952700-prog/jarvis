"""Backend five-fusion batch2 shard D: B-13 normalization residue +
Memory legacy retirement guards.

Single provider-id authority is
``src.model_gateway.provider_normalization.normalize_provider_id``;
the three former hand-folded sites must consume it, and the retired
Memory System legacy store must not come back.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_provider_defaults_canonicalizes_aliases():
    from src.model_hub.service import ADAPTER_DEFAULTS, provider_defaults

    # Alias / separator / case variants resolve through the one core.
    assert provider_defaults("google_gemini") == (
        "gemini_generate", "https://generativelanguage.googleapis.com")
    assert provider_defaults("Gemini") == provider_defaults("google")
    assert provider_defaults(" LM-Studio ") == (
        "openai_chat", "http://127.0.0.1:1234/v1")
    # Unknown adapter keeps the documented generic fallback.
    assert provider_defaults("nope-unknown") == ("openai_chat", None)
    assert provider_defaults(None) == ("openai_chat", None)
    # Defaults table is keyed by canonical ids only.
    from src.model_gateway.provider_normalization import (
        CANONICAL_PROVIDER_IDS)
    assert set(ADAPTER_DEFAULTS) <= set(CANONICAL_PROVIDER_IDS)


def test_known_adapter_and_key_alias_tables_normalize():
    from src.ai.providers import PROVIDER_KEY_ALIASES
    from src.model_gateway.provider_normalization import (
        CANONICAL_PROVIDER_IDS, normalize_provider_id)
    from src.model_hub.service import KNOWN_ADAPTER_TYPES

    for adapter in KNOWN_ADAPTER_TYPES:
        assert normalize_provider_id(adapter) in CANONICAL_PROVIDER_IDS
    assert set(PROVIDER_KEY_ALIASES) <= set(CANONICAL_PROVIDER_IDS)


def test_discovery_is_local_uses_normalization():
    from src.model_hub.discovery import discover_models

    # "LM-Studio" alias-folded to lm_studio: private LAN allowed to
    # reach transport (which we stub to fail), not SSRF-blocked.
    from src.model_hub.oauth import OAuthTransportError

    def failing_transport(*a, **k):
        raise OAuthTransportError("stub")

    result = discover_models(
        protocol="openai_chat", base_url="http://192.168.1.50:1234/v1",
        provider_type="LM-Studio", transport=failing_transport,
        validate_target=None)
    assert result["error"]["code"] != "ssrf_blocked"
    # Unknown provider type is not local: private LAN stays blocked.
    blocked = discover_models(
        protocol="openai_chat", base_url="http://192.168.1.50:1234/v1",
        provider_type="totally-unknown", transport=failing_transport,
        validate_target=None)
    assert blocked["error"]["code"] == "ssrf_blocked"


def test_fetch_model_list_alias_and_unknown():
    from src.ai.model_discovery import fetch_model_list

    # Unknown provider fails closed as unsupported, no request made.
    result = fetch_model_list("totally-unknown", "https://example.com/v1")
    assert result["ok"] is False
    assert result["reason"] == "unsupported"
    assert result["manual"] is True


def test_no_hand_folded_provider_sites_remain():
    for rel in ("src/model_hub/service.py", "src/model_hub/discovery.py",
                "src/ai/model_discovery.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "normalize_provider_id" in src, rel
    service = (ROOT / "src/model_hub/service.py").read_text(encoding="utf-8")
    assert '.strip().lower()' not in service.split("def provider_defaults")[1].split("def ")[0]
    discovery = (ROOT / "src/model_hub/discovery.py").read_text(
        encoding="utf-8")
    assert "(provider_type or proto).strip" not in discovery
    ai_disc = (ROOT / "src/ai/model_discovery.py").read_text(encoding="utf-8")
    assert '(provider or "").strip().lower()' not in ai_disc


def test_memory_system_legacy_store_retired():
    for rel in ("src/knowledge/memory_system.py", "src/knowledge/db.py",
                "src/knowledge/contracts.py"):
        assert not (ROOT / rel).exists(), rel
    from src.knowledge.authority import KNOWLEDGE_STORES
    assert "memory_system_legacy" not in {s["id"] for s in KNOWLEDGE_STORES}
    import src.knowledge.memory as memory_mod
    assert not hasattr(memory_mod, "MemoryService")
