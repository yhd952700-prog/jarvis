"""identity-check-e: shadow/evil residual (2026-12-28)."""
import math

from src.common.identity_value import (
    display_name_or_none, fingerprint_or_none, identity_epoch_or_none,
    identity_text_or_empty, issuer_or_none, metadata_or_none,
    permission_or_none, principals_or_empty,
)
from src.workbench.agent_identity import is_jarvis_ref, resolve_agent_ref


def test_permission_shadow_one_identity():
    assert permission_or_none("ｒead:all") is None
    assert permission_or_none("read：all") is None
    assert permission_or_none("＊") is None
    assert permission_or_none("rеad:all") is None  # Cyrillic e
    assert permission_or_none("read:all") == "read:all"
    assert permission_or_none("café:read") == "café:read"


def test_identity_text_shadow_one_identity():
    assert identity_text_or_empty("ａlice") == "alice"
    assert identity_text_or_empty("аlice") == ""  # Cyrillic a
    assert identity_text_or_empty("café") == "café"
    assert identity_text_or_empty("贾维斯") == "贾维斯"
    assert principals_or_empty(["alice", "ａlice", "аlice"]) == ["alice"]
    assert display_name_or_none("Ａlice") == "Alice"
    assert display_name_or_none("аlice") is None


def test_metadata_shadow_keys_and_bounds():
    assert metadata_or_none({"a": 1, "ａ": 2}) is None
    assert metadata_or_none({"ａ": 2}) == {"a": 2}
    assert metadata_or_none({"аpi_key": "x"}) is None
    assert metadata_or_none({"a": [0] * 100000}) is None
    assert metadata_or_none({"a": {"b": [1, 2.5, "x", None, True]}}) == \
        {"a": {"b": [1, 2.5, "x", None, True]}}
    assert metadata_or_none({"a": float("nan")}) is None
    out = metadata_or_none({"a": -0.0})
    assert out == {"a": 0.0} and math.copysign(1, out["a"]) == 1


def test_fingerprint_issuer_epoch_shadow():
    assert fingerprint_or_none("ａ" * 40) == "a" * 40
    assert issuer_or_none("https://127.0.0.1/oidc") is None
    assert issuer_or_none("https://10.0.0.1/") is None
    assert issuer_or_none("https://exаmple.com") is None
    assert issuer_or_none("https://example.com/?x=1") is None
    assert issuer_or_none("https://example.com/oidc") == \
        "https://example.com/oidc"
    epoch = identity_epoch_or_none(-0.0)
    assert epoch == 0.0 and math.copysign(1, epoch) == 1


def test_resolve_shadow_and_evil_record():
    bots = [{"id": "bot1", "name": "alice"}]
    assert is_jarvis_ref("ｊarvis")
    assert resolve_agent_ref("ｂot1", bots).agent_id == "bot1"
    assert resolve_agent_ref("ａlice", bots).agent_id == "bot1"
    assert resolve_agent_ref("аlice", bots).agent_id is None
    dup = [{"id": "bot1", "name": "alice"},
           {"id": "ｂot1", "name": "alice"}]
    result = resolve_agent_ref("alice", dup)
    assert result.agent_id == "bot1" and not result.ambiguous

    class Evil(dict):
        def get(self, *args):
            raise RuntimeError("secret-xyz")

    assert resolve_agent_ref(
        "alice", [Evil(id="bot1", name="alice")]).agent_id is None
    assert resolve_agent_ref("alice", bots + [Evil()]).agent_id == "bot1"
