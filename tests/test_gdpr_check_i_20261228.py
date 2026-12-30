"""GDPR residual guards (gdpr-check-i 20261228): QP/variant
stock identity and scope, injection-separator identity,
leet/synonym/QP secrets, details shadow/sensitive keys,
filler body text."""
import pytest

from src.common.compliance_value import (
    compliance_category_key, compliance_details,
    compliance_exact_enum, compliance_exact_id,
    compliance_exact_scope_list, compliance_exact_text_dict,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_priority, compliance_risk_level, compliance_scope_key,
    compliance_stored_identity_key)






def test_leet_synonym_qp_secret_refused():
    for secret in ("p@ssword hunter2value",
                   "reset_code=ABC123456",
                   "reset_code ABC123456",
                   "magic_link abcdefgh12",
                   "=73k-" + "A" * 16,
                   "s3cret value12345",
                   "t0ken abcdefgh12"):
        assert compliance_exact_text_or_none(
            "note " + secret + " end") is None
        assert compliance_details({"k": "note " + secret}) == {}
    assert compliance_exact_text_or_none(
        "password manager, token count is 3, docs/guide: intro, "
        "rock & roll, 100% coverage, gpt-4.1") is not None
    assert compliance_details({"k": "gpt-4.1 notes"}) == {
        "k": "gpt-4.1 notes"}


def test_details_textdict_sensitive_shadow_keys():
    for key in ("p@ssword", "reset_code", "s3cret",
                "[password]", "my password", "token∶"):
        assert compliance_details({key: "hunter2"}) == {}
        assert compliance_details({"a": {key: "hunter2"}}) == {
            "a": {}}
        assert compliance_exact_text_dict({key: "hunter2"}) is None
    for dup in ({"name": "a", "n&#97;me": "b"},
                {"name": "a", "n=61me": "b"},
                {"name": "a", "[name]": "b"},
                {"name": "a", "name=20": "b"}):
        with pytest.raises(ValueError):
            compliance_details(dup)
        assert compliance_exact_text_dict(dup) is None
    assert compliance_details({"token_count": 3}) == {
        "token_count": 3}
    assert compliance_exact_text_dict(
        {"token_count": "3", "author": "alice"}) == {
        "token_count": "3", "author": "alice"}


def test_filler_body_text_refused():
    for filler in ("\u17b4", "\u3164", "\u2800", "\ufffc"):
        assert compliance_exact_text_or_none(
            "note " + filler + " end") is None
        with pytest.raises(ValueError):
            compliance_details({"k": "note " + filler})
    assert compliance_exact_text_or_none(
        "café notes 💻 done") is not None
