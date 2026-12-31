"""replace9 影子验证：sse-starlette 帧层与旧手搓帧字节等价。

三处 SSE（chat/avatar/desktop）只换帧/心跳/断连层，API 路径与
事件 JSON 形状不变、前端零改动。本文件钉住：
- 帧字节形状与旧手写 ``data: {json}\\n\\n`` / ``event: x\\ndata: ...``
  逐字节一致（sep="\\n"）；
- 心跳注释帧 ``: heartbeat\\n\\n`` 与旧手写同形；
- 客户端断连取消生成器并跑 finally（退订/收口）；
- 重连先发快照对齐（与 avatar /stream 同语义的最小复刻）；
- 无鉴权 /ws/events 已删除（网关与 legacy 均无此路由）。
真实端点回归由既有 avatar/desktop/chat 流测试覆盖。
"""
from __future__ import annotations

import asyncio
import json

import pytest
from sse_starlette.sse import EventSourceResponse, ServerSentEvent


async def _collect(response, *, disconnect_after=None):
    """以 ASGI 合同驱动响应，收集 body；disconnect_after 为字节
    子串，出现后模拟 http.disconnect。"""
    sent = []
    body = bytearray()
    disconnected = asyncio.Event()

    async def receive():
        if disconnect_after is not None:
            await disconnected.wait()
            return {"type": "http.disconnect"}
        await asyncio.sleep(3600)
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)
        if message["type"] == "http.response.body":
            body.extend(message.get("body", b""))
            if disconnect_after and disconnect_after in bytes(body):
                disconnected.set()

    scope = {"type": "http", "method": "GET", "headers": []}
    await asyncio.wait_for(response(scope, receive, send), timeout=10)
    return bytes(body), sent


@pytest.mark.asyncio
async def test_frame_bytes_match_legacy_handrolled():
    async def gen():
        yield {"data": json.dumps({"type": "token", "content": "你好"},
                                   ensure_ascii=False)}
        yield {"event": "snapshot",
               "data": json.dumps({"seq": 1}, ensure_ascii=False)}
        yield {"event": "frame",
               "data": json.dumps({"seq": 0, "media_type": "image/png"})}

    body, sent = await _collect(EventSourceResponse(gen(), sep="\n"))
    assert body == (
        'data: {"type": "token", "content": "你好"}\n\n'
        'event: snapshot\ndata: {"seq": 1}\n\n'
        'event: frame\ndata: {"seq": 0, "media_type": "image/png"}\n\n'
    ).encode()
    assert sent[0]["type"] == "http.response.start"


@pytest.mark.asyncio
async def test_heartbeat_and_disconnect_cleanup():
    cleaned = []

    async def gen():
        try:
            yield {"event": "snapshot", "data": "{}"}
            await asyncio.sleep(3600)
        finally:
            cleaned.append(True)

    response = EventSourceResponse(
        gen(), sep="\n", ping=0.05,
        ping_message_factory=lambda: ServerSentEvent(
            comment="heartbeat", sep="\n"))
    body, _ = await _collect(response, disconnect_after=b": heartbeat\n\n")
    assert body.startswith(b"event: snapshot\ndata: {}\n\n")
    assert b": heartbeat\n\n" in body
    assert cleaned == [True]  # 断连取消生成器，finally 已跑（退订）


@pytest.mark.asyncio
async def test_reconnect_realigns_with_snapshot_first():
    seq = {"n": 0}

    def make():
        async def gen():
            seq["n"] += 1
            yield {"event": "snapshot",
                   "data": json.dumps({"seq": seq["n"], "resync": True})}
            await asyncio.sleep(3600)
        return EventSourceResponse(gen(), sep="\n")

    for expected in (1, 2):  # 首连与重连都先快照对齐
        body, _ = await _collect(
            make(), disconnect_after=b'"resync": true')
        first = body.split(b"\n\n")[0]
        assert first.startswith(b"event: snapshot\ndata: ")
        assert json.loads(first.split(b"data: ", 1)[1])["seq"] == expected


def test_chat_replay_stream_frame_shape():
    from src.gateway.chat import ChatRequest, _replay_cached_stream

    async def run():
        req = ChatRequest(message="hi", session_id="s-replace9")
        cached = {"reply": "你好", "status": "completed", "turn": 1}
        return await _collect(EventSourceResponse(
            _replay_cached_stream(req, cached), sep="\n"))

    body, _ = asyncio.run(run())
    lines = [line for line in body.decode().splitlines() if line.startswith("data: ")]
    payloads = [json.loads(line[6:]) for line in lines]
    assert payloads[0] == {"type": "token", "content": "你好"}
    assert payloads[1]["type"] == "done"
    assert payloads[1]["deduplicated"] is True
    assert body.endswith(b"\n\n")
    assert b"\r" not in body


def test_unauthenticated_events_ws_removed():
    import importlib.util

    assert importlib.util.find_spec("src.api.events_ws") is None
    from src.api.server import app as legacy_app

    paths = [getattr(r, "path", "") for r in legacy_app.routes]
    assert "/ws/events" not in paths
