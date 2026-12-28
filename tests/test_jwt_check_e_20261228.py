"""JWT check E 2026-12-28: shadow/reserved identity residuals.

Fullwidth/homoglyph reserved payload keys rode beside judged
claims, reserved placeholders rode as subject/jti, shadow
sensitive metadata keys leaked, -0.0 was a second zero.
"""
import base64
import json

from src.common import token_value as tv


def _b64(obj):
    return base64.urlsafe_b64encode(
        json.dumps(obj, ensure_ascii=False).encode()
    ).rstrip(b"=").decode()


def _tok(payload, header=None):
    return ".".join([
        _b64(header or {"alg": "HS256", "typ": "JWT"}),
        _b64(payload), _b64({"s": 1})])


_BASE = {"sub": "alice", "iss": "jarvis", "aud": "jarvis",
         "exp": 9999999999, "iat": 1, "jti": "id1",
         "token_type": "access"}


def test_shadow_reserved_payload_keys_refused():
    for extra in ({"ｓｕｂ": "mallory"}, {"ѕub": "mallory"},
                  {"ＳＵＢ": "mallory"}, {"𝐬𝐮𝐛": "mallory"},
                  {"ｅｘｐ": 99999999999}, {"rоles": ["admin"]},
                  {"ｍｅｔａｄａｔａ": {"kind": "human"}},
                  {"kind": "human", "kіnd": "admin"}):
        payload = dict(_BASE)
        payload.update(extra)
        assert tv.judged_jwt_payload(_tok(payload), "HS256") is None, extra
    assert tv.judged_jwt_payload(_tok(_BASE), "HS256") is not None
    ok = dict(_BASE, café="团队")
    assert tv.judged_jwt_payload(_tok(ok), "HS256") is not None


def test_reserved_subject_and_jti_refused():
    for bad in ("null", "ｎｕｌｌ", "none", "undefined", "n/a",
                "global_legacy", "__unassigned__", "role:admin",
                "principal:alice", "аlice"):
        assert tv.subject_or_none(bad) is None, bad
        assert tv.jti_or_none(bad) is None, bad
    # Compatibility spellings are one identity, not a second.
    assert tv.subject_or_none("ａｌｉｃｅ") == "alice"
    assert tv.subject_or_none("café 团队") == "café 团队"
    assert tv.subject_or_none("null corp") == "null corp"
    assert tv.jti_or_none("ｉｄ１") == "id1"


def test_shadow_claim_labels_refused():
    assert tv.claim_list_clean(["admin", "аdmin"]) == ["admin"]
    assert tv.claim_list_clean(["ａｄｍｉｎ"]) == ["admin"]
    try:
        tv.claim_list_or_raise(["аdmin"], "roles")
    except ValueError:
        pass
    else:
        raise AssertionError("homoglyph role minted")
    assert tv.issuer_or_raise("ｊａｒｖｉｓ") == "jarvis"


def test_shadow_sensitive_metadata_keys_dropped():
    for key in ("ｐａｓｓｗｏｒｄ", "pаssword", "ａｐｉ＿ｋｅｙ",
                "ｓｅｃｒｅｔ", "password"):
        cleaned = tv.metadata_clean({key: "hunter2value",
                                     "kind": "human"})
        assert cleaned == {"kind": "human"}, (key, cleaned)
        info = tv.cleaned_jwt_info({key: "hunter2value",
                                    "sub": "alice"})
        assert info == {"sub": "alice"}, (key, info)
    # Shadow duplicate metadata keys: one identity only.
    cleaned = tv.metadata_clean({"kind": "human", "kіnd": "admin"})
    assert cleaned == {"kind": "human"}


def test_metadata_negative_zero_normalised():
    cleaned = tv.metadata_clean({"x": -0.0})
    assert json.dumps(cleaned) == '{"x": 0.0}'
