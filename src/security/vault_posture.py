"""密码保险库只读姿态报表（安全组候选，2026-12-23；140cov B35）。

唯一保险库权威不变：src.security.secret_store（+ OS 钥匙串 KEK /
vault_crypto）。Vaultwarden（AGPL-3.0）/ KeePassXC（GPL）只许作
Hughes 个人外部工具，绝不嵌入、绝不建第二密码库；OpenBao
（MPL-2.0）多机/团队立项时再评。

本模块只读 list_metadata（名称+归属标签），绝不调用 get() 读值；
带 space_id 时跨 Space 条目按 secret_store 既有隔离不可见。
"""
from __future__ import annotations

from typing import Any, Dict

from .secret_store import UNSCOPED
from src.common.vault_value import vault_flag, vault_text


def vault_posture(store: Any, *, space_id: Any = UNSCOPED) -> Dict[str, Any]:
    """元数据姿态：健康、后端、隔离/legacy 计数。绝不读 secret 值。"""
    if not callable(getattr(store, "list_metadata", None)):
        raise ValueError("vault posture needs store.list_metadata")
    raw = store.list_metadata(space_id=space_id)
    entries = []
    if isinstance(raw, list):
        for e in raw:
            if not isinstance(e, dict):
                continue
            name = vault_text(e.get("name"))
            if not name:
                continue
            own = e.get("ownership") if isinstance(
                e.get("ownership"), dict) else {}
            entries.append({
                "name": name,
                "scope": vault_text(own.get("scope")) or None,
                "isolated": vault_flag(own.get("isolated")),
            })
    isolated = sum(1 for e in entries if e["isolated"])
    legacy = len(entries) - isolated
    health = vault_flag(store.health()) if callable(
        getattr(store, "health", None)) else None
    return {
        "values_read": False,
        "backend": vault_text(getattr(store, "backend_name", "")) or "unknown",
        "production_safe": vault_flag(
            getattr(store, "is_production_safe", False)),
        "health": health,
        "summary": {
            "entries": len(entries),
            "space_isolated": isolated,
            "global_legacy": legacy,
        },
        "entries": entries,
        "findings": (
            [{"kind": "global_legacy_entries", "count": legacy,
              "detail": "legacy 全局条目未绑 Space，认领后隔离"}]
            if legacy else []),
    }
