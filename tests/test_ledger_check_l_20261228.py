"""Ledger check L guards (2026-12-28).

Residual shapes after ledger a-h / expense a-h judged faces:
wrapped/leet vocab read unknown (legacy type/source/pricing
rows silently dropped), wrapped/variant/labelled path
segments rode, labelled PII/bank/pin text rode reason /
stored / detail values, bank/pin/ssh detail keys rode, and
bare-email detail values / export names were refused while
the account face keeps bare email.
"""
from src.common.ledger_value import (
    account_type_or_none, expense_source_or_none,
    ledger_detail_or_none, ledger_path_or_none,
    ledger_pricing_status_or_none, ledger_reason_text,
    name_for_export, stored_text_or_empty)


def test_wrapped_leet_vocab_reads_true_word():
    assert account_type_or_none("[asset]") == "asset"
    assert account_type_or_none("4sset") == "asset"
    assert account_type_or_none("asset。") == "asset"
    assert account_type_or_none("«income»") == "income"
    assert account_type_or_none("banana") is None
    assert expense_source_or_none("[manual]") == "manual"
    assert expense_source_or_none("m4nual") == "manual"
    assert expense_source_or_none("0cr") == "ocr"
    assert expense_source_or_none("banana") is None
    assert ledger_pricing_status_or_none("[priced]") == "priced"
    assert ledger_pricing_status_or_none("pr1ced") == "priced"
    assert ledger_pricing_status_or_none("unkn0wn") == "unknown"
    assert ledger_pricing_status_or_none("banana") is None


def test_path_segments_wrapped_variant_labelled_refuse():
    assert ledger_path_or_none("docs/[alice].txt") is None
    assert ledger_path_or_none("docs/alice•bob.txt") is None
    assert ledger_path_or_none(
        "docs/身份证号-110101199001011234.txt") is None
    assert ledger_path_or_none(
        "docs/magic_link-abc123.txt") is None
    assert ledger_path_or_none(
        "docs/my pin is 1234.txt") is None
    assert ledger_path_or_none("docs/notes.txt") == \
        "docs/notes.txt"
    assert ledger_path_or_none("docs/café.txt") == \
        "docs/café.txt"
    assert ledger_path_or_none(
        "docs/password-manager.txt") == \
        "docs/password-manager.txt"
    assert ledger_path_or_none(
        "docs/password manager notes.txt") == \
        "docs/password manager notes.txt"
    assert ledger_path_or_none("/tmp/backup-1") == \
        "/tmp/backup-1"


def test_labelled_text_refuses_reason_stored_detail():
    assert ledger_reason_text("信用分 750") is None
    assert ledger_reason_text("magic_link-abc123") is None
    assert ledger_reason_text("pin code 1234") is None
    assert ledger_reason_text("my pin is 1234") is None
    assert ledger_reason_text("failed: timeout") == \
        "failed: timeout"
    assert ledger_reason_text("token count 5") == \
        "token count 5"
    assert ledger_reason_text("pin count") == "pin count"
    assert stored_text_or_empty(
        "身份证号-110101199001011234") == ""
    assert stored_text_or_empty("magic_link-abc123") == ""
    assert stored_text_or_empty("ok text") == "ok text"
    assert ledger_detail_or_none(
        {"note": "身份证号-110101199001011234"}) is None
    assert ledger_detail_or_none(
        {"note": "magic_link-abc123"}) is None
    assert ledger_detail_or_none(
        {"note": "信用分 750"}) is None
    assert ledger_detail_or_none(
        {"note": "pin count"}) == {"note": "pin count"}


def test_detail_bank_pin_ssh_keys_refuse():
    assert ledger_detail_or_none({"pin_code": "1234"}) is None
    assert ledger_detail_or_none(
        {"bank_account": "6222"}) is None
    assert ledger_detail_or_none({"ssh_key": "x"}) is None
    assert ledger_detail_or_none(
        {"access_key_id": "x"}) is None
    assert ledger_detail_or_none(
        {"author": "a", "token_count": 5,
         "country_code": "CN", "name": "n"}) == \
        {"author": "a", "token_count": 5,
         "country_code": "CN", "name": "n"}


def test_bare_email_detail_and_export_keep():
    assert ledger_detail_or_none(
        {"author": "alice@example.com"}) == \
        {"author": "alice@example.com"}
    assert name_for_export("alice@example.com") == \
        "alice@example.com"
    assert name_for_export("Cash") == "Cash"
