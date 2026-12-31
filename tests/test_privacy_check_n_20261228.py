"""privacy-check-n: bank/pin/ssh labelled text and fields rode
the audit record / rotation metadata beside the mascot/grant/
gdpr faces that already refused them; leet shadow spent rows
were a second budget ledger beside the bare space."""
from src.common.privacy_value import (
    has_plaintext_key_field, has_secret_text_field, judged_record,
    judged_space_id, judged_spent_map)


def test_labelled_bank_pin_ssh_text_refuses_record_and_metadata():
    for text in ("bank_account-123456789", "account_number-123456789",
                 "national_id-123456789", "ssh_key-abcdef123456",
                 "my pin is 1234", "pin code 1234",
                 "bank_account: 123456789", "account number 123456789",
                 "credit-score-750", "magic_link-abcdef123456",
                 "passw0rd"):
        assert has_secret_text_field({"note": text}), text
        assert judged_record(
            {"space_id": "alice", "note": text}) is None, text
    for text in ("pin count is 3", "bank account explained",
                 "token count 5", "password manager notes",
                 "credit score explained", "weekly report",
                 "alice@example.com"):
        assert not has_secret_text_field({"note": text}), text
        assert judged_record(
            {"space_id": "alice", "note": text}) is not None, text


def test_bank_pin_pii_fields_refuse_record_and_metadata():
    for field in ("bank_account", "pin_code", "ssh_key",
                  "access_key_id", "account_number", "national_id",
                  "id_number", "bank_account_number", "voter_id",
                  "credit_score", "alarm_code", "bank-account",
                  "BankAccount", "pin-code", "sshKey"):
        assert has_plaintext_key_field({field: "x"}), field
        assert judged_record(
            {"space_id": "alice", field: "x"}) is None, field
        assert judged_record(
            {"space_id": "alice", "meta": {field: "x"}}) is None, field
    for field in ("author", "token_count", "country_code", "name"):
        assert not has_plaintext_key_field({field: "x"}), field
        assert judged_record(
            {"space_id": "alice", field: "x"}) is not None, field


def test_leet_shadow_spent_is_one_ledger():
    spent = judged_spent_map({"alice": 0.5, "4lice": 0.5}, 1.0)
    assert spent == {"alice": 1.0}
    spent = judged_spent_map({"alice": 0.5, "ALICE": 0.25}, 1.0)
    assert spent == {"alice": 0.75}
    # Separator spellings stay distinct ledgers, no squash merge.
    spent = judged_spent_map({"mary-ann": 0.5, "maryann": 0.5}, 1.0)
    assert spent == {"mary-ann": 0.5, "maryann": 0.5}
    assert judged_space_id("alice@example.com") == "alice@example.com"
    assert judged_space_id("account:alice") is None
