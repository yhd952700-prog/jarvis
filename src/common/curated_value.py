"""精选记忆形状判定唯一权威（curated-check 20261226）。

memory-check c 已判定 bounded_memory 条目形状；残留面是工作台精选
端点的读形状：容器 space_id 绝不 str() 成 repr 当 Space（隔离垃圾/
敏感骑行）、裸串 entries 绝不逐字拆、容器 entries/ids 绝不崩/回吐。
通用判定委托 memory_value，不另造第二权威。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.memory_value import judged_identity, judged_str_list

__all__ = ["curated_space_id", "curated_view"]


def curated_space_id(bot: Any) -> Optional[str]:
    """Bot 的 Space 归属：只有真文本身份才算，垃圾读 None（fail-closed）。"""
    if not isinstance(bot, dict):
        return None
    return judged_identity(bot.get("space_id"))


def curated_view(bot_id: Any, space: Any, entries: Any,
                 char_limit: int) -> dict:
    """精选读面：ids 垃圾读空串不回吐，entries 清洗后计数。"""
    clean = judged_str_list(entries, cap=10000)
    used = len("\n§\n".join(clean)) if clean else 0
    return {"bot_id": judged_identity(bot_id) or "",
            "space_id": judged_identity(space) or "",
            "scope": "agent",
            "entries": clean, "count": len(clean),
            "used_chars": used, "char_limit": char_limit}
