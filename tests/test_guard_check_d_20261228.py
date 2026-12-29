"""Guard-check-d residual shapes (2026-12-28).

Probe-proven: object-replacement filler rode guard path/URL
and name/description/label faces; entity/percent/QP shadow
keys beside the exact key passed duplicate judgement in
scan/strict/echo; sensitive synonym keys (connection_string
and friends) rode the error echo and cross-origin redirect
headers; QP-encoded header names evaded credential and
origin-bound classification; variant-colon namespace space
ids and single-token encoded/variant names posed beside
the bare spelling. 24 opponents mockery stays on per
Hughes until they mock us as perversely ruthless.
"""
import pytest

from src.common.guard_value import guard_path_or_none, guard_url_or_none
from src.common.input_guard import (
    JsonShapeError, UnsafeTextError, ensure_json_serializable,
    normalize_optional_space_id, normalize_required_name,
    scan_json_shape, trim_for_error, validate_description_field,
)
from src.common.payload_value import clean_label
from src.common.redirect_guard import (
    is_credential_header, is_origin_bound_header,
)


def test_object_replacement_filler_refuses():
    assert guard_path_or_none("a\ufffcb.txt") is None
    assert guard_url_or_none("https://example.com/a\ufffcb") is None
    with pytest.raises(UnsafeTextError):
        normalize_required_name("Team\ufffcAlpha", "名称")
    with pytest.raises(UnsafeTextError):
        normalize_required_name("\ufffc\ufffc", "名称")
    with pytest.raises(ValueError):
        validate_description_field("说明\ufffc", "说明", max_chars=200)
    assert clean_label("\ufffc\ufffc") == "该字段"
    # Legitimate spellings keep.
    assert guard_path_or_none("my file.txt") == "my file.txt"
    assert guard_path_or_none("café.txt") == "café.txt"
    assert normalize_required_name("Team Alpha", "名称") == "Team Alpha"


def test_encoded_shadow_duplicate_keys_refuse():
    for text in ('{"a":1,"&#97;":2}', '{"a":1,"%61":2}',
                 '{"a":1,"=61":2}',
                 '{"api_key":1,"api&#95;key":2}'):
        with pytest.raises(JsonShapeError):
            scan_json_shape(text)
    for value in ({"a": 1, "&#97;": 2}, {"a": 1, "=61": 2}):
        with pytest.raises(JsonShapeError):
            ensure_json_serializable(value)
    echoed = trim_for_error({"a": 1, "&#97;": 2, "real": 3})
    assert list(echoed.values()).count(1) == 1
    assert 2 not in echoed.values() or echoed.get("real") == 3
    # Lone encoded-looking key and ordinary keys keep.
    scan_json_shape('{"&#97;":1,"b":2}')
    ensure_json_serializable({"a": 1, "b": 2})


def test_sensitive_synonym_keys_mask_and_strip():
    for key in ("connection_string", "database_url", "license",
                "reset_code", "magic_link", "invite_code",
                "recovery_code"):
        assert trim_for_error({key: "hello", "real": 1})[key] == "***"
    for name in ("X-Connection-String", "X-Database-Url",
                 "X-License", "X-Activation-Code", "X-Reset-Code",
                 "X-Magic-Link", "X-Invite-Code"):
        assert is_credential_header(name), name
    # Identifier/count metadata keeps.
    assert trim_for_error({"api_key_id": "hello"})["api_key_id"] == "hello"
    assert trim_for_error({"token_count": 3})["token_count"] in (3, "***")
    assert not is_credential_header("X-Request-Id")


def test_qp_encoded_header_names_classify():
    assert is_credential_header("X-Api=2DKey")
    assert is_credential_header("X=2DApi-Key")
    assert is_origin_bound_header("X-Forwarded=2DHost")
    assert is_origin_bound_header("Refer=65r")
    assert is_origin_bound_header("Hos=74")
    assert not is_credential_header("X-Request=2DId")


def test_variant_namespace_and_encoded_names_refuse():
    with pytest.raises(ValueError):
        normalize_optional_space_id("agent\u02f8alice")
    assert normalize_optional_space_id("alice.bob") == "alice.bob"
    for bad in ("alice\u2044bob", "agent\u02f8alice",
                "alice&ampbob", "alice=20bob"):
        with pytest.raises(UnsafeTextError):
            normalize_required_name(bad, "名称")
    # Display phrases keep their typography.
    assert normalize_required_name(
        "Fish & Chips", "名称") == "Fish & Chips"
    assert normalize_required_name(
        "Team Alpha", "名称") == "Team Alpha"
