"""reminder-check-f guards: exact/secret/bounded residual shapes."""
from src.common.reminder_value import (
    clean_reminder_record, judged_ack_status, judged_delivery_ids,
    judged_lead_minutes, judged_reminder_id, judged_reminder_limit,
    judged_reminder_outcome, judged_reminder_space_ids,
    judged_reminder_title, judged_snooze_minutes)

SECRET = "sk-" + "a" * 30


class EvilStr(str):
    def strip(self, *a):
        return "done"


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilList(list):
    def __iter__(self):
        return iter([1, 2])


class EvilDict(dict):
    def get(self, key, default=None):
        return EvilEq() if key == "repeat_kind" else super().get(key, default)


def test_exact_scalars_and_ascii_digits():
    assert judged_ack_status(EvilStr("x")) is None
    assert judged_ack_status(" Done ") == "done"
    assert judged_lead_minutes("١٢") is None
    assert judged_lead_minutes(" 12 ") == 12
    assert judged_snooze_minutes(EvilInt(999999)) is None
    assert judged_snooze_minutes(30) == 30
    assert judged_reminder_limit(EvilInt(999999)) == 50
    assert judged_reminder_limit("x", default=SECRET) == 50
    assert judged_reminder_limit(10) == 10


def test_exact_containers_bounded_scan():
    assert judged_delivery_ids(EvilList()) == []
    assert judged_delivery_ids([1, "2", 2, True]) == [1, 2]
    assert judged_delivery_ids([0] * 100000 + [7]) == []
    assert judged_reminder_space_ids(EvilList()) == []
    assert judged_reminder_space_ids(["s1", SECRET, "s1"]) == ["s1"]
    assert judged_reminder_space_ids("s1") == ["s1"]


def test_secret_identity_and_invisible_title():
    assert judged_reminder_id(SECRET) == ""
    assert judged_reminder_id("user-1") == "user-1"
    assert judged_reminder_title("hi\u202ethere") == ""
    assert judged_reminder_title("buy milk") == "buy milk"
    assert judged_reminder_title("x" * 100000) == "x" * 500


def test_clean_record_whitelist_and_status():
    record = {
        "id": SECRET, "user_id": "u1", "title": "t",
        "repeat_kind": EvilEq(), "status": SECRET,
        "run_at": "2026-01-01T00:00:00", "created_at": SECRET,
        "updated_at": "2026-01-01T00:00:00", "extra_secret": SECRET,
        "hour": EvilInt(99), "last_fired_at": SECRET,
        "last_error": SECRET,
    }
    cleaned = clean_reminder_record(record)
    assert cleaned["id"] == "" and cleaned["repeat_kind"] == "once"
    assert cleaned["status"] == "cancelled" and cleaned["hour"] is None
    assert cleaned["created_at"] == "" and cleaned["last_fired_at"] is None
    assert cleaned["last_error"] is None
    assert "extra_secret" not in cleaned
    assert SECRET not in repr(cleaned)
    assert clean_reminder_record(EvilDict(id="1")) is None
    ok = clean_reminder_record({
        "id": "r1", "user_id": "u1", "title": "t", "status": "active",
        "repeat_kind": "daily", "hour": 9, "minute": 30,
        "run_at": "2026-01-01T09:30:00",
        "created_at": "2025-12-31T00:00:00",
        "updated_at": "2025-12-31T00:00:00"})
    assert ok["status"] == "active" and ok["hour"] == 9
    assert ok["created_at"] == "2025-12-31T00:00:00"


def test_outcome_exact():
    base = {"run_at_epoch_us": 1767225600000000, "title": "t",
            "repeat_kind": "once", "weekday": None, "hour": 9,
            "minute": 0, "lead_minutes": 15}
    assert judged_reminder_outcome(dict(base))["lead_minutes"] == 15
    for key, evil in (("run_at_epoch_us", EvilInt(10 ** 20)),
                      ("repeat_kind", EvilEq()),
                      ("weekday", EvilInt(99)),
                      ("lead_minutes", EvilInt(99999))):
        bad = dict(base, **{key: evil})
        assert judged_reminder_outcome(bad) is None, key
    assert judged_reminder_outcome(EvilDict(base)) is None
