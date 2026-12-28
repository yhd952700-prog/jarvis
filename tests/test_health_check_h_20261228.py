"""health-check-h guards: shadow/invisible/evil/consistency
residual shapes fail-closed (e/f/g stopped, this batch continues)."""
from collections import namedtuple

import pytest

from src.common import health_value as hv
from src.life.health_remind import _day_gate, _time_valid, LifeError

DU = namedtuple("DU", "total used free")
SPLIT = "s.k-abcdefghijklmnopqrstuv"


def test_identity_second_spellings_fold_or_refuse():
    ident = hv.remind_identity_or_none
    assert ident("alice") == "alice"
    assert ident("ａｌｉｃｅ") == "alice"  # fullwidth is same Space
    assert ident(" alice ") == "alice"
    assert ident("human:alice") == "alice"
    assert ident("café") == "café"
    assert ident("中文空间") == "中文空间"
    for bad in ("agent:alice", "alice:ads", "alice::$DATA", "%61lice",
                "CON", "con.txt", "../alice", "alice/bob", ".alice",
                "alice.", "a..b", "*", "global_legacy", SPLIT,
                "\ue000alice", "́alice"):
        assert ident(bad) is None, bad
    row = hv.remind_clean_row(
        {"id": "ａｂｃ", "space_id": "ａｌｉｃｅ", "label": "x",
         "kind": "medication", "times": ["08:00"], "weekdays": [0],
         "active": True}, ("medication",))
    assert row["id"] == "abc" and row["space_id"] == "alice"
    row = hv.remind_clean_row(
        {"id": "x", "space_id": "agent:alice", "label": "x",
         "kind": "medication", "times": [], "weekdays": [],
         "active": True}, ("medication",))
    assert row["space_id"] == ""


def test_text_shadow_split_secret_refused():
    for bad in (SPLIT, "ghp/abcdefghijklmnopqrstuv",
                "\ue000label", "́label", "label\ufdd0"):
        assert hv.remind_exact_text(bad, 1000) is None, repr(bad)
    assert hv.remind_exact_text("café 🎵 吃药", 1000) is not None
    row = hv.remind_clean_row(
        {"id": "x", "space_id": "alice", "label": SPLIT,
         "kind": "medication", "times": [], "weekdays": [],
         "active": True}, ("medication",))
    assert row["label"] == ""


def test_time_day_shadow_canonical():
    assert _time_valid("08:00")
    for bad in ("0８:0０", "08:0٠", "０8:０0"):
        assert not _time_valid(bad), bad
    weekday, canonical = _day_gate("alice", " 2026-12-28 ")
    assert canonical == "2026-12-28" and weekday == 0
    for bad in ("2026-12-28garbage", "2026-12-28T99:99",
                "20261228", "2026-2-8"):
        with pytest.raises(LifeError):
            _day_gate("alice", bad)


def test_disk_percent_port_consistency():
    assert hv.judged_disk_usage(DU(100, 10, 10 ** 12)) == (-1.0, -1.0)
    assert hv.judged_disk_usage(DU(100, 90, 50)) == (-1.0, -1.0)
    assert hv.judged_disk_usage(DU(100, 10, 90))[0] == 10.0
    assert repr(hv.judged_percent_or_unavailable(-0.0)) == "0.0"
    assert repr(hv.judged_cache_moment(-0.0)) == "0.0"
    assert hv.judged_gateway_port("8080") == 8080
    assert hv.judged_gateway_port("08080") is None
    assert hv.judged_gateway_port(" 8080\n") == 8080


def test_cache_future_never_fresh():
    fresh = hv.judged_cache_fresh
    assert fresh(100.0, 105.0, 10.0)
    assert not fresh(4102444800.0, 105.0, 10.0)  # future pins ok
    assert not fresh(100.0, 115.0, 10.0)
    assert not fresh("100", 105.0, 10.0)
    assert not fresh(100.0, 105.0, float("inf"))


def test_verdict_staged_consistency():
    verdict = hv.judged_remind_verdict
    assert verdict("due", {"action": "ok",
                            "due": [{"row": 0, "time": 0}]},
                   {"eligible": {(0, 0): (99, 99)}}) is None
    assert verdict("label", {"action": "ok", "limit": 200.0,
                              "keep": 3},
                   {"empty": False, "length": 3}) is None
    assert verdict("select", {"action": "ok", "indices": [0],
                               "count": True},
                   {"matches": [True]}) is None
    assert verdict("delete",
                   {"action": "ok", "keep_schedules": [],
                    "keep_acks": [], "removed": True},
                   {"schedules": [True], "acks": []}) is None
    assert verdict("ack_dedupe", {"action": "skip"},
                   {"exists": "yes"}) is None
    assert verdict("due", {"action": "ok",
                            "due": [{"row": 0, "time": 0}]},
                   {"eligible": {(0, 0): (8, 0)}}) is not None
