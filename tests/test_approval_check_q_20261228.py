"""approval-check-q: synonym non-ASCII namespace identity,
pin-is / dot-slash / leet labelled values, decision
bank/pin/ssh keys, Chinese-bracket / dot-slash vocab,
synonym shadow scope keys, leet shadow targets."""
import time

from src.common import approval_value as a


def test_synonym_nonascii_namespace_refused():
    for bad in ("account\u5bc6alice", "worker\U0001f600alice",
                "person\u5bc6alice", "manager\U0001f600alice"):
        assert a.identity_or_invalid(bad) == a.INVALID_IDENTITY
        assert a.space_id_or_none(bad) is None
        assert a.exact_token_or_empty(bad) == ""
    for good in ("alice\u5bc6bob", "mary-ann", "café", "AT&T"):
        assert a.identity_or_invalid(good) == good


def test_pin_is_dot_slash_leet_labelled_refused():
    for bad in ("my pin is 1234", "magic.link.abc123xyz",
                "magic/link/abc123xyz", "credit.sc0re.750",
                "bank.acc0unt.123456", "magic_1ink-abc123xyz",
                "credit_sc0re-750", "magic_1ink abc123xyz",
                "credit sc0re 750"):
        assert a.subject_or_none(bad) is None, bad
        assert a.targets_or_none([bad]) is None, bad
    for bad in ("magic.link.abc123xyz", "credit.sc0re.750",
                "magic_1ink-abc123xyz", "credit_sc0re-750"):
        assert a.identity_or_invalid(bad) == a.INVALID_IDENTITY
    assert a.decision_extra_or_none(
        {"note": "my pin is 1234"}) is None
    # Prose / decimal / path keeps.
    assert a.subject_or_none("pin count is 3")
    assert a.subject_or_none("bank account explained")
    assert a.subject_or_none("version 1.2.3 notes")
    assert a.subject_or_none("password manager review")
    assert a.subject_or_none("token count is 3")
    assert a.targets_or_none(["docs/guide"]) == ["docs/guide"]


def test_decision_bank_pin_ssh_keys_refused():
    for key in ("bank_account", "pin_code", "ssh_key",
                "access_key_id", "account_number",
                "national_id", "id_number"):
        assert a.decision_extra_or_none({key: "v123"}) is None
        assert a.decision_extra_or_none(
            {"x": {key: "v123"}}) is None
    assert a.decision_extra_or_none(
        {"cmd": "ls", "author": "alice", "name": "n",
         "token_count": 3, "country_code": "HK"}) == {
             "cmd": "ls", "author": "alice", "name": "n",
             "token_count": 3, "country_code": "HK"}


def test_chinese_bracket_dot_slash_vocab_reads_true_word():
    assert a.status_or_none("\u3010approved\u3011") == "approved"
    assert a.status_or_none("\u3010rejected\u3011") == "rejected"
    assert a.status_or_none("a.pproved") == "approved"
    assert a.status_or_none("appr/oved") == "approved"
    assert a.workflow_status_or_empty(
        "\u3010executed\u3011") == "executed"
    assert a.risk_level_or_none("\u3010HIGH\u3011") == "HIGH"
    assert a.risk_level_or_none("h.igh") == "HIGH"
    assert a.status_or_none("approvedx") is None
    assert a.risk_level_or_none("h.ighx") is None


def test_synonym_shadow_scope_keys_and_leet_targets():
    for key in ("account:space_id", "person:agent_id",
                "worker:space_id", "account\u5bc6space_id"):
        assert a.scope_is_valid({
            "space_id": "sp1", "agent_id": "alice",
            key: "evil"}) is False, key
    now = time.time()
    binding = {
        "session_id": "s1", "space_id": "sp1", "bot_key": "b1",
        "kind": "desktop", "fingerprint": "fp1",
        "expires_at": now + 3600, "consumed": False,
        "account:consumed": True}
    assert a.binding_record_or_none(binding) is None
    assert a.targets_or_none(["alice", "4lice"]) is None
    assert a.targets_or_none(["Alice", "alice"]) is None
    assert a.targets_or_none(
        ["mary-ann", "maryann"]) == ["mary-ann", "maryann"]
    assert a.targets_or_none(
        ["/tmp/file", "/tmp/f1le"]) == ["/tmp/f1le", "/tmp/file"]
    assert a.targets_or_none(["b", "a", "b"]) == ["a", "b"]
