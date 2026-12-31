"""Actor-check-f guard: synonym/non-ASCII namespace, leet reserved
and bank/pin labelled actors refuse; bare email/prose keep."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_namespace_second_actor_never_rides():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert judged_actor_or_none("alice") == "alice"
    assert judged_actor_or_none("read:docs") == "read:docs"
    assert judged_actor_or_none("llama3:8b") == "llama3:8b"
    assert judged_actor_or_none("café") == "café"
    assert judged_actor_or_none("alice密bob") == "alice密bob"
    for bad in ("account:alice", "person:alice", "identity:alice",
                "contact:alice", "operator:alice", "sender:alice",
                "author:alice", "creator:alice", "approver:alice",
                "reviewer:alice", "manager:alice", "leader:alice",
                "staff:alice", "worker:alice", "4ccount:alice",
                "human密alice", "role\U0001f600alice",
                "account密alice", "worker\U0001f600alice",
                "nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert identity_text_or_empty(bad) == "", repr(bad)


def test_labelled_bank_pin_actor_never_rides():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    for bad in ("bank_account-12345678", "account_number-12345678",
                "national_id-12345678", "ssh_key-abc123XYZ9",
                "credit-score-750", "magic.link.abc123XYZ9",
                "magic/link/abc123XYZ9", "credit.sc0re.750",
                "magic_1ink-abc123XYZ9", "bank_acc0unt-12345678",
                "pin.code.1234", "身份证号-110101199001011234",
                "alarm_code-1234", "voter-id-12345",
                "passw0rd", "s3cret", "t0ken"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert identity_text_or_empty(bad) == "", repr(bad)
    for bad in ("my pin is 1234", "信用分 750",
                "magic_1ink abc123XYZ9", "credit sc0re 750"):
        assert identity_text_or_empty(bad) == "", repr(bad)


def test_bare_email_and_prose_actor_keep():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert judged_actor_or_none("alice@example.com") == \
        "alice@example.com"
    assert identity_text_or_empty("alice@example.com") == \
        "alice@example.com"
    assert judged_actor_or_none("key1") == "key1"
    assert identity_text_or_empty("alice smith") == "alice smith"
    assert identity_text_or_empty("password manager") == \
        "password manager"
    assert identity_text_or_empty("token count is 3") == \
        "token count is 3"
    assert identity_text_or_empty("pin count is 3") == "pin count is 3"
    assert identity_text_or_empty("bank account explained") == \
        "bank account explained"
    assert identity_text_or_empty("credit score explained") == \
        "credit score explained"
    assert identity_text_or_empty("version 1.2.3") == "version 1.2.3"
