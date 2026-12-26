"""pii-check guards: docs/PII-CHECK-20261226.md"""
import pytest

from src.common.redaction import pii_violations, redact_pii_obj, redact_pii_text
from src.knowledge import pii as kp
from src.knowledge.security import KnowledgeSecurityPolicy as Gate


def test_common_phone_id_bank_shapes():
    for raw, secret in [
        ("008613800138000", "13800138000"),
        ("138.0013.8000", "138.0013.8000"),
        ("１３８００１３８０００", "１３８"),
        ("id 110105 1949 1231 002X end", "110105"),
        ("card 4111.1111.1111.1111", "4111.1111"),
        ("iban DE89 3704 0044 0532 0130 00", "DE89"),
    ]:
        out = redact_pii_text(raw)
        assert secret not in out, raw
        assert pii_violations(raw), raw
        assert pii_violations(out) == [], raw
    # invalid IBAN checksum is not masked as a bank account
    assert "DE88" in redact_pii_text("iban DE88 3704 0044 0532 0130 00")


def test_common_labelled_passport_address_and_email_violation():
    out = redact_pii_text("护照号：E12345678，地址：广东省深圳市南山区科技路123号，邮箱 fred@example.com")
    for secret in ("E12345678", "科技路123号", "fred@example.com"):
        assert secret not in out
    assert "邮箱" in pii_violations("fred@example.com")
    assert "护照" in pii_violations("护照 E12345678")
    assert pii_violations(out) == []


def test_common_obj_numeric_values_and_keys():
    out = redact_pii_obj({
        "contact": 13800138000,
        "note": 4242424242424242,
        "passport_no": "E12345678",
        "address": "广东省深圳市南山区科技路123号",
        "full_name": "张三",
        "headphones": "Sony",
        b"13800138000": "x",
        ("13900139000",): "y",
        13700137000.0: "z",
        "count": 3,
    })
    blob = repr(out)
    for secret in ("13800138000", "E12345678", "科技路", "张三", "13900139000", "13700137000", "4242424242424242"):
        assert secret not in blob
    assert out["headphones"] == "Sony"
    assert out["count"] == 3


def test_knowledge_shapes_and_name_hyphen():
    for raw, secret in [
        ("138 0013 8000", "138 0013"),
        ("110101 19900307 4512", "110101"),
        ("3782 822463 10005", "3782"),
        ("地址：广东省深圳市南山区科技路123号。", "科技路123号"),
        ("护照号 E12345678", "E12345678"),
        ("Name: Mary-Jane Watson", "Mary-Jane Watson"),
        ("Dr. Smith-Jones called", "Smith-Jones"),
    ]:
        assert secret not in kp.redact_text(raw), raw


def test_knowledge_shape_judgement_and_bare_string_policy():
    assert kp.detect_pii(None)["detected"] is False
    assert kp.detect_pii(["13800138000"])["detected"] is False
    assert kp.redact_text(13800138000) == ""
    assert kp.redact_text(b"13800138000") == "[REDACTED]"
    policy = kp.KnowledgeSecurityPolicy(allowed_operations="read", allowed_users="alice")
    assert policy.check_operation("read", "alice") is True
    assert policy.check_operation("rea", "a") is False
    assert policy.check_operation(["read"], "alice") is False
    # garbage redact flag fails closed (still redacts); only exact False disables
    assert "13800138000" not in kp.KnowledgeSecurityPolicy(redact_pii="false").redact_text("13800138000")
    with pytest.raises(TypeError):
        kp.set_knowledge_security_policy(object())
    assert "13800138000" not in kp.redact_text("13800138000")  # old policy retained


def test_gate_policy_judgement_and_audit_redaction(caplog):
    gate = Gate(allowed_users="alice")
    assert gate.validate_retrieval("alice", [])["allowed"] is True
    assert gate.validate_retrieval("a", [])["allowed"] is False
    assert "13800138000" not in Gate(redact_pii="false").filter_content("13800138000")
    assert "13800138000" not in Gate().filter_content(["13800138000"])
    with caplog.at_level("INFO"):
        gate.audit_security_event({"phone": "13800138000", "event": "retrieval"})
    assert "13800138000" not in caplog.text
