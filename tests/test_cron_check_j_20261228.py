"""cron-check-j guards: synonym space, labelled params/format/tz,
evil verdict values, uneven definition consistency."""
from src.common.cron_value import (
    judged_classify_schedule, judged_cron_format_text,
    judged_cron_params, judged_cron_space, judged_execution_window,
    judged_missed_decision, judged_preset_cron,
    timezone_name_or_none)


class _Evil:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("ok")


class _EvilStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_space_synonym_namespace():
    for bad in ("4ccount:alice", "account:alice", "human密alice",
                "worker😀alice", "nu11", "gl0bal_legacy"):
        assert judged_cron_space(bad) is None, bad
    for good in ("alice", "read:docs", "llama3:8b",
                 "alice@example.com"):
        assert judged_cron_space(good) == good, good


def test_params_sensitive_keys_labelled_values_shadow():
    judged = judged_cron_params({
        "bank_account": "123456789", "pin_code": "1234",
        "magic_link": "abcdefghij", "author": "alice",
        "4uthor": "mallory", "Alice": "a", "alice": "b",
        "note": "my pin is 1234", "email": "alice@example.com",
        "token_count": 5, "country_code": "HK",
        "nested": {"ssh_key": "abc", "cron": "*/7 * * * *"},
        "crons": ["*/7 * * * *", "bank_account-123456789"]})
    assert judged == {
        "author": "alice", "Alice": "a",
        "email": "alice@example.com", "token_count": 5,
        "country_code": "HK", "nested": {"cron": "*/7 * * * *"},
        "crons": ["*/7 * * * *"]}


def test_format_and_timezone_labelled():
    for bad in ("bank_account-123456789", "pin code 1234",
                "my pin is 1234", "credit-score-750", "信用分 750",
                "magic_link-abcdefghij", "magic.link.abcdefghij",
                "身份证号-110101199001011234"):
        assert judged_cron_format_text({"text": bad}) is None, bad
    for good in ("Every day at 9:00 AM", "alice@example.com",
                 "password manager daily", "token count 5 daily",
                 "每天 08:00"):
        assert judged_cron_format_text({"text": good}) == good, good
    assert timezone_name_or_none("bank_account-123456789") is None
    assert timezone_name_or_none("Asia/Shanghai") == "Asia/Shanghai"
    assert timezone_name_or_none("Etc/GMT+12") == "Etc/GMT+12"


def test_evil_verdict_values_exact():
    assert judged_missed_decision({"decision": _Evil()}) is None
    assert judged_missed_decision(
        {"decision": _EvilStr("zzz")}) is None
    assert judged_missed_decision({"decision": "due"}) == "due"
    assert judged_execution_window(
        {"in_window": True, "reason": _Evil()}) is None
    assert judged_execution_window(
        {"in_window": True, "reason": "ok"}) == {
            "in_window": True, "reason": "ok"}
    assert judged_preset_cron({"cron": _Evil()}) is None
    assert judged_preset_cron({"cron": _EvilStr("zzz")}) is None
    assert judged_preset_cron({"cron": "@once"}) == "@once"
    base = {"freq": "Interval", "n": 7, "unit": "minutes",
            "time": "9:00 AM", "cron": ""}
    for patch in ({"freq": _Evil()}, {"unit": _Evil()},
                  {"freq": _EvilStr("zzz")}):
        bad = {"one_shot": False, "mixed_one_shot": False,
               "uneven": {**base, **patch}}
        assert judged_classify_schedule(bad, 1) is None, patch


def test_uneven_definition_consistency():
    def verdict(**patch):
        uneven = {"freq": "Interval", "n": 7, "unit": "minutes",
                  "time": "9:00 AM", "cron": "", **patch}
        return {"one_shot": False, "mixed_one_shot": False,
                "uneven": uneven}

    assert judged_classify_schedule(verdict(), 1)["uneven"]["n"] == 7
    assert judged_classify_schedule(
        verdict(cron="*/7 * * * *"), 1) is not None
    for patch in ({"n": 5}, {"n": 60}, {"unit": "hours", "n": 6},
                  {"unit": "days", "n": 1}, {"cron": "@once"},
                  {"cron": "0 0 1 1 *"}, {"cron": "*/8 * * * *"},
                  {"unit": "hours", "cron": "*/7 * * * *"}):
        assert judged_classify_schedule(
            verdict(**patch), 1) is None, patch
    assert judged_classify_schedule(
        verdict(unit="days", n=3, cron="0 0 */3 * *"), 1) is not None
