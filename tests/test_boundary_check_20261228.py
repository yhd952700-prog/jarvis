"""boundary-check 20261228: Hughes reserved-boundary residuals.

CamelCase / percent-encoded / separator-split spellings, EN+ZH
synonyms, container padding past the scan cap, dict/bytes
declarations, and approval fields outside the canonical five
must not ride past the reserved boundary. Benign lookalikes
(buyer / paymentless / contracture) stay non-reserved.
"""
from src.common.reserved_boundary import (
    approval_reserved_operation, is_reserved_operation,
    normalize_operation, reserved_operation_in,
    rule_reserved_operation)


def test_camel_encoded_separator_spellings_are_reserved():
    for op, want in (
            ("makePayment", "payment"), ("payInvoice", "payment"),
            ("accessKey", "credential"), ("secretKey", "credential"),
            ("privateKey", "credential"), ("p.a.y.m.e.n.t", "payment"),
            ("%70ayment", "payment"), ("pay%6dent", "payment"),
            ("payment.", "payment"), ("cred\ue000ential", "credential")):
        assert reserved_operation_in(op) == want, op
        assert normalize_operation(op) == want, op
        assert is_reserved_operation(op) is True, op


def test_synonyms_en_zh_traditional_are_reserved():
    for op, want in (
            ("wire_transfer", "payment"), ("transfer_funds", "payment"),
            ("remit", "payment"), ("payout", "payment"),
            ("procurement", "purchase"), ("contracting", "contract"),
            ("expenditure", "spending"), ("password", "credential"),
            ("access_token", "credential"),
            ("打款", "payment"), ("转账", "payment"),
            ("轉賬", "payment"), ("汇款", "payment"),
            ("采购", "purchase"), ("採購", "purchase"),
            ("签约", "contract"), ("簽約", "contract"),
            ("花钱", "spending"), ("开支", "spending"),
            ("密码", "credential"), ("密碼", "credential"),
            ("私钥", "credential")):
        assert reserved_operation_in(op) == want, op
        assert is_reserved_operation(op) is True, op


def test_container_padding_dict_bytes_cannot_hide_reserved():
    assert reserved_operation_in(["x"] * 64 + ["payment"]) == "payment"
    assert reserved_operation_in({"operation": "payment"}) == "payment"
    assert reserved_operation_in(
        [{"operation": "payment"}]) == "payment"
    assert reserved_operation_in(b"payment") == "payment"
    # Oversized declaration cannot prove non-reserved: fail closed.
    assert reserved_operation_in(["x"] * 5000) is not None


def test_approval_extra_fields_and_benign_lookalikes():
    assert approval_reserved_operation(
        {"operation": "general", "tool": "pay_invoice"}) == "payment"
    assert approval_reserved_operation(
        {"operation": "general",
         "description": "make payment to vendor"}) == "payment"
    assert approval_reserved_operation(
        {"operation": "general", "category": "payment"}) == "payment"
    assert approval_reserved_operation(
        {"operation": "general",
         "args": {"password": "x"}}) == "credential"
    assert rule_reserved_operation(
        {"operation": "general",
         "tool_name": "buy_item"}) == "purchase"
    for benign in ("buyer", "paymentless", "contracture",
                   "credentialism", "read_file", "llama3:8b"):
        assert reserved_operation_in(benign) is None, benign
        assert is_reserved_operation(benign) is False, benign
    assert normalize_operation("read_file") == "read_file"
