"""approval-check-i guards (h takeover): shadow identity / split secret /
noncharacter / reserved / consistency shapes not judged in a-g."""
import time
import unicodedata

from src.common.approval_value import (
    INVALID_IDENTITY, action_or_none, approval_id_or_none,
    binding_record_or_none, decision_extra_or_none,
    exact_token_or_empty, identity_or_invalid, risk_level_or_none,
    rule_record_or_none, scope_is_valid, space_id_or_none,
    status_or_none, subject_or_none, targets_or_none)

NFD = unicodedata.normalize("NFD", "café-bot")
NFC = unicodedata.normalize("NFC", "café-bot")
SPLIT = "sk- " + "A" * 40


def test_shadow_identities_one_canonical():
    assert identity_or_invalid(NFD) == identity_or_invalid(NFC) == NFC
    assert identity_or_invalid("ａｌｉｃｅ") == "alice"
    assert space_id_or_none(NFD) == NFC
    assert approval_id_or_none(NFD) == NFC
    assert exact_token_or_empty("ｐｌａｎ") == "plan"
    assert risk_level_or_none("ｌｏｗ") == "LOW"
    assert status_or_none("ａｐｐｒｏｖｅｄ") == "approved"
    # targets: NFC/Zs fold, fullwidth path stays a distinct target
    assert targets_or_none([NFD, NFC, "a\u00a0b", "a b", "a  b"]) == \
        ["a b", NFC]
    assert targets_or_none(["/tmp/ｆｉｌｅ", "/tmp/file"]) == \
        ["/tmp/file", "/tmp/ｆｉｌｅ"]


def test_reserved_and_substance():
    for bad in ("principal:alice", "PRINCIPAL:alice", "role:admin",
                "global_legacy", "__unassigned__", "\ufdd0abc",
                "abc\ufffe", "\u0301\u0301", "!!!", "\u200d"):
        assert identity_or_invalid(bad) == INVALID_IDENTITY, bad
    assert space_id_or_none("global_legacy") is None
    assert subject_or_none("\ufdd0hello") is None
    assert subject_or_none("\u0301\u0301") is None
    assert identity_or_invalid("alice") == "alice"
    assert subject_or_none("café 部署 🚀") is not None


def test_split_secret_every_face():
    assert subject_or_none("key " + SPLIT) is None
    assert action_or_none("run " + SPLIT) is None
    assert subject_or_none("sk-\u0301" + "A" * 40) is None
    assert scope_is_valid({"kind": "run", "operation": SPLIT}) is False
    assert decision_extra_or_none({"cmd": SPLIT}) is None
    assert subject_or_none("rotate the key please") is not None


def test_decision_reserved_shadow_and_dup_keys():
    assert decision_extra_or_none({"Title": "x"}) is None
    assert decision_extra_or_none({"ｔｉｔｌｅ": "x"}) is None
    assert decision_extra_or_none({NFC: 1, NFD: 2}) is None
    assert decision_extra_or_none({"cmd": "ls"}) == {"cmd": "ls"}


def test_binding_and_rule_consistency():
    now = time.time()
    base = {"kind": "desktop", "fingerprint": "fp1",
            "created_at": now - 1000, "expires_at": now - 500,
            "consumed": True, "consumed_at": now - 100}
    assert binding_record_or_none(base) is None  # consumed after expiry
    ok = dict(base, expires_at=now + 500, space_id=NFD)
    assert binding_record_or_none(ok)["space_id"] == NFC
    assert rule_record_or_none(
        {"rule_id": "r" * 200, "fingerprint": "fp"}) is None
    assert rule_record_or_none(
        {"rule_id": "r1", "fingerprint": "f" * 200}) is None
    rule = rule_record_or_none(
        {"rule_id": "r1", "fingerprint": "fp", "amount_cap": -0.0,
         "targets": [NFD, NFC]})
    assert rule["amount_cap"] == 0.0
    assert str(rule["amount_cap"]) == "0.0"
    assert rule["targets"] == [NFC]


def test_reserved_placeholder_spellings():
    for bad in ("null", "none", "undefined", "n/a", "\uff4e\uff55\uff4c\uff4c"):
        assert identity_or_invalid(bad) == INVALID_IDENTITY, bad
        assert space_id_or_none(bad) is None, bad
    assert identity_or_invalid("null corp") == INVALID_IDENTITY  # space
    assert identity_or_invalid("café-bot") == "café-bot"
