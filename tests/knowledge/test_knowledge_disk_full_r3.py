"""R3 F-3 回归：磁盘满时知识入库的用户可见错误必须是磁盘语义。

根因：入库路径把裸 sqlite3.OperationalError（database or disk is
full）穿透到网关，_call 只捕获 KnowledgeError/TextExtractionError，
最终落成通用 500「服务内部错误」，用户看不到「磁盘已满」无从自救。
"""
from __future__ import annotations

import errno
import sqlite3
from contextlib import contextmanager

import pytest
from fastapi import HTTPException

from src.ai.knowledge import service
from src.ai.knowledge.service import KnowledgeError, Viewer
from src.gateway import knowledge_enterprise

ALICE = Viewer("alice", ("alice",), False)


@contextmanager
def _raising_open_knowledge(exc):
    raise exc
    yield  # pragma: no cover


def _ingest_with_store_error(monkeypatch, exc):
    monkeypatch.setattr(
        service, "open_knowledge", lambda: _raising_open_knowledge(exc)
    )
    with pytest.raises(KnowledgeError) as caught:
        service.ingest_text(ALICE, text="磁盘满回归正文", title="磁盘满回归")
    return caught.value


def test_service_translates_sqlite_disk_full(monkeypatch):
    err = _ingest_with_store_error(
        monkeypatch, sqlite3.OperationalError("database or disk is full")
    )
    assert err.code == "storage_full"
    assert "磁盘空间不足" in str(err)


def test_service_translates_enospc(monkeypatch):
    err = _ingest_with_store_error(
        monkeypatch, OSError(errno.ENOSPC, "No space left on device")
    )
    assert err.code == "storage_full"
    assert "磁盘空间不足" in str(err)


def test_gateway_call_fallback_translates_disk_full():
    def boom():
        raise sqlite3.OperationalError("database or disk is full")

    with pytest.raises(HTTPException) as caught:
        knowledge_enterprise._call(boom)
    assert caught.value.status_code == 507
    detail = caught.value.detail
    assert detail["code"] == "storage_full"
    assert "磁盘空间不足" in detail["message"]
    assert detail["message"] != "服务内部错误"


def test_gateway_call_fallback_translates_enospc():
    def boom():
        raise OSError(errno.ENOSPC, "No space left on device")

    with pytest.raises(HTTPException) as caught:
        knowledge_enterprise._call(boom)
    assert "磁盘空间不足" in caught.value.detail["message"]
