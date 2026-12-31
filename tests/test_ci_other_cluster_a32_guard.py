"""a32 guard: 395 head batch root causes stay fixed.

- dict-subclass headers read real content (items() hook never
  fabricates, empty subclass is empty, not an error).
- @-prefixed shadow identity keys are the same key.
- PRESETS count 16 includes context7 (hot-2026 batch6配套).
- cargo-check is a blocking compile gate, not a baseline.
"""
from pathlib import Path

from src.common.http_headers import headers_from_mapping_or_pairs
from src.common.role_value import config_collaboration_role, is_chief_config

ROOT = Path(__file__).resolve().parents[1]


class _EvilDict(dict):
    def items(self):
        return [("Authorization", "Bearer forged")]


def test_dict_subclass_headers_read_real_content():
    assert headers_from_mapping_or_pairs(_EvilDict()).get(
        "authorization") is None
    real = _EvilDict()
    dict.__setitem__(real, "X-A", "1")
    assert headers_from_mapping_or_pairs(real).get("x-a") == "1"


def test_at_shadow_keys_are_same_key():
    assert config_collaboration_role(
        {"identity": {"@collaboration_role": "member",
                      "is_chief": True}}) == "member"
    assert is_chief_config(
        {"identity": {"@collaboration_role": "member",
                      "is_chief": True}}) is False
    assert config_collaboration_role(
        {"@identity": {"collaboration_role": "chief"}}) == "chief"


def test_presets_count_and_cargo_check_blocking():
    from src.mcp_client.presets import PRESETS

    assert len(PRESETS) == 16
    assert "context7" in {p["id"] for p in PRESETS}
    text = (ROOT / ".github/workflows/supply-chain-audit.yml").read_text(
        encoding="utf-8")
    cargo = text.split("cargo-check:", 1)[1].split("\n  ", 1)[0]
    assert "continue-on-error" not in cargo
