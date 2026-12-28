"""Emotion-check 2026-12-28 residual shapes.

Probe-proven: 特别 read as negation 别, degree negation
（不太/不是很/不怎么/没那么） missed, Chinese modifiers
ignored, negated repeats exhausted the repeat cap, owner
names/synonyms bypassed triage refusal, a garbage first
shadow key poisoned judged evidence, duplicate folded
emotion tables split one share twice, and the text scan
was unbounded (2M chars took 27s).
"""
from src.common.emotion_value import (
    emotion_shares, is_owner_subject, text_emotion_evidence)
from src.common.sentiment_value import emotion_evidence


def test_zh_negation_degree_and_tebie():
    # 特别 is an intensifier, never the negation 别.
    assert text_emotion_evidence("我特别开心")["joy"] > 3.0
    assert text_emotion_evidence("我特别难过")["sadness"] > 3.0
    # Degree negation is absence, never the emotion itself.
    for text in ("我不太开心", "我不是很开心", "我不怎么开心",
                 "我没那么开心", "我未必开心", "我不一定开心"):
        assert "joy" not in text_emotion_evidence(text), text
    # Plain negation and intensifier still judge as before.
    assert "joy" not in text_emotion_evidence("我不开心")
    assert text_emotion_evidence("我非常开心")["joy"] > 3.0


def test_zh_modifier_scales_evidence():
    plain = text_emotion_evidence("我生气")["anger"]
    assert text_emotion_evidence("我有点生气")["anger"] < plain
    assert text_emotion_evidence("我非常生气")["anger"] > plain
    assert text_emotion_evidence("我很开心")["joy"] > \
        text_emotion_evidence("我开心")["joy"]
    # Emoji take the same modifier judgement.
    assert text_emotion_evidence("有点😡")["anger"] < \
        text_emotion_evidence("😡")["anger"]


def test_negated_repeats_do_not_exhaust_cap():
    scores = text_emotion_evidence("不开心不开心不开心我很开心")
    assert scores.get("joy", 0) > 0
    # Positive repetition still caps at three.
    assert text_emotion_evidence("开心" * 10)["joy"] <= 13.5


def test_owner_names_and_synonyms_refuse():
    for subject in ("叶宏达", "king ye", "King Ye", "老板",
                    "主人", "the owner", "human:owner",
                    "owner", "Ｈｕｇｈｅｓ"):
        assert is_owner_subject(subject), subject
    for subject in ("customer", "客户", "agent", "", None, 7):
        assert not is_owner_subject(subject), subject


def test_garbage_first_shadow_does_not_poison():
    primary, confidence, emotions = emotion_shares(
        {"joy": float("inf"), "ＪＯＹ": 3.0})
    assert primary == "joy" and emotions["joy"] > 0
    assert emotion_evidence(
        "happy", {"joy": {"happy": float("inf"),
                          "ＨＡＰＰＹ": 3.0}}) == [("joy", 3.0)]
    # A duplicate folded emotion table is one table, never
    # a second winner splitting the share again.
    assert emotion_evidence(
        "happy", {"joy": {"happy": 3.0},
                  "ＪＯＹ": {"happy": 3.0}}) == [("joy", 3.0)]
    assert emotion_evidence(
        "happy", {"joy": {"happy": 3.0},
                  "surprise": {"happy": 3.0},
                  "ＪＯＹ": {"happy": 3.0}}) == [
        ("joy", 1.5), ("surprise", 1.5)]


def test_text_scan_bounded():
    assert text_emotion_evidence("开心" + "x" * 50000) == {}
    assert text_emotion_evidence("开心" + "x" * 100)["joy"] > 0
