"""Guard: other-cluster-a4 root causes stay fixed.

Plan titles are display text (fullwidth punctuation preserved,
secret-shaped still refused); canonical channel-prefixed sender
identities do not double-prefix the inbox dedupe store key.
"""
from src.ai.channels import InboundMessage, _dedupe_identity
from src.common.inbox_value import inbox_id_or_none
from src.common.planner_value import plan_title_text_or_none


def test_plan_title_preserves_fullwidth_punctuation():
    assert plan_title_text_or_none("R6-4 计划（改过）") == "R6-4 计划（改过）"
    assert plan_title_text_or_none("计划\n换行") is None
    assert plan_title_text_or_none("") is None
    assert plan_title_text_or_none(["x"]) is None


def test_whatsapp_dedupe_key_single_channel_prefix():
    msg = InboundMessage(
        channel="whatsapp", external_sender_id="+8613800000000",
        sender_label="+8613800000000", text="请确认报价",
        message_id="SMabcdef")
    _composite, _ttl, store_key, _legacy = _dedupe_identity(msg)
    assert store_key == "whatsapp:+8613800000000:SMabcdef"
    assert inbox_id_or_none(store_key) == store_key
