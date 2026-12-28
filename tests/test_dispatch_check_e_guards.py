"""dispatch-check-e 20261227 guards: shadow/invisible/consistency."""
from src.common.dispatch_value import (
    clean_dispatch_spec, clean_dispatch_verdict, clean_overflow,
    dispatch_claim_result, dispatch_last_message, dispatch_settle_facts,
    dispatch_task_facts, dispatch_wake_id, judged_approval_state,
    judged_cap, judged_data_level, judged_dispatch_count,
    judged_dispatch_member, judged_dispatch_status_code,
    judged_dispatch_text, judged_view_text)

S = "sk-" + "A" * 30


def test_shadow_vocab_reads_true_value():
    assert judged_data_level("ｓｅｎｓｉｔｉｖｅ") == "sensitive"
    assert judged_data_level("sensi\u200btive") == "sensitive"
    assert judged_data_level("banana") is None
    assert judged_approval_state("ａｐｐｒｏｖｅｄ") == "approved"
    assert judged_approval_state("!!!") is None
    assert dispatch_settle_facts({"state": "ｃｏｍｐｌｅｔｅｄ"}) == {
        "outcome": "completed", "error": ""}
    assert dispatch_settle_facts(
        {"state": " fai\u200bled ", "error": "x"})["outcome"] == "failed"
    assert dispatch_settle_facts({"state": "ｒｕｎｎｉｎｇ"}) is None
    assert dispatch_settle_facts({"state": "!!!"})["outcome"] == "failed"


def test_shadow_keys_do_not_bypass_hold_or_hidden():
    facts = dispatch_task_facts({
        "ｓｐａｃｅ＿ｉｄ": "s1", "ｈｕｍａｎ＿ｈｏｌｄ": True,
        "assignee": {"ｉｄ": "a1"}})
    assert facts == {"space_id": "s1", "agent_id": "a1",
                     "human_hold": True, "present": True}
    member = judged_dispatch_member(
        {"id": "m1", "space_id": "s1", "ｈｉｄｄｅｎ": True})
    assert member["hidden"] is True and "ｈｉｄｄｅｎ" not in member
    assert judged_dispatch_member(
        {"id": "m1", "hidden": False, "ｈｉｄｄｅｎ": True}) is None
    assert dispatch_wake_id({"ｗａｋｅ＿ｉｄ": "w1"}) == "w1"
    assert dispatch_last_message([{"ｃｏｎｔｅｎｔ": "hi"}]) == "hi"
    claim = dispatch_claim_result(
        {"ｃｌａｉｍｅｄ": True, "claim": {"ｒｕｎ＿ｉｄ": "r1"}})
    assert claim == {"claimed": True, "run_id": "r1", "reason": ""}


def test_text_secret_invisible_substance():
    assert judged_dispatch_text(S) == ""
    assert judged_dispatch_text("sk- " + "A" * 30) == ""
    assert judged_dispatch_text("sk-|" + "A" * 30) == ""
    assert judged_dispatch_text("s.k.-" + "A" * 30) == ""
    assert judged_dispatch_text("hi\ufdd0") == ""
    assert judged_dispatch_text("hi\u2800") == ""
    assert judged_dispatch_text("!!!") == ""
    assert judged_dispatch_text("Ａｌｉｃｅ") == "Alice"
    assert judged_dispatch_text("a\u00a0\u00a0b") == "a b"
    assert judged_dispatch_text("café ★") == "café ★"
    assert judged_view_text("sk- " + "A" * 30) is None
    member = judged_dispatch_member({"id": "m1", "name": "sk- " + "A" * 30})
    assert "name" not in member


def test_verdict_spec_overflow_shadow_and_dedup():
    verdict = clean_dispatch_verdict({
        "level": "ｓｅｎｓｉｔｉｖｅ", "channel": "ｃｌｏｕｄ",
        "model_policy": "x", "cloud_fallback": True,
        "credentials_in_context": False})
    assert verdict["level"] == "sensitive" and verdict["channel"] == "cloud"
    assert clean_dispatch_verdict({
        "level": "public", "channel": S, "model_policy": "x",
        "cloud_fallback": True, "credentials_in_context": False}) is None
    spec = clean_dispatch_spec({"ｉｄ": "s1", "description": "hi",
                                "task_type": "ｇｅｎｅｒａｌ"})
    assert spec["id"] == "s1" and spec["task_type"] == "general"
    rows = clean_overflow([{"id": "Ａ１"}, {"id": "A1"}, {"ｉｄ": "b1"}])
    assert [r["id"] for r in rows] == ["A1", "b1"]


def test_exact_int_and_bounded_scans():
    class EvilInt(int):
        pass
    assert judged_cap(EvilInt(5), 1) == 1
    assert judged_dispatch_count(EvilInt(5)) == 0
    assert judged_dispatch_status_code(EvilInt(200)) == 500
    assert judged_cap(10 ** 100, 1) == 100000
    spec = clean_dispatch_spec(
        {"id": "s", "depends_on": [f"d{i}" for i in range(20000)]})
    assert len(spec["depends_on"]) <= 1000
    rows = clean_overflow([{"id": f"x{i}"} for i in range(20000)])
    assert len(rows) <= 10000
