"""GDPR residual guards (gdpr-check-g 20261228): wrapped/edge
second identity, encoded risk words, punctuation/encoded split
secrets, garbage-prefix hiding, shadow-duplicate text dict."""
import pytest

from src.common.compliance_value import (
    compliance_details, compliance_exact_enum_list,
    compliance_exact_id, compliance_exact_scope_list,
    compliance_exact_str_list, compliance_exact_text_dict,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_priority, compliance_risk_level,
    compliance_scope_key, compliance_stored_identity_key,
    exact_store_values)

SPLIT_SECRETS = (
    "s,k-" + "A" * 16, "s(k-" + "A" * 16, "s#k-" + "A" * 16,
    "s[k-" + "A" * 16, "s&k-" + "A" * 16,
    "&#115;k-" + "A" * 16, "%73k-" + "A" * 16,
    "\\u0073k-" + "A" * 16)






def test_punctuation_encoded_split_secret_refused():
    for secret in SPLIT_SECRETS:
        assert compliance_exact_text_or_none(
            "note " + secret + " end") is None
        assert compliance_details({"k": "note " + secret}) == {}
        assert secret not in compliance_details({secret: "v"})
    assert compliance_exact_text_or_none(
        "see docs/guide: intro, rock & roll, 100% coverage, "
        "version 1.2.3, gpt-4.1") is not None
    assert compliance_details({"k": "gpt-4.1 notes"}) == {
        "k": "gpt-4.1 notes"}




