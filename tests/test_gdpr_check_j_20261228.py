"""GDPR residual guards (gdpr-check-j 20261228): case stock
identity/category, overlay/variant stock identity/category,
variant-separator shadow vocab, lone shadow details keys."""
import pytest

from src.common.compliance_value import (
    compliance_category_key, compliance_details,
    compliance_exact_enum, compliance_exact_scope_list,
    compliance_exact_text_dict, compliance_priority,
    compliance_risk_level, compliance_scope_key,
    compliance_stored_identity_key)








def test_lone_shadow_details_keys_refused():
    for key in ("[name]", "name\u2022", "«name»", "(name)",
                "name。"):
        with pytest.raises(ValueError):
            compliance_details({key: "a"})
        with pytest.raises(ValueError):
            compliance_details({"a": {key: "a"}})
        assert compliance_exact_text_dict({key: "a"}) is None
    assert compliance_details(
        {"name": "a", "my-key": "b", "café": "c",
         "token_count": 3}) == {
        "name": "a", "my-key": "b", "café": "c",
        "token_count": 3}
    assert compliance_exact_text_dict(
        {"name": "a", "author": "alice"}) == {
        "name": "a", "author": "alice"}
