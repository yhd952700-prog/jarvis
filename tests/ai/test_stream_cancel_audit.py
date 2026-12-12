"""R10：客户端断开只记一条「用户中断」审计，且不按成功记账、不写记忆。

背景（真实缺陷）：客户端断开后若被当成普通异常或正常完成，会分别产生
``outcome="error"`` 或 ``outcome="allow"``，并且把半截回复写进会话历史与记忆。
用户既看不到完整回答，又会在下一轮上下文里看到这段残句。

断言（逐条）：
* 审计恰好一条，``outcome == "interrupted"``，没有 ``error`` 也没有 ``allow``；
* ``details.reason == "client_disconnected"``；
* 会话历史按现行设计写入（user 行 + assistant 中断行，见 W4M-1），记忆不写入；
* 不按成功轮次记账（``_account_turn_spend`` 未被调用）。

W4M-1（2026-12-10）：本文件旧断言“中断轮次不得写入会话历史”已作废。
Wave 2 P0-2 + Wave 3 P1(b) 现行设计：``interrupted`` 轮次要写历史——user 行
已乐观保存，assistant 行以 ``status='interrupted'`` + 已生成的 partial 文本
落盘，前端据此标“未完成，可重发”（Hughes 2026-12-09 12:39 验收第 2 项）。
``_commit_turn`` 的行为以现行设计为准，本测试只改断言，不改产品代码。
"""

from __future__ import annotations

import asyncio
import threading
import time
import uuid

import pytest

from src.ai.jarvis import JarvisAssistant
from src.ai.providers import BaseProvider, TurnCancelToken
from src.kernels.audit import audit_query


class _Allow:
    is_allowed = True


class _SlowStreamProvider(BaseProvider):
    def __init__(self) -> None:
        super().__init__(name="cancel-audit", model="cancel-audit")
        self.started = threading.Event()

    def generate(self, prompt: str, **kwargs) -> str:
        return "ok"

    def chat_stream(self, messages, **kwargs):
        token = kwargs.get("cancel_token")
        for index in range(1000):
            if token is not None and token.cancelled:
                return
            self.started.set()
            yield f"tok{index}"
            time.sleep(0.01)


@pytest.mark.asyncio
async def test_client_disconnect_records_single_interrupted_audit(monkeypatch):
    account = f"acct-cancel-{uuid.uuid4().hex[:8]}"
    provider = _SlowStreamProvider()
    assistant = JarvisAssistant(
        name=f"jarvis-{account}-s1", audit_principal=account, provider=provider
    )
    monkeypatch.setattr(assistant.policy, "authorize", lambda *a, **k: _Allow())

    memory_stores: list = []
    conv_appends: list = []
    spend_calls: list = []
    monkeypatch.setattr(
        assistant.memory, "store", lambda *a, **k: memory_stores.append((a, k))
    )
    monkeypatch.setattr(
        assistant._conv_store,
        "append_turn",
        lambda *a, **k: conv_appends.append((a, k)),
    )
    monkeypatch.setattr(
        assistant, "_account_turn_spend", lambda: spend_calls.append(True)
    )

    token = TurnCancelToken()

    def consume() -> None:
        with assistant.serialized_turn(cancel_token=token):
            for _ in assistant.chat_stream("你好", cancel_token=token):
                pass

    task = asyncio.create_task(asyncio.to_thread(consume))
    assert await asyncio.to_thread(provider.started.wait, 2.0), "生成应已开始"
    token.cancel()  # 客户端断开
    await asyncio.wait_for(task, timeout=10.0)

    correlation_id = assistant.last_turn_correlation_id
    assert correlation_id, "中断轮次仍必须带回 correlation_id"

    events = audit_query(principal_id=account, correlation_id=correlation_id)
    assert len(events) == 1, f"中断只能留一条审计，实际：{events}"
    event = events[0]
    assert event["outcome"] == "interrupted", event
    outcomes = {item["outcome"] for item in events}
    assert "error" not in outcomes, "中断不是失败"
    assert "allow" not in outcomes, "中断不是成功"
    details = event.get("details") or {}
    assert details.get("reason") == "client_disconnected"

    # W4M-1（2026-12-10，测试断言随现行设计更新）：中断轮次写历史两行——
    # user 行 + assistant 行（assistant 行的 status='interrupted' 在会话
    # 存储侧，内存 history 字典只有 role/content）。旧断言 history == [] 已作废。
    assert len(assistant.history) == 2, "中断轮次应写历史两行（user + assistant）"
    assert assistant.history[0] == {"role": "user", "content": "你好"}
    assert assistant.history[1]["role"] == "assistant"
    assert conv_appends == [], "中断轮次不得经 append_turn 写入会话存储"
    assert memory_stores == [], "中断轮次不得写入记忆"
    assert spend_calls == [], "中断轮次不得按成功记账"
