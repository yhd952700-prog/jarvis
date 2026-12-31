"""calendar-check-e: invisible/NFC/reserved/cap/alias/verdict residual.

Zl/Zp/CGJ/variation-selector shadow spellings rode titles and
accounts while legitimate ZWNJ/ZWJ names were refused; NFD/NFC
and human: spellings split one account into shadows; reserved
role:/__unassigned__ accounts stored; garbage max_len crashed
or widened; Windows-alias store paths passed; CalDAV hosts
with spaces/empty labels connected; verdict facts evil-eq
hooks forged phase/outcome and a secret stage echoed.
"""
from __future__ import annotations

from src.common.calendar_value import (
    account_ids_or_none, account_or_none, caldav_url_or_none,
    judged_calendar_verdict, path_or_none, text_or_none,
)

S = "sk-" + "SECRETXYZ1234567890abcdef"


def test_invisible_shadow_and_legit_joiners():
    assert text_or_none("a\u2028b", 100) is None
    assert text_or_none("a\u2029b", 100) is None
    assert account_or_none("alice\u034f") is None
    assert account_or_none("alice\ufe0f") is None
    assert account_or_none("alice\U000e0061") is None
    # legitimate joiners in names/emoji are not refused
    assert text_or_none("a\u200cb", 100) == "a\u200cb"
    assert text_or_none("\U0001f468\u200d\U0001f469", 100) is not None
    assert text_or_none("周会\n备注", 100) == "周会\n备注"


def test_account_canonical_reserved_and_dedup():
    assert account_or_none("cafe\u0301") == "caf\u00e9"
    assert account_or_none("human:alice") == "alice"
    assert account_or_none(" human: alice ") == "alice"
    assert account_or_none("role:admin") is None
    assert account_or_none("__unassigned__") is None
    assert account_or_none("principal:alice") is None
    assert account_or_none("") == ""  # pre-split legacy root
    assert account_ids_or_none(
        ["cafe\u0301", "caf\u00e9", " alice ", "human:alice",
         "role:admin"]) == ["caf\u00e9", "alice"]


def test_garbage_cap_never_crashes_or_widens():
    assert text_or_none("abc", "x") is None
    assert text_or_none("abc", -1) is None
    assert text_or_none("a", True) is None
    assert text_or_none("a" * 5000, 10 ** 9) is None
    assert text_or_none("abc", 100) == "abc"


def test_store_path_windows_alias_refused():
    assert path_or_none("CON.json") is None
    assert path_or_none("cal.db:ads") is None
    assert path_or_none("cal.db.") is None
    assert path_or_none("/tmp/cal.db") is not None
    assert path_or_none("console.db") is not None


def test_caldav_host_shape():
    assert caldav_url_or_none("https://exam ple.com/") is None
    assert caldav_url_or_none("https://example.com/ca l") is None
    assert caldav_url_or_none("https://a..b/") is None
    assert caldav_url_or_none("https://-bad.com/") is None
    assert caldav_url_or_none("https://bad-.com/") is None
    assert caldav_url_or_none("http://localhost:5232/cal") \
        == "http://localhost:5232/cal"
    assert caldav_url_or_none("https://nextcloud.local/cal") \
        == "https://nextcloud.local/cal"
    assert caldav_url_or_none("https://[::1]/cal") \
        == "https://[::1]/cal"


def test_verdict_facts_exact_and_stage_judged():
    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError(S)
        __hash__ = str.__hash__

    facts = {"phase": EvilStr("validate"), "title_empty": False,
             "end_before_start": False}
    assert judged_calendar_verdict({"action": "proceed"}, facts) is None
    facts = {"outcome": EvilStr("error"), "error_stage": "s"}
    assert judged_calendar_verdict(
        {"action": "raise", "source": "s"}, facts) is None
    facts = {"outcome": "error", "error_stage": S}
    assert judged_calendar_verdict(
        {"action": "raise", "source": S}, facts) is None
    facts = {"phase": "account_set", "filtered": True,
             "account_count": 10 ** 400}
    assert judged_calendar_verdict({"action": "proceed"}, facts) is None
    facts = {"phase": "validate", "title_empty": False,
             "end_before_start": False}
    assert judged_calendar_verdict({"action": "proceed"}, facts) \
        == {"action": "proceed"}
