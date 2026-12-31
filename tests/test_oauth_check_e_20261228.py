"""oauth-check-e guards: reserved placeholder identities,
shadow duplicate dict keys, garbage pending clock.

Probe-proven 2026-12-28 (temp-only): client_id/secret_ref/
secret_name/pending preset+protocol accepted null/none/
undefined/n/a/global_legacy/role:admin (incl. fullwidth) as
real identities; token_payload crashed on an evil str key
and silently ignored exact+shadow duplicate fields (pending
record and custom config dict likewise); a fullwidth
client_secret_ref was stored raw as a second SecretStore
identity; pending_created accepted NaN/inf ``now`` so the
future/TTL check never fired; pending custom punctuation
keys rode in both spellings as two keys.
"""
from src.common.oauth_value import (
    client_id_or_none, declared_list_or_none,
    pending_created_or_none, pending_record_or_none,
    secret_name_or_none, secret_ref_or_none,
    token_payload_judged,
)

RESERVED = ["null", "None", "NULL", "undefined", "n/a",
            "global_legacy", "__unassigned__", "role:admin",
            "principal:alice", "ｎull", "ｇlobal_legacy"]
VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"


def test_reserved_placeholder_identities_refuse():
    for value in RESERVED:
        assert client_id_or_none(value) is None, value
        assert secret_ref_or_none(value) is None, value
        assert secret_name_or_none(value) is None, value
    # legitimate identities keep working, incl. accents/CJK
    assert client_id_or_none("café-client") == "café-client"
    assert client_id_or_none("客户端1") == "客户端1"
    assert secret_ref_or_none("openai-key-1") == "openai-key-1"
    # OIDC response_type "none" is a declaration, not identity
    assert declared_list_or_none(["code", "none"]) == ["code", "none"]


def test_pending_reserved_identity_fields_refuse():
    for key in ("preset_id", "protocol", "client_id"):
        record = {"verifier": VERIFIER, "created_at": 1000.0,
                  key: "null"}
        assert pending_record_or_none(record, 2000.0) is None, key
    ok = {"verifier": VERIFIER, "created_at": 1000.0,
          "preset_id": "chatgpt", "protocol": "oauth"}
    assert pending_record_or_none(ok, 2000.0) is not None


def test_pending_created_garbage_now_refuses():
    for now in (float("nan"), float("inf"), float("-inf"),
                True, "2000", None):
        assert pending_created_or_none(1000.0, now) is None, now
    assert pending_created_or_none(1000.0, 2000.0) == 1000.0
    assert pending_created_or_none(3000.0, 2000.0) is None


class _EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("hook")
    __hash__ = str.__hash__


def test_token_payload_evil_and_shadow_keys_refuse():
    assert token_payload_judged(
        {_EvilStr("access_token"): "tok123456"}) is None
    shadow_dup = {"access_token": "tok123456",
                  "ａccess_token": "evil123456"}
    assert token_payload_judged(shadow_dup) is None
    shadow_refresh = {"access_token": "tok123456",
                      "refresh_token": "ref123456",
                      "ｒefresh_token": "evilref1"}
    assert token_payload_judged(shadow_refresh) is None
    # unknown exact fields still pass through the whitelist
    ok = {"access_token": "tok123456", "expires_in": 3600}
    assert token_payload_judged(ok)["access_token"] == "tok123456"


def test_pending_shadow_duplicate_keys_refuse():
    record = {"verifier": VERIFIER, "created_at": 1000.0,
              "preset_id": "chatgpt", "ｐreset_id": "evil"}
    assert pending_record_or_none(record, 2000.0) is None
    evil = {_EvilStr("verifier"): VERIFIER, "created_at": 1000.0}
    assert pending_record_or_none(evil, 2000.0) is None
    punct = {"verifier": VERIFIER, "created_at": 1000.0,
             "custom": {"!!!": 1, "！！！": 2}}
    assert pending_record_or_none(punct, 2000.0) is None


def test_custom_dict_shadow_keys_and_secret_ref_canonical():
    from src.model_hub.oauth import custom_config_from_dict
    base = {"name": "x",
            "authorization_url": "https://example.com/auth",
            "token_url": "https://example.com/token",
            "client_id": "cid",
            "redirect_uri": "https://example.com/cb",
            "scopes": ["openid"]}
    cfg = custom_config_from_dict(
        {**base, "client_secret_ref": "ｓecret1"})
    assert cfg.client_secret_ref == "secret1"
    try:
        custom_config_from_dict({**base, "ｎame": "evil"})
    except Exception:
        pass
    else:
        raise AssertionError("shadow duplicate name accepted")
