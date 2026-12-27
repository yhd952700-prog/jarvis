"""快照形状判定唯一权威（snapshot-check 20261226）。

云备份快照的 sidecar/settings 是盘上可被改坏的输入：
``cloud_upload_enabled="false"`` 绝不真值读成已开启、
retention 的 bool/float/容器绝不截断成份数、meta 容器字段
绝不骑行到对外清单、bundle_bytes 容器绝不让 status 崩、
meta 的 snapshot_id 与文件名不一致或校验和缺失时绝不把
未核验的包送进恢复路径。通用旗标/计数/文本判定委托
upgrade_value/backup_value，不另立副本。
"""
from __future__ import annotations

import re
from typing import Any, Optional

from src.common.backup_value import judged_size
from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "clean_public_meta", "judged_retention", "judged_snapshot_id",
    "judged_upload_enabled", "meta_matches", "meta_sort_key",
    "meta_visible",
]

_SNAPSHOT_ID_RE = re.compile(r"^snap-\d{8}T\d{6}Z-[0-9a-f]{6}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def judged_snapshot_id(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    return text if _SNAPSHOT_ID_RE.match(text) else None


def judged_retention(value: Any, *, default: int, low: int,
                     high: int) -> int:
    """settings/env 保留份数：只认真 int（env 文本由调用方先解析），
    垃圾回默认，合法值钳制。bool/float/容器不截断冒充。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(low, min(high, value))


def judged_upload_enabled(value: Any) -> bool:
    return judged_flag(value)


def _text(value: Any, cap: int = 200) -> str:
    text = judged_required_text(value)
    return text.strip()[:cap] if text else ""


def _count(value: Any) -> int:
    size = judged_size(value)
    return size if size is not None else 0


def clean_public_meta(meta: Any) -> dict:
    row = meta if isinstance(meta, dict) else {}
    return {
        "snapshot_id": judged_snapshot_id(row.get("snapshot_id")) or "",
        "created_at": _text(row.get("created_at"), 64),
        "label": _text(row.get("label"), 80),
        "scope": _text(row.get("scope"), 32),
        "members": _count(row.get("members")),
        "files": _count(row.get("files")),
        "bytes": _count(row.get("bytes")),
        "bundle_bytes": _count(row.get("bundle_bytes")),
    }


def meta_sort_key(meta: Any) -> str:
    row = meta if isinstance(meta, dict) else {}
    return _text(row.get("created_at"), 64)


def meta_visible(meta: Any, actor: Any, is_root: Any = False) -> bool:
    if actor is None or judged_flag(is_root):
        return True
    row = meta if isinstance(meta, dict) else {}
    owner = judged_required_text(row.get("exported_by"))
    who = judged_required_text(actor)
    if owner is None or who is None:
        return False
    return owner.strip() == who.strip()


def meta_matches(meta: Any, snapshot_id: Any) -> bool:
    """meta 须自称同一 snapshot_id 且带真 sha256 校验和，
    否则包体未核验，绝不进恢复路径。"""
    row = meta if isinstance(meta, dict) else {}
    wanted = judged_snapshot_id(snapshot_id)
    if wanted is None or judged_snapshot_id(row.get("snapshot_id")) != wanted:
        return False
    digest = judged_required_text(row.get("bundle_sha256"))
    return bool(digest and _SHA256_RE.match(digest.strip()))
