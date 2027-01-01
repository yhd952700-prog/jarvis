"""ci-red6 true-defect regressions (CI 53134058037).

Canonical system ids occasionally tripped labelled/secret
heuristics; grouped ID numbers were detected but not redacted.
"""
from src.common.approval_value import identity_or_invalid
from src.common.profile_value import registry_or_none
from src.common.redaction import pii_violations, redact_pii_text

# Sampled minted ids that the heuristics used to refuse.
BAD_HEX = "ce7387b9c0f848e4"


def test_canonical_company_space_ids_accepted():
    assert registry_or_none("company_id", f"co-{BAD_HEX}") == f"co-{BAD_HEX}"
    assert registry_or_none("space_id", f"sp-{BAD_HEX}") == f"sp-{BAD_HEX}"
    assert identity_or_invalid(f"sp-{BAD_HEX}") == f"sp-{BAD_HEX}"
    assert identity_or_invalid(f"co-{BAD_HEX}") == f"co-{BAD_HEX}"


def test_grouped_id_redacted_despite_checksum_typo():
    out = redact_pii_text("110101 19900307 4512")
    assert "110101" not in out
    assert "身份证" in pii_violations("110101 19900307 4512")
    # Bare contiguous bad-checksum string is not masked as an ID.
    assert "110101199003074512" in redact_pii_text("110101199003074512")
