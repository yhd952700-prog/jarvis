"""导入形状判定唯一权威（import-check 20261226）。

知识/记忆回导残留面：documents/entries 裸串绝不逐字拆成
submitted 计数、dict/int/None 绝不崩或假 ok、容器 text/title/
source/document_id/space_id 绝不 repr 落库或进 ingest、tags
容器/数字/bool 绝不 repr 成标签、banana created_at 绝不照存
成去重键、知识回导条数/单篇正文绝不无界、service status
``enabled="false"``/非 dict 绝不真值读或崩 AttributeError、
ingest outcome 非 dict 绝不崩、``deduplicated="false"`` 绝不
真值读成已去重。通用旗标委托 upgrade_value、单行文本委托
capability_value、标签列表委托 memory_value，不另立副本。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from src.common.capability_value import single_line_or_none
from src.common.upgrade_value import judged_flag

__all__ = [
    "judged_created_at",
    "judged_import_rows",
    "judged_import_text",
    "judged_label_or",
    "judged_outcome_deduplicated",
    "judged_service_enabled",
    "judged_tags",
]

MAX_KNOWLEDGE_IMPORT_DOCUMENTS = 10000
MAX_KNOWLEDGE_IMPORT_TEXT = 200000


def judged_import_rows(value: Any) -> Optional[List[Any]]:
    """导入行表只认 list；裸串/dict/数字/None 读 None（调用方拒绝）。"""
    return value if type(value) is list else None


def judged_import_text(value: Any, cap: int) -> Optional[str]:
    """正文只认文本且不超 cap；容器/数字/超长读 None（跳过该行）。"""
    if not isinstance(value, str) or type(cap) is not int:
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    return text


def judged_label_or(value: Any, default: str, cap: int = 512) -> str:
    """单行标签（source/title/id/space）；容器/控制字符读 default，
    超长文本截到 cap（与旧截断口径一致，不整段丢弃）。"""
    if not isinstance(value, str) or type(cap) is not int or cap < 0:
        return default
    text = single_line_or_none(value.strip()[:cap], max_chars=cap)
    return text if text is not None else default


def judged_created_at(value: Any) -> str:
    """ISO 时间戳判定；banana/容器/超长读空（调用方用当前时间）。"""
    text = single_line_or_none(value, max_chars=64)
    if text is None:
        return ""
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return text


def judged_tags(value: Any) -> List[str]:
    """标签只认文本条目（容器/数字/bool 丢弃），至多 50 个、每个 256 字。"""
    from src.common.tag_value import tags_or_empty as _judged
    return _judged(value, cap=50, chars=256,
                   containers=(list, tuple, set, frozenset),
                   dedupe=False, truncate=True)


def judged_service_enabled(status: Any) -> bool:
    """service status 只认 dict 且 enabled 只有真 True。"""
    return type(status) is dict and judged_flag(status.get("enabled"))


def judged_outcome_deduplicated(outcome: Any) -> Optional[bool]:
    """ingest outcome 只认 dict；非 dict 读 None（该篇失败），
    deduplicated 只有真 True 算已去重。"""
    if not type(outcome) is dict:
        return None
    return judged_flag(outcome.get("deduplicated"))
