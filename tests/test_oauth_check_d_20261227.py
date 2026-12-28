"""check-d guards: shadow/invisible/consistency residual.

Probe-first (temp dir): fullwidth/homoglyph client identity is a
second identity, fullwidth reserved authorize param rides, split
sensitive value rides extra/error, giant int timeout/pending crash float(),
pending space redirect + custom alias, percent-encoded sensitive
endpoint, shadow scope/declared duplicates.
"""
import time

from src.common import oauth_value as o

SECRET_TAIL = "abcdefghijklm" + "nopqrstuvwxyz0123456789"


def test_identity_canonical_shadow_refused():
    assert o.client_id_or_none("ｃｌｉｅｎｔ１") == "client1"
    assert o.client_id_or_none("cliеnt") is None  # cyrillic e
    assert o.client_id_or_none("!!!") is None
    assert o.client_id_or_none("ab\u2800c") is None
    assert o.client_id_or_none("ab\u3164c") is None
    assert o.client_id_or_none("café-client") == "café-client"
    assert o.secret_ref_or_none("ｋｅｙ１") == "key1"
    assert o.secret_name_or_none("!!!") is None


def test_scopes_declared_shadow_duplicates():
    assert o.scopes_judged(["read", "ｒｅａｄ"]) is None
    assert o.scopes_judged(["ｒｅａｄ", "write"]) == ["read", "write"]
    assert o.declared_list_or_none(["code", "ｃｏｄｅ"]) == ["code"]
    assert o.discovery_scopes_cleaned(["read", "ｒｅａｄ"]) == ["read"]


def test_extra_reserved_shadow_and_split_secret():
    assert o.extra_params_judged({"ｓｔａｔｅ": "x"}) is None
    assert o.extra_params_judged({"prompt": "a", "ｐｒｏｍｐｔ": "b"}) is None
    assert o.extra_params_judged(
        {"hint": f"sk- {SECRET_TAIL}"}) is None
    assert o.extra_params_judged({"ｐｒｏｍｐｔ": "consent"}) == {
        "prompt": "consent"}


def test_error_and_scope_split_secret():
    assert "sk-" not in o.error_message_or_default(
        f"failed sk- {SECRET_TAIL}")
    payload = o.token_payload_judged({
        "access_token": "tok123456", "token_type": "Ｂearer",
        "scope": "read ｒｅａｄ"})
    assert payload["token_type"] == "Bearer"
    assert payload["scope"] == "read"
    payload = o.token_payload_judged({
        "access_token": "tok123456", "scope": f"sk- {SECRET_TAIL}"})
    assert payload["scope"] is None


def test_giant_int_no_crash():
    assert o.timeout_or_none(10 ** 400) is None
    assert o.pending_created_or_none(10 ** 400, time.time()) is None
    assert o.timeout_or_none(30) == 30.0


def test_pending_record_judged_copy():
    now = time.time()
    rec = {"verifier": "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", "created_at": now,
           "redirect_uri": "https://ex ample.com/cb",
           "custom": {"a": {"b": 1}}, "ownership": {"space_id": "s1"}}
    assert o.pending_record_or_none(rec, now) is None
    rec["redirect_uri"] = "https://example.com/cb"
    out = o.pending_record_or_none(rec, now)
    assert out is not None
    assert out["custom"] == {"a": {"b": 1}}
    assert out["custom"] is not rec["custom"]
    assert out["custom"]["a"] is not rec["custom"]["a"]
    rec["custom"] = {"note": f"sk- {SECRET_TAIL}"}
    assert o.pending_record_or_none(rec, now) is None

    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError("hook")

        __hash__ = str.__hash__

    evil = {EvilStr("verifier"): "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk", "created_at": now}
    assert o.pending_record_or_none(evil, now) is None


def test_endpoint_shadow_and_encoded_secret():
    assert o.endpoint_text_or_none(
        "https://ｅｘａｍｐｌｅ.com/cb") is None
    assert o.endpoint_text_or_none(
        f"https://example.com/cb?x=sk%2D{SECRET_TAIL}") is None
    assert o.endpoint_text_or_none(
        "https://example.com/cb") == "https://example.com/cb"
