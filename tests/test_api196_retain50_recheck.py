"""api196 B片 retain 复核钉住（2026-12-25）。

对账表 docs/API196-RETAIN50-RECHECK-20261225.md：原 retain 50 +
selfmod 6 转 retain = 56 ops，retain 39 / 零引用候选 1 / 已删核销 16。
本测试只钉两件可机检事实：已删 16 不在 openapi 登记内（防静默复活），
零引用候选 cap-policy 已于 2026-12-26 经 Hughes 批准删除、不得复活。
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPENAPI = ROOT / "openapi.yaml"

DELETED_16 = [
    ("GET", "/v1/a2a/usage/bot/{bot_id}"),
    ("POST", "/v1/a2a/usage/caps"),
    ("GET", "/v1/a2a/usage/caps/{bot_id}"),
    ("POST", "/v1/a2b/delegate"),
    ("POST", "/v1/accounts"),
    ("POST", "/v1/accounts/activate"),
    ("POST", "/v1/accounts/recovery/reset"),
    ("POST", "/v1/accounts/register"),
    ("POST", "/v1/accounts/self-register"),
    ("GET", "/v1/accounts/self-registration"),
    ("PATCH", "/v1/accounts/self-registration"),
    ("PATCH", "/v1/accounts/{principal}/status"),
    ("GET", "/v1/auth/config"),
    ("POST", "/v1/auth/login"),
    ("POST", "/v1/slack/events"),
    ("POST", "/v1/slack/interactive"),
]


def _openapi_ops() -> set[tuple[str, str]]:
    ops: set[tuple[str, str]] = set()
    current = None
    for line in OPENAPI.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^  (/v1/\S+):\s*$", line)
        if m:
            current = m.group(1)
            continue
        m = re.match(r"^    (get|post|put|patch|delete):\s*$", line)
        if m and current:
            ops.add((m.group(1).upper(), current))
    return ops


def test_retain50_deleted16_absent_from_openapi():
    ops = _openapi_ops()
    assert ops, "openapi 解析为空，钉住失效"
    for method, path in DELETED_16:
        assert (method, path) not in ops, f"已删核销面复活：{method} {path}"


def test_cap_policy_deleted_after_hughes_approval():
    # 2026-12-26 Hughes 批准删除：不在 openapi，防静默复活。
    assert ("GET", "/v1/a3s/usage/cap-policy") not in _openapi_ops()
