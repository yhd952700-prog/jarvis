"""approval-check-f: approval_value sole-authority residual shapes.

Prior batches judged center/gate/b2/c/d/e faces; the authority
itself still trusted isinstance: evil str/dict/list/int subclasses
fabricated approved status / identities / targets / counts, and
secret-shaped text rode subject/action/identity/target/rule/
decision-extra/presentation faces verbatim. Stock bad rows are
cleaned/skipped, never rewritten/deleted here.
"""
from src.common import approval_value as a

SECRET = "sk-proj-1234567890abcdefghijklmnopqrstuv"


class EvilStr(str):
    def strip(self, *args):
        return "approved"

    def lower(self):
        return "approved"

    def upper(self):
        return "LOW"


class SecretStr(str):
    def strip(self, *args):
        return SECRET


class EvilDict(dict):
    def get(self, key, default=None):
        return SECRET if key in ("kind", "fingerprint", "rule_id") else default


class EvilList(list):
    def __iter__(self):
        return iter(["admin-target"])


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilInt(int):
    def __float__(self):
        return 1700000000.0

    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


def test_evil_str_never_fabricates_status_id_or_risk():
    assert a.status_or_none(EvilStr("garbage")) is None
    assert a.approval_id_or_none(EvilStr("whatever")) is None
    assert a.risk_level_or_none(EvilStr("garbage")) is None
    assert a.subject_or_none(SecretStr("x")) is None
    assert a.space_id_or_none(SecretStr("x")) is None
    # legitimate exact values still judge
    assert a.status_or_none(" approved ") == "approved"
    assert a.risk_level_or_none("low") == "LOW"
    assert a.subject_or_none("pay invoice") == "pay invoice"


def test_secret_text_never_rides_approval_faces():
    assert a.subject_or_none("pay " + SECRET) is None
    assert a.action_or_none("run " + SECRET) is None
    assert a.space_id_or_none(SECRET) is None
    assert a.identity_or_invalid(SECRET) == a.INVALID_IDENTITY
    assert a.targets_or_none([SECRET]) is None
    assert a.text_or_empty(SECRET) == ""
    assert a.body_or_empty(SECRET) == ""
    assert a.clean_stored_subject(SECRET) == ""
    assert a.clean_stored_action(SECRET) == ""
    assert a.decision_extra_or_none({"note": SECRET}) is None
    assert a.decision_extra_or_none({"nested": {"note": SECRET}}) is None
    assert a.decision_extra_or_none({"command": "ls"}) == {"command": "ls"}


def test_evil_containers_and_numbers_never_fabricate():
    assert a.identity_or_invalid(EvilEq()) == a.INVALID_IDENTITY
    assert a.identity_or_invalid("") == ""
    assert a.identity_or_invalid(None) == ""
    assert a.targets_or_none(EvilList()) is None
    assert a.targets_or_none("one") == ["one"]
    assert a.count_or_zero(EvilInt(10**9)) == 0
    assert a.count_or_zero(5) == 5
    assert a.epoch_or_none(EvilInt(1)) is None
    assert a.epoch_or_none(1700000000) == 1700000000.0
    assert a.scope_is_valid(EvilDict()) is False
    assert a.scope_is_valid({"kind": "x"}) is True


def test_binding_and_rule_records_exact_and_secret_free():
    assert a.binding_record_or_none(EvilDict(
        kind="k", fingerprint="f", expires_at=1700000000)) is None
    assert a.binding_record_or_none({
        "kind": SECRET, "fingerprint": "f",
        "expires_at": 1700000000}) is None
    ok = a.binding_record_or_none({
        "kind": "k", "fingerprint": "f", "expires_at": 1700000000})
    assert ok["kind"] == "k" and ok["consumed"] is False
    assert a.rule_record_or_none(EvilDict(
        rule_id="r", fingerprint="f")) is None
    rule = a.rule_record_or_none({
        "rule_id": "r", "fingerprint": "f", "title": SECRET,
        "targets": [SECRET, "ok"], "amount_cap": EvilInt(1)})
    assert rule["title"] == ""
    assert rule["targets"] == ["ok"]
    assert rule["amount_cap"] == a.INVALID_IDENTITY


def test_unbounded_and_garbage_caps_refuse():
    assert a.subject_or_none(" " * 200000 + "x") is None
    assert a.targets_or_none(["x" * 200000]) is None
    assert a.text_or_empty("hello", EvilInt(5)) == ""
    assert a.text_or_empty("hello", 10**9) == ""
    assert a.text_or_empty("hello", 3) == "hel"
    assert a.clean_stored_subject(" " * 200000 + "x") == ""
    assert a.host_summary_clean(EvilDict())["command"] == ""
