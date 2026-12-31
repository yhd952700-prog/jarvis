"""LangBot audit guard: per-bot message policy judgement."""
from src.common.channel_value import (
    bot_message_may_answer, judged_bot_message_policy)

BASE = {"scope": "group", "mentioned": True, "sender": "u1",
        "allowlist": ["u1", "u2"], "rate_remaining": 3,
        "sensitive_hit": False}


def test_group_mentioned_allowlisted_answers():
    assert judged_bot_message_policy(BASE) == "answer"
    assert bot_message_may_answer(BASE) is True


def test_group_not_mentioned_ignored():
    p = dict(BASE, mentioned=False)
    assert judged_bot_message_policy(p) == "ignore_not_mentioned"
    assert bot_message_may_answer(p) is False
    # false-string mention never counts
    assert judged_bot_message_policy(
        dict(BASE, mentioned="true")) == "ignore_not_mentioned"


def test_dm_answers_without_mention():
    assert judged_bot_message_policy(
        dict(BASE, scope="dm", mentioned=False)) == "answer"


def test_allowlist_rate_sensitive_refuse_named():
    assert judged_bot_message_policy(
        dict(BASE, sender="u9")) == "refuse_not_allowlisted"
    assert judged_bot_message_policy(
        dict(BASE, rate_remaining=0)) == "refuse_rate_limited"
    assert judged_bot_message_policy(
        dict(BASE, sensitive_hit=True)) == "refuse_sensitive"


def test_garbage_none_never_answers():
    for bad in (None, "x", {}, dict(BASE, scope="channel"),
                dict(BASE, allowlist="u1"),
                dict(BASE, rate_remaining="3"),
                dict(BASE, sender="")):
        assert judged_bot_message_policy(bad) is None
        assert bot_message_may_answer(bad) is False
