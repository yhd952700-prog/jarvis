"""GDPR residual guards (gdpr-check-f 20261228): namespace second
identity, Windows-alias ids, fullwidth/enclosing risk words,
separator-split secrets in body/details."""
import pytest

from src.common.compliance_value import (
    compliance_details, compliance_exact_id,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_priority, compliance_risk_level)

SPLIT_SECRETS = (
    "sk/-" + "A" * 16, "s.k-" + "A" * 16, "sk·-" + "A" * 16,
    "ghp/." + "A" * 16, "sk_-" + "A" * 16)




def test_alias_and_path_ids_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "alice.",
                "alice:ads", "a/b", "a\\b", "../alice",
                "agent:alice"):
        assert compliance_exact_id(bad) is None
    for good in ("550e8400-e29b-41d4-a716-446655440000", "A.5.1",
                 "CC6.1", "data_minimization", "pending", "café"):
        assert compliance_exact_id(good) == good




def test_separator_split_secret_refused():
    for secret in SPLIT_SECRETS:
        assert compliance_exact_text_or_none(
            "note " + secret + " end") is None
        assert compliance_details({"k": "note " + secret}) == {}
        assert compliance_details({secret: "v"}) == {} or \
            secret not in compliance_details({secret: "v"})
    # Legitimate separator text keeps.
    assert compliance_exact_text_or_none(
        "see docs/guide: intro, version 1.2.3") is not None
    assert compliance_details({"k": "gpt-4.1 notes"}) == {
        "k": "gpt-4.1 notes"}
