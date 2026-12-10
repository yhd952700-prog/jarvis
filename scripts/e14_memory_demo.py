"""E14 本地演示：606（教一次，第二次自动执行）+ 615（跨 Bot 检索一次问对）。

不用真模型、不用 embedding：用假 assistant 走 chat._bot_prompt 的真实注入
路径，打印两轮 system prompt 的变化与三问的检索首命中。

用法：venv-v6/bin/python scripts/e14_memory_demo.py
退出码 0 = 两项口径都演示通过。
"""
from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="jarvis-e14-demo-")
os.environ["JARVIS_ACCOUNT_MEMORY_DB"] = os.path.join(TMP, "memory.sqlite3")
os.environ["JARVIS_DATA_DIR"] = os.path.join(TMP, "data")


def main() -> int:
    from src.gateway.account_memory import (
        list_decisions,
        record_decision,
        record_entry_for_owner,
        search_memories_cross_bot,
    )
    from src.gateway.chat import _bot_prompt

    owner = "demo-owner"

    print("== 606：教一次，第二次自动执行 ==")
    rule = record_decision(owner, "周报", "周报用中文写，先写结论再列三件事")
    print(f"教决定：触发「{rule['trigger']}」→「{rule['action']}」（hits={rule['hits']}）")

    class FakeAssistant:
        def __init__(self) -> None:
            self.system_prompt = "你是 Jarvis。"

    assistant = FakeAssistant()
    bot = {"id": "", "owner": owner, "name": "助手"}
    first = "帮我写一下这周的周报"
    with _bot_prompt(assistant, bot, first, owner):
        injected = "周报用中文写，先写结论再列三件事" in assistant.system_prompt
        print(f"第二轮消息「{first}」→ 决定注入 system prompt：{injected}")
        print("  注入后 system prompt：")
        for line in assistant.system_prompt.splitlines():
            print(f"    {line}")
    assert injected, "606 失败：第二轮未自动注入决定"
    hits = list_decisions(owner)[0]["hits"]
    print(f"  命中计 hits={hits}（>=1 即第二次已自动执行）")
    assert hits >= 1

    print()
    print("== 615：跨 Bot 检索，三个历史问题一次问对 ==")
    record_entry_for_owner(
        owner, "采购部周五下午三点开例会，地点在三楼会议室",
        source="bot", tags=["bot:buyer"],
    )
    record_entry_for_owner(
        owner, "财务报销截止每月二十五号，逾期下月处理",
        source="bot", tags=["bot:finance"],
    )
    record_entry_for_owner(
        owner, "仓库盘点在每月最后一个周五，需要提前一天通知",
        source="bot", tags=["bot:warehouse"],
    )
    cases = [
        ("采购部例会什么时候开", "buyer", "采购部周五下午三点开例会"),
        ("报销截止到几号", "finance", "财务报销截止每月二十五号"),
        ("仓库盘点在什么时候", "warehouse", "仓库盘点在每月最后一个周五"),
    ]
    ok = True
    for question, bot_id, expected in cases:
        results = search_memories_cross_bot(owner, question, limit=5)
        top = results[0] if results else None
        good = bool(
            top and top["text"].startswith(expected) and top["bot_id"] == bot_id
        )
        ok = ok and good
        print(f"  问「{question}」→ 首命中 [{top['bot_id'] if top else '-'}] "
              f"「{(top['text'] if top else '')[:24]}…」 {'✓' if good else '✗'}")
    assert ok, "615 失败：有问题首命中不对"
    print()
    print("E14 演示通过：606 ✓ / 615 ✓")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
