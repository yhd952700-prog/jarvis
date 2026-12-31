"""triage-check-b guards: residual shadow/evil shapes."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from src.common.inbox_value import clean_triage
from src.common.triage_value import (clean_calendar_event,
                                     judged_classify_input,
                                     judged_receipt,
                                     judged_triage_verdict,
                                     triage_haystack_or_empty)


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash(str(self))


_BASE = dict(category="other", priority="normal", reason_kind="other",
             reason_needle_indices=[], instruction_reason=False,
             needs_owner_attention=False, point_sentence_count=0,
             point_fallback_title=False, point_max_len=160,
             draft_variant="other", todo_variant="other", subject_max=80)
_KW = dict(needle_counts=[13, 12, 13, 14], sentence_count=0,
           title_present=False, instruction_like=False, any_high=False)
_SECRET = "sk-" + "a" * 40
_SPLIT = "s.k-" + "a" * 40


def test_verdict_exact_canonical_and_counts():
    for field in ("category", "priority", "reason_kind",
                  "draft_variant", "todo_variant"):
        verdict = dict(_BASE)
        verdict[field] = EvilStr(_BASE[field])
        with pytest.raises(ValueError):
            judged_triage_verdict(verdict, **_KW)
    evil_keys = {EvilStr(k): v for k, v in _BASE.items()}
    with pytest.raises(ValueError):
        judged_triage_verdict(evil_keys, **_KW)
    spam = dict(_BASE, category="spam", priority="low",
                reason_kind="hits", reason_needle_indices=[12],
                draft_variant="", todo_variant="")
    for counts in ([13.9, 12, 13, 14], [True, 12, 13, 14],
                   [10 ** 9, 12, 13, 14], [-1, 12, 13, 14],
                   [13, 12, 13], "1312"):
        with pytest.raises(ValueError):
            judged_triage_verdict(spam, **dict(_KW, needle_counts=counts))
    ok = judged_triage_verdict(dict(_BASE), **_KW)
    assert ok == _BASE
    assert all(type(k) is str for k in ok)


def test_receipt_values_keys_numbers_judged():
    assert judged_receipt({"id": _SPLIT}) is None
    assert judged_receipt({"id": _SECRET}) is None
    assert judged_receipt({"id": "x\ue000y"}) is None
    assert judged_receipt({"csrf": "abc"}) is None
    assert judged_receipt({"jwt": "abc"}) is None
    assert judged_receipt({"author": "alice"}) == {"author": "alice"}
    assert judged_receipt(dict([(1, "a"), (True, "b")])) is None
    assert judged_receipt({"x": -0.0}) == {"x": 0.0}
    assert judged_receipt({"x": 10 ** 30}) is None
    assert judged_receipt({"x": float("inf")}) is None
    deep = {}
    cur = deep
    for _ in range(200):
        cur["a"] = {}
        cur = cur["a"]
    assert judged_receipt(deep) is None
    assert judged_receipt({"id": "msg-1", "n": 3}) == {"id": "msg-1", "n": 3}


def test_calendar_tz_mismatch_reads_none():
    aware = SimpleNamespace(
        id="e1", title="t",
        start=datetime(2026, 1, 1, tzinfo=timezone.utc),
        end=datetime(2026, 1, 1, 1))
    assert clean_calendar_event(aware) is None
    naive = SimpleNamespace(id="e1", title="café 会议",
                            start=datetime(2026, 1, 1),
                            end=datetime(2026, 1, 1, 1))
    cleaned = clean_calendar_event(naive)
    assert cleaned["title"] == "café 会议"


def test_clean_triage_shadow_enums_fold_closed():
    cleaned = clean_triage({"category": "ｓｐａｍ", "priority": "ＨＩＧＨ",
                            "status": "ｓｅｎｔ"})
    assert cleaned["category"] == "spam"
    assert cleaned["priority"] == "high"
    assert cleaned["status"] == "sent"
    upper = clean_triage({"category": "SPAM", "status": "ARCHIVED"})
    assert upper["category"] == "spam"
    assert upper["status"] == "archived"
    garbage = clean_triage({"category": "nope", "status": "nope"})
    assert garbage["category"] == "other"
    assert garbage["status"] == "new"


def test_clean_triage_draft_error_shadow_secret_dropped():
    cleaned = clean_triage({"draft_reply": "hi\ue000there",
                            "send_error": _SPLIT})
    assert cleaned["draft_reply"] == ""
    assert "send_error" not in cleaned
    ok = clean_triage({"draft_reply": "Hello, café 谢谢",
                       "send_error": "send failed (Timeout)"})
    assert ok["draft_reply"] == "Hello, café 谢谢"
    assert ok["send_error"] == "send failed (Timeout)"


def test_needle_shadow_spellings_fold_for_matching():
    for text in ("ｕｎｓｕｂｓｃｒｉｂｅ", "unsub\ue000scribe",
                 "unsub\u0301scribe", "unsub\u200bscribe",
                 "UNSUBSCRIBE"):
        assert "unsubscribe" in triage_haystack_or_empty(text)
    assert "urgent" in triage_haystack_or_empty("ｕｒｇｅｎｔ")
    assert "退订" in triage_haystack_or_empty("请退订")
    assert triage_haystack_or_empty({"x": 1}) == ""
    judged = judged_classify_input("a", "t", "hello\u200bworld rfq",
                                   "email")
    assert "rfq" in judged["text"]
    judged = judged_classify_input("a", "unsub\ue000scribe",
                                   "unsub\ue000scribe now", "email")
    assert "unsubscribe" in triage_haystack_or_empty(judged["title"])
    assert "unsubscribe" in triage_haystack_or_empty(judged["text"])
