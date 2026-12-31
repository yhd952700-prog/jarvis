"""漂移形状判定唯一权威（drift-check 20261226）。

管自升级 release-lock 的 source_drift / manifest 校验形状：
假值串绝不真值读（``"false"`` 不是要查漂移/已通过），容器绝不
repr 骑行进问题清单，target/source 绝不穿越出盖章目录/仓库读
外部文件冒充对账。文本/旗标/计数/路径文本委托 upgrade_value，
sha256 委托 download_value，不另立副本。mlops 漂移统计归
monitor_value，升级编排归 upgrade_value，本模块不重做。
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none
from src.common.policy_value import EMPTY_DOT_SEGMENTS

import re
from pathlib import Path
from typing import Any, Optional

from src.common.download_value import judged_sha256
from src.common.sanitize_value import judged_text
from src.common.upgrade_value import judged_count, judged_flag, judged_path_text

__all__ = [
    "judged_flag", "judged_count", "judged_path_text", "judged_sha256",
    "text_or_empty", "clean_text_list", "judged_seq", "judged_exit_code",
    "judged_gate_exit", "judged_duration", "judged_gate_status",
    "judged_rel_path", "contained_file", "judged_mode",
]

_GATE_STATUSES = ("pass", "fail", "not_verified")
_MODES = ("exact", "normalized", "derived")
_DRIVE_RE = re.compile(r"^[A-Za-z]:")


def text_or_empty(value: Any, cap: int = 2000) -> str:
    if type(cap) is not int:
        return ""
    text = judged_text(value)
    if text is None:
        return ""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    return text[:cap]


def clean_text_list(value: Any, cap: int = 500,
                    item_cap: int = 2000) -> list[str]:
    """裸串是一个条目（绝不逐字拆）；容器条目丢弃不骑行。"""
    if type(cap) is not int or type(item_cap) is not int:
        return []
    if isinstance(value, str):
        items: list[Any] = [value]
    elif type(value) in (list, tuple):
        items = list(value)
    else:
        return []
    out: list[str] = []
    for item in items[:cap]:
        text = text_or_empty(item, item_cap)
        if text:
            out.append(text)
    return out


def judged_seq(value: Any) -> Optional[int]:
    return judged_count(value)


def judged_exit_code(value: Any) -> int:
    """三态退出码只认 0/1/2/3 真整数；垃圾读 EXIT_DIFF(1)。"""
    if type(value) is not int:
        return 1
    return value if value in (0, 1, 2, 3) else 1


def judged_gate_exit(value: Any) -> Optional[int]:
    if value is None:
        return None
    if type(value) is not int:
        return None
    return value if -100000 <= value <= 100000 else None


def judged_duration(value: Any) -> float:
    out = finite_number_or_none(value)
    if out is None or out < 0:
        return 0.0
    return min(out, 366 * 24 * 3600.0)


def judged_gate_status(value: Any) -> str:
    text = text_or_empty(value, 64).strip()
    return text if text in _GATE_STATUSES else "not_verified"


def judged_mode(value: Any) -> str:
    text = text_or_empty(value, 64).strip()
    return text if text in _MODES else "exact"


def judged_rel_path(value: Any) -> Optional[str]:
    """相对路径只认普通分量：拒绝对/盘符/``..``/``.``/空/NUL。"""
    text = judged_text(value)
    if text is None or not text.strip() or "\x00" in text:
        return None
    text = text.strip().replace("\\", "/")
    if text.startswith("/") or _DRIVE_RE.match(text):
        return None
    parts = text.split("/")
    if any(part in EMPTY_DOT_SEGMENTS for part in parts):
        return None
    if len(text) > 1024:
        return None
    return "/".join(parts)


def contained_file(base: Path, rel: str) -> Optional[Path]:
    """base 内普通文件才回路径；符号链接逃逸/目录/FIFO 拒。"""
    try:
        root = base.resolve()
        path = (root / rel).resolve()
    except (OSError, RuntimeError):
        return None
    if path != root and root not in path.parents:
        return None
    try:
        return path if path.is_file() else None
    except OSError:
        return None
