"""E14 记忆分层：决定规则（606）+ 跨 Bot 检索（615）+ 分层总览。

匹配是确定性词项打分（不走 embedding），同一问题同一排序，可复现。
"""
from __future__ import annotations

import pytest

from src.gateway.account_memory import (
    apply_decision,
    delete_decision,
    list_decisions,
    match_decisions,
    memory_layers_summary,
    record_decision,
    record_entry_for_owner,
    search_memories_cross_bot,
)


@pytest.fixture()
def isolated_memory(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "memory.sqlite3"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    return tmp_path


def _seed_bot_memories():
    """三个 Bot 各记一条互不相同的事实；第三个问题故意跨 Bot 撞词，验排序。"""
    record_entry_for_owner(
        "owner1", "采购部周五下午三点开例会，地点在三楼会议室",
        source="bot", tags=["bot:buyer"],
    )
    record_entry_for_owner(
        "owner1", "财务报销截止每月二十五号，逾期下月处理",
        source="bot", tags=["bot:finance"],
    )
    record_entry_for_owner(
        "owner1", "仓库盘点在每月最后一个周五，需要提前一天通知",
        source="bot", tags=["bot:warehouse"],
    )


def test_decision_second_time_auto_applies(isolated_memory):
    """606 口径：教一次，第二次同类消息自动匹配；apply 计 hits。"""
    rule = record_decision("owner1", "周报", "周报用中文写，先写结论再列三件事")
    assert rule["hits"] == 0
    # 第一次问（教之前不会发生，这里模拟教完后的“第二次”）：同类消息命中。
    matched = match_decisions("owner1", "", "帮我写一下这周的周报")
    assert len(matched) == 1
    assert matched[0]["id"] == rule["id"]
    assert matched[0]["action"] == "周报用中文写，先写结论再列三件事"
    # 不相干的消息不命中。
    assert match_decisions("owner1", "", "今天天气怎么样") == []
    # 执行一次即 hits +1（chat._bot_prompt 注入时调 apply_decision）。
    applied = apply_decision("owner1", rule["id"])
    assert applied is not None and applied["hits"] == 1
    assert list_decisions("owner1")[0]["hits"] == 1


def test_decision_bot_scope_and_isolation(isolated_memory):
    """Bot 专用决定只在该 Bot 会话匹配；别人的决定看不见、改不了、删不掉。"""
    global_rule = record_decision("owner1", "周报", "周报用中文写")
    bot_rule = record_decision(
        "owner1", "报价单", "报价单抬头写 LIUHAO GLOBAL", bot_id="buyer"
    )
    record_decision("other", "周报", "周报用英文写")
    # 无 Bot 会话：只命中全局。
    assert [d["id"] for d in match_decisions("owner1", "", "帮我写周报")] == [
        global_rule["id"]
    ]
    # buyer Bot 会话：全局 + 该 Bot 的都可能命中（按触发条件分开问）。
    assert [d["id"] for d in match_decisions("owner1", "buyer", "帮我做报价单")] == [
        bot_rule["id"]
    ]
    assert [d["id"] for d in match_decisions("owner1", "finance", "帮我做报价单")] == []
    # 别人的决定：列不出、匹配不到、apply/delete 均返回 None/False。
    assert list_decisions("owner1")[0]["owner"] == "owner1"
    assert all(d["owner"] == "owner1" for d in list_decisions("owner1"))
    other_rule = list_decisions("other")[0]
    assert apply_decision("owner1", other_rule["id"]) is None
    assert delete_decision("owner1", other_rule["id"]) is False
    assert delete_decision("owner1", bot_rule["id"]) is True
    assert [d["id"] for d in list_decisions("owner1", bot_id="buyer")] == [
        global_rule["id"]
    ]


def test_cross_bot_search_answers_three_questions_first_try(isolated_memory):
    """615 口径：三个历史问题，各问一次，第一次返回的就是对的那条。"""
    _seed_bot_memories()
    cases = [
        ("采购部例会什么时候开", "buyer", "采购部周五下午三点开例会"),
        ("报销截止到几号", "finance", "财务报销截止每月二十五号"),
        ("仓库盘点在什么时候", "warehouse", "仓库盘点在每月最后一个周五"),
    ]
    for question, bot_id, expected_start in cases:
        results = search_memories_cross_bot("owner1", question, limit=5)
        assert results, f"no result for {question!r}"
        top = results[0]
        assert top["text"].startswith(expected_start), (question, top["text"])
        assert top["bot_id"] == bot_id
        assert top["score"] >= 2
    # 别人的记忆不在结果里；空问题返回空。
    assert search_memories_cross_bot("other", "采购部例会什么时候开") == []
    assert search_memories_cross_bot("owner1", "") == []
    assert search_memories_cross_bot("owner1", "完全不相干的量子物理") == []


def test_bot_prompt_injects_matched_decision(isolated_memory):
    """chat._bot_prompt：第二轮同类消息进 system prompt，退出后恢复原值。"""
    from src.gateway.chat import _bot_prompt

    rule = record_decision("owner1", "周报", "周报用中文写，先写结论再列三件事")

    class _FakeAssistant:
        def __init__(self):
            self.system_prompt = "你是 Jarvis。"

    assistant = _FakeAssistant()
    bot = {"id": "", "owner": "owner1", "name": "助手"}
    with _bot_prompt(assistant, bot, "帮我写一下这周的周报", "owner1"):
        assert "周报用中文写，先写结论再列三件事" in assistant.system_prompt
        assert "【已定决定" in assistant.system_prompt
    assert assistant.system_prompt == "你是 Jarvis。"
    # 注入即计一次执行。
    assert list_decisions("owner1")[0]["hits"] == 1
    # 不相干消息不注入决定、不计分（Bot 名本身仍注入，是既有 P0-6 行为）。
    with _bot_prompt(assistant, bot, "今天天气怎么样", "owner1"):
        assert "周报用中文写" not in assistant.system_prompt
        assert "【已定决定" not in assistant.system_prompt
    assert assistant.system_prompt == "你是 Jarvis。"
    assert list_decisions("owner1")[0]["hits"] == 1
    # 无 Bot 的普通会话：全局决定同样注入。
    with _bot_prompt(assistant, None, "帮我写周报", "owner1"):
        assert "周报用中文写" in assistant.system_prompt
    assert list_decisions("owner1")[0]["hits"] == 2
    assert rule["id"]


def test_memory_layers_summary_counts(isolated_memory):
    """分层总览：长期记忆与决定规则计数真实；会话层无会话时为 0。"""
    _seed_bot_memories()
    record_decision("owner1", "周报", "周报用中文写")
    summary = memory_layers_summary("owner1")
    assert summary["layers"]["long_term"]["count"] == 3
    assert summary["layers"]["decisions"]["count"] == 1
    assert summary["layers"]["session"]["count"] == 0
    assert summary["layers"]["playbook"]["count"] in (-1, 0)
