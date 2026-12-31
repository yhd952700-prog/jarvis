"""backup/import 来源收紧负测（2026-12-21 审计 B 线盯点）。

已有账号树时远程无令牌不得进入导入判定（不靠导入包口令单门、
不给远程探重放/锁定状态）；本机来源与有效令牌放行到导入层
（已有树时导入层仍 409 拒绝覆盖，合并走 import-existing）。
"""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from src.gateway import policy
from src.gateway.owner_data import _require_local_or_token


class _Client:
    def __init__(self, host):
        self.host = host


class _Request:
    def __init__(self, host, headers=None):
        self.client = _Client(host)
        self.headers = headers or {}


def test_remote_without_token_rejected():
    with pytest.raises(HTTPException) as exc:
        _require_local_or_token(_Request("203.0.113.9"))
    assert exc.value.status_code == 403
    assert exc.value.detail["code"] == "ACCOUNT_INITIALIZATION_LOCAL_ONLY"


def test_remote_with_invalid_token_rejected():
    with pytest.raises(HTTPException) as exc:
        _require_local_or_token(
            _Request("203.0.113.9", {"authorization": "Bearer not-a-token"})
        )
    assert exc.value.status_code == 403


def test_remote_forged_forwarded_for_rejected():
    with pytest.raises(HTTPException) as exc:
        _require_local_or_token(
            _Request("203.0.113.9", {"x-forwarded-for": "127.0.0.1"})
        )
    assert exc.value.status_code == 403


def test_local_source_passes_without_token():
    _require_local_or_token(_Request("127.0.0.1"))


def test_remote_with_valid_token_passes(monkeypatch):
    seen = {}

    def fake_validate(**kwargs):
        seen.update(kwargs)
        return {"sub": "owner"}

    monkeypatch.setattr(policy, "require_bearer_payload", fake_validate)
    _require_local_or_token(
        _Request("203.0.113.9", {"x-jarvis-token": "valid-token"})
    )
    assert seen["x_jarvis_token"] == "valid-token"
