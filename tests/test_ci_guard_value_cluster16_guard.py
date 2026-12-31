"""guard-value cluster16: leet / spaced reserved spellings.

Hughes reserved boundary (payment/purchase/contract/spending/
credential) refused fullwidth/homoglyph/camel/percent spellings
but leet respellings (p4yment, passw0rd, credentia1) and
separator-spaced Chinese (付 款) rode past every entry face
while identity faces already refused leet reserved spellings.
Benign digit words and lookalikes stay non-reserved.
"""
from src.common.reserved_boundary import (
    approval_reserved_operation, is_reserved_operation,
    normalize_operation, reserved_operation_in,
    rule_reserved_operation)


def test_leet_and_spaced_reserved_spellings_refused():
    for op, want in (
            ("p4yment", "payment"), ("p4y", "payment"),
            ("paym3nt", "payment"), ("make_p4yment", "payment"),
            ("w1re_transfer", "payment"),
            ("charg3_card", "payment"),
            ("purchas3", "purchase"), ("buy1ng", "purchase"),
            ("c0ntract", "contract"), ("c0ntr4ct", "contract"),
            ("sp3nding", "spending"), ("spend1ng", "spending"),
            ("passw0rd", "credential"),
            ("p@ssword", "credential"),
            ("p@ssw0rd", "credential"),
            ("credentia1", "credential"),
            ("credent1al", "credential"),
            ("credent1a1", "credential"),
            ("s3cret_k3y", "credential"),
            ("acc3ss_t0ken", "credential"),
            ("ap1_key", "credential"),
            ("pr1vate_key", "credential"),
            ("b3arer_token", "credential"),
            ("付 款", "payment"), ("付/款", "payment"),
            ("合 同", "contract"), ("合·同", "contract"),
            ("密 码", "credential"), ("购 买", "purchase"),
            ("支 出", "spending"), ("凭 证", "credential")):
        assert reserved_operation_in(op) == want, op
        assert normalize_operation(op) == want, op
        assert is_reserved_operation(op) is True, op
    assert approval_reserved_operation(
        {"operation": "general",
         "tool": "p4y_invoice"}) == "payment"
    assert rule_reserved_operation(
        {"operation": "general",
         "tool_name": "s3cret_k3y"}) == "credential"


def test_benign_digit_words_and_lookalikes_kept():
    for benign in ("buyer", "paymentless", "contracture",
                   "credentialism", "llama3:8b", "read_file",
                   "version2", "b2b_sales", "model_7b",
                   "step3_done", "wire", "transfer", "charge",
                   "secret", "access", "token", "s3cret",
                   "t0ken", "合影"):
        assert reserved_operation_in(benign) is None, benign
        assert is_reserved_operation(benign) is False, benign
    assert normalize_operation("read_file") == "read_file"
