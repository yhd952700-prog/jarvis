"""双引擎第八批分片A：Rakazo thread message-pages 纯核真移植 TS。

钉住：before 独占游标 page_size+1 探针/around 半窗
coveredThroughSeq/olderCursor/role 映射只在 TS 核心
（sidecar/src/message-pages.ts，Rakazo Apache-2.0 @1cf4ae3
apps/api/src/threads/thread-message-pages.ts loadMessagePage，
目录级 apps/api/package.json Apache-2.0）；Python message_pages
判定删旧只留适配，行内容不进 IPC（骨架传、按 seq 填 text
block）；IPC message.pages 信封与 params Space 不一致拒、
payload 跨 Space 认领拒、未绑走 global_legacy 桶；核心不可用
fail-closed 抛 MessagePageError、无回落、绝不伪造空页。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from src.dual_engine.message_pages import (
    MessagePagesRefusalError,
    oneshot_client,
)
from src.integrations.rakazo import message_pages as adapter
from src.integrations.rakazo.message_pages import (
    MAX_PAGE_SIZE,
    MessagePageError,
    load_message_page,
    to_thread_message,
)

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node required"
)

ROOT = Path(__file__).resolve().parents[1]


def _rows(n=10):
    return [{
        "seq": i + 1,
        "role": "assistant" if i % 2 else "user",
        "content": f"msg-{i + 1}",
        "created_at": 1_700_000_000 + i,
    } for i in range(n)]


@pytest.fixture()
def oneshot(monkeypatch):
    monkeypatch.setattr(adapter, "_core_client", oneshot_client)


def test_page_cursor_and_blocks_filled_locally(oneshot):
    page = load_message_page(_rows(), thread_id="t1", page_size=3)
    assert [m["seq"] for m in page["messages"]] == [8, 9, 10]
    assert page["olderCursor"] == 8
    assert page["messages"][0]["blocks"] == [
        {"kind": "text", "text": "msg-8"}]
    assert page["messages"][0]["role"] == "bot"
    assert page["messages"][0]["createdAt"].endswith("Z")
    older = load_message_page(
        _rows(), thread_id="t1", page_size=3, before=page["olderCursor"])
    assert [m["seq"] for m in older["messages"]] == [5, 6, 7]
    around = load_message_page(
        _rows(20), thread_id="t1", page_size=4, around_seq=10)
    assert [m["seq"] for m in around["messages"]] == [8, 9, 10, 11]
    assert around["coveredThroughSeq"] == 11


def test_page_size_value_error_contract_preserved(oneshot):
    with pytest.raises(ValueError):
        load_message_page(_rows(), thread_id="t1", page_size=0)
    with pytest.raises(ValueError):
        load_message_page(_rows(), thread_id="t1", page_size=201)


def test_to_thread_message_bot_id_only_on_bot(oneshot):
    msg = to_thread_message(_rows()[1], "t1", bot_id="bot-9")
    assert msg["role"] == "bot" and msg["botId"] == "bot-9"
    assert msg["blocks"][0]["text"] == "msg-2"
    user = to_thread_message(_rows()[0], "t1", bot_id="bot-9")
    assert "botId" not in user


def test_cross_space_claim_refused():
    client = oneshot_client()
    with pytest.raises(MessagePagesRefusalError) as excinfo:
        client.call("load_message_page", "sp1", {
            "rows": [], "thread_id": "t1", "space_id": "sp2"})
    assert excinfo.value.reason == "space_mismatch"
    # Unbound history caller: global_legacy bucket carries the call.
    page = client.call("load_message_page", "global_legacy", {
        "rows": [], "thread_id": "t1", "page_size": 3})
    assert page["messages"] == [] and page["olderCursor"] is None


def test_core_unavailable_fails_closed_no_fabricated_page(monkeypatch):
    def _down():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(adapter, "_core_client", _down)
    with pytest.raises(MessagePageError) as excinfo:
        load_message_page(_rows(), thread_id="t1", page_size=3)
    assert excinfo.value.status == 503
    assert excinfo.value.code == "message_pages_unavailable"


def test_max_page_size_contract_mirror_pinned():
    ts = (ROOT / "sidecar/src/message-pages.ts").read_text(
        encoding="utf-8")
    assert f"export const MAX_PAGE_SIZE = {MAX_PAGE_SIZE};" in ts


def test_python_judgement_deleted():
    text = (ROOT / "src/integrations/rakazo/message_pages.py").read_text(
        encoding="utf-8")
    for marker in ("_ROLE_MAP", "half = size", "probe = eligible",
                   "coveredThroughSeq\":", "olderCursor\":"):
        assert marker not in text, marker
