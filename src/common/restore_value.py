"""恢复形状判定唯一权威（restore-check 20261226）。

恢复是破坏性动作的入口：时间窗垃圾绝不字符串比大小蒙混
（``since="banana"`` 把全部条目筛没还报成功）、容器
created_at/id/trigger 绝不 str() repr 骑行、``dry_run="false"``
直构赋值绕过 pydantic 时绝不真值读成演练（假演练）或反之、
演练记录 ``ok="false"`` 绝不假报演练通过。通用旗标/计数/文本
判定委托 upgrade_value/backup_value，不另立副本。坏形状读
None/False 由调用方按各自口径拒绝。
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timezone
from typing import Any, Optional, Tuple

from src.common.backup_value import judged_backup_id
from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "clean_archive_data", "clean_drill_record", "clean_trash_record",
    "judged_drill_evidence_ok", "judged_drill_history",
    "judged_drill_status", "judged_drill_cache_hit",
    "parse_drill_evidence",
    "in_window", "parse_archive_json",
    "judged_collection", "judged_entry_path", "judged_entry_size",
    "judged_restore_id", "judged_sources",
    "judged_dry_run", "judged_item_id", "judged_row_text",
    "judged_window", "judged_commit_pairs", "judged_stage_plan",
    "judged_rollback_shapes", "judged_concrete_path",
]

_COLLECTIONS = frozenset({"auto", "pre-restore"})


def _parse_stamp(value: Any) -> Optional[datetime]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            day = date.fromisoformat(text)
        except ValueError:
            return None
        parsed = datetime(day.year, day.month, day.day)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def judged_window(since: Any, until: Any) -> Optional[Tuple[str, str]]:
    """空界合法；非空须真 ISO 日期/时间且 since<=until，否则 None。"""
    out = []
    stamps = []
    for value in (since, until):
        if value is None or value == "":
            out.append("")
            stamps.append(None)
            continue
        stamp = _parse_stamp(value)
        if stamp is None:
            return None
        out.append(value.strip())
        stamps.append(stamp)
    if stamps[0] is not None and stamps[1] is not None \
            and stamps[0] > stamps[1]:
        return None
    return out[0], out[1]


def in_window(created_at: Any, since: Any, until: Any) -> bool:
    window = judged_window(since, until)
    if window is None:
        return False
    stamp = _parse_stamp(created_at)
    if stamp is None:
        return False
    low = _parse_stamp(window[0]) if window[0] else None
    high = _parse_stamp(window[1]) if window[1] else None
    if low is not None and stamp < low:
        return False
    if high is not None and stamp > high:
        return False
    return True


def judged_item_id(row: Any) -> str:
    if not isinstance(row, dict):
        return ""
    for key in ("id", "document_id", "decision_id"):
        value = row.get(key)
        if value is None or value == "":
            continue
        text = judged_required_text(value)
        return text.strip() if text and text.strip() else ""
    return ""


def judged_row_text(row: Any, key: str) -> str:
    if not isinstance(row, dict):
        return ""
    value = row.get(key)
    if value is None or value == "":
        return ""
    text = judged_required_text(value)
    return text.strip() if text else ""


def judged_dry_run(value: Any) -> bool:
    """只有真 True 是演练；"false"/1/容器一律按真恢复判定面拒绝假演练。"""
    return judged_flag(value)


def judged_collection(value: Any) -> Optional[str]:
    return value if isinstance(value, str) and value in _COLLECTIONS else None


def clean_drill_record(outcome: Any, *, at: str) -> dict:
    row = outcome if type(outcome) is dict else {}
    stamp = judged_required_text(at)
    stamp = stamp.strip() if stamp and len(stamp.strip()) <= 64 else ""

    def _count(key: str) -> Optional[int]:
        value = row.get(key)
        if type(value) is not int:
            return None
        return value if 0 <= value <= 2**63 - 1 else None

    def _text(key: str) -> Optional[str]:
        value = row.get(key)
        if value is None or value == "":
            return None
        text = judged_required_text(value)
        return text.strip() if text and text.strip() else None

    message = _text("message")
    return {
        "at": stamp,
        "ok": judged_flag(row.get("ok")),
        "backup_id": judged_backup_id(row.get("backup_id")),
        "encryption_format": _text("encryption_format"),
        "restored_files": _count("restored_files"),
        "restored_bytes": _count("restored_bytes"),
        "message": message or "",
    }


# --- drill-check 20261227: 备份演练证据/状态/台账形状 ---
# 证据 ok="false"、垃圾 check 被忽略、重复键后者胜都曾读成
# last_drill_ok=True（假演练通过）；篡改缓存崩或编造计数；
# drills 台账非 list 崩且无界增长。判定只认真形状。

DRILL_HISTORY_CAP = 100
DRILL_BACKUP_FILES_CAP = 10000
DRILL_DATABASES_CAP = 32


def judged_drill_evidence_ok(payload: Any) -> bool:
    """证据只认 exact dict + 非空 checks，每项 exact dict 且
    ok 恰为 True；任一垃圾/假值整份读 False，绝不忽略坏项。"""
    if type(payload) is not dict:
        return False
    checks = payload.get("checks")
    if type(checks) is not dict or not checks or len(checks) > 1000:
        return False
    for name, check in checks.items():
        if type(name) is not str or not name or len(name) > 256:
            return False
        if type(check) is not dict or check.get("ok") is not True:
            return False
    return True


def parse_drill_evidence(raw: Any) -> bool:
    """有界证据字节判定：重复键/NaN/Infinity 拒绝，垃圾 False。"""
    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        return False

    def _no_dup(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    def _no_const(_value):
        raise ValueError("non-finite constant")

    try:
        payload = json.loads(raw.decode("utf-8"),
                             object_pairs_hook=_no_dup,
                             parse_constant=_no_const)
    except Exception:
        return False
    return judged_drill_evidence_ok(payload)


def judged_drill_status(value: Any) -> Optional[dict]:
    """演练状态计数 exact 形状；篡改缓存垃圾读 None 重算。"""
    if type(value) is not dict or set(value) != {
            "backup_files", "databases", "integrity_ok", "last_drill_ok"}:
        return None
    counts = {}
    for key, cap in (("backup_files", DRILL_BACKUP_FILES_CAP),
                     ("databases", DRILL_DATABASES_CAP),
                     ("integrity_ok", DRILL_DATABASES_CAP)):
        item = value.get(key)
        if type(item) is not int or not 0 <= item <= cap:
            return None
        counts[key] = item
    if counts["integrity_ok"] > counts["databases"]:
        return None
    last = value.get("last_drill_ok")
    if last is not None and type(last) is not bool:
        return None
    return {**counts, "last_drill_ok": last}


def judged_drill_cache_hit(hit: Any, now: Any) -> Optional[dict]:
    """缓存命中须 (有限单调戳, 判定状态) 且未过期/不在未来。"""
    if type(hit) not in (tuple, list) or len(hit) != 2:
        return None
    stamp, result = hit
    if type(stamp) not in (int, float) or type(now) not in (int, float):
        return None
    if not math.isfinite(stamp) or not math.isfinite(now):
        return None
    if not 0 <= now - stamp < 60.0:
        return None
    return judged_drill_status(result)


def judged_drill_history(value: Any) -> list:
    """drills 台账读面：只留判定行、封顶最新 100，垃圾行跳过。"""
    if type(value) is not list:
        return []
    out = []
    for row in value[-1000:]:
        if type(row) is not dict:
            continue
        at = row.get("at")
        if type(at) is not str or not at.strip() or len(at.strip()) > 64:
            continue
        out.append(clean_drill_record(row, at=at.strip()))
    return out[-DRILL_HISTORY_CAP:]


# --- restore-check-b: CLI 计划/回收站记录/项目恢复形状 ---

def judged_sources(value: Any) -> Optional[list]:
    """恢复源选择判定：裸串是一个源（绝不逐字拆），列表逐项真文本
    去重封顶；任一垃圾条目整单拒绝（None），绝不静默部分恢复
    还报成功。None 读 None（调用方用包内源）。"""
    if value is None:
        return None
    if isinstance(value, str):
        text = judged_required_text(value)
        return [text.strip()] if text and text.strip() else None
    if not isinstance(value, (list, tuple)) or len(value) > 64:
        return None
    out: list = []
    for item in value:
        text = judged_required_text(item)
        if text is None or not text.strip():
            return None
        name = text.strip()
        if name not in out:
            out.append(name)
    return out


def judged_entry_size(value: Any) -> Optional[int]:
    """条目字节数：缺失读 0；只有真 int 非负有界，垃圾读 None
    （调用方跳过该条目，绝不 int() 崩/负字节假报）。"""
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 2**63 - 1 else None


def judged_entry_path(value: Any) -> Optional[str]:
    """条目路径真文本；容器绝不 str() repr 当落盘路径。"""
    text = judged_required_text(value)
    if text is None or not text.strip() or len(text) > 4096:
        return None
    return text


def judged_restore_id(value: Any) -> Optional[str]:
    """恢复对象 id：真文本、无空白/控制、封顶；垃圾读 None。"""
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > 256 or any(c.isspace() for c in text):
        return None
    return text


def clean_trash_record(record: Any) -> Optional[dict]:
    """回收站记录读面清洗：容器字段绝不 str() repr 骑行进可见性
    判定/列表回显；垃圾文本读空串、垃圾时间读 None。"""
    if not isinstance(record, dict):
        return None

    def _text(key: str) -> str:
        value = record.get(key)
        if value is None or value == "":
            return ""
        text = judged_required_text(value)
        return text if text is not None else ""

    deleted_at = record.get("deleted_at")
    if isinstance(deleted_at, bool) or not isinstance(
            deleted_at, (int, float)):
        deleted_at = None
    elif deleted_at != deleted_at or deleted_at in (
            float("inf"), float("-inf")) or deleted_at < 0 \
            or deleted_at > 4102444800:
        deleted_at = None
    return {
        "backup_id": _text("backup_id"),
        "approval_id": _text("approval_id"),
        "account": _text("account"),
        "space_id": _text("space_id"),
        "area": _text("area"),
        "path": _text("path"),
        "kind": _text("kind"),
        "deleted_by": _text("deleted_by"),
        "deleted_at": deleted_at,
        "stored_name": _text("stored_name"),
    }


# --- restore-check-c: 归档内形状（backup_manager.restore_backup 输入面） ---
# 归档是破坏性恢复的输入：exists/deleted/from_parent/sqlite 只有真
# bool，假值串 "false" 真值读会删真文件/假成功；容器 content 绝不
# repr 落盘；未知 type 绝不假成功；重复 JSON 键绝不后者胜。判定
# 不过整包拒绝（写第一个文件之前），绝不静默部分恢复还报成功。

_ARCHIVE_TYPES = frozenset({"file", "directory"})
_ARCHIVE_ABSENT_TYPES = frozenset(
    {"file", "directory", "unknown", "skipped_protected"})
_ARCHIVE_FLAGS = ("deleted", "from_parent", "sqlite")
_ARCHIVE_MAX_FILES = 1_000_000


def _exact_bool(value: Any) -> bool:
    return type(value) is bool


def _judged_archive_entry(entry: Any) -> bool:
    """单文件条目形状：旗标真 bool、内容真文本、尺寸真 int。"""
    if type(entry) is not dict:
        return False
    for flag in _ARCHIVE_FLAGS:
        if flag in entry and not _exact_bool(entry[flag]):
            return False
    if "machine_bound" in entry and type(entry["machine_bound"]) is not dict:
        return False
    for key in ("path", "encoding"):
        if key in entry and type(entry[key]) is not str:
            return False
    if entry.get("deleted") is True or entry.get("from_parent") is True:
        return True
    content_b64 = entry.get("content_b64")
    if content_b64 is not None:
        if type(content_b64) is not str:
            return False
    elif type(entry.get("content")) is not str:
        return False
    size = entry.get("size_bytes")
    if size is not None and (
            type(size) is not int or not 0 <= size <= 2**63 - 1):
        return False
    digest = entry.get("sha256")
    if digest is not None and (
            type(digest) is not str or not digest or len(digest) > 128):
        return False
    return True


def clean_archive_data(backup_data: Any) -> Optional[dict]:
    """归档顶层/data/来源/条目全判定；任一垃圾整包读 None 拒绝。"""
    if type(backup_data) is not dict:
        return None
    data = backup_data.get("data")
    if type(data) is not dict or len(data) > 64:
        return None
    total_files = 0
    for source_name, source_data in data.items():
        if type(source_name) is not str or type(source_data) is not dict:
            return None
        exists = source_data.get("exists")
        if not _exact_bool(exists):
            return None
        entry_type = source_data.get("type")
        if not exists:
            if entry_type is not None and entry_type not in (
                    _ARCHIVE_ABSENT_TYPES):
                return None
            continue
        if entry_type not in _ARCHIVE_TYPES:
            return None
        if entry_type == "file":
            if not _judged_archive_entry(source_data):
                return None
            total_files += 1
        else:
            files = source_data.get("files")
            if type(files) is not dict:
                return None
            total_files += len(files)
            if total_files > _ARCHIVE_MAX_FILES:
                return None
            for rel_path, file_info in files.items():
                if type(rel_path) is not str or not _judged_archive_entry(
                        file_info):
                    return None
    return backup_data


def parse_archive_json(raw: Any) -> Optional[dict]:
    """归档 JSON 判定解析：重复键/NaN/Infinity/非 dict 整包拒绝。"""
    import json

    if type(raw) is not bytes:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

    def _no_dup(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate archive key")
            out[key] = value
        return out

    def _no_constant(value):
        raise ValueError("non-finite archive constant")

    try:
        parsed = json.loads(text, object_pairs_hook=_no_dup,
                            parse_constant=_no_constant)
    except (ValueError, RecursionError):
        return None
    return clean_archive_data(parsed)


# --- restore-check-d: CLI stage/commit/rollback shapes ---
from pathlib import Path as _Path, PosixPath as _PosixPath, WindowsPath as _WindowsPath

_CONCRETE_PATHS = (_Path, _PosixPath, _WindowsPath)
_MAX_COMMIT_PAIRS = 100000


def judged_concrete_path(value: Any) -> Optional[_Path]:
    """真 Path 具体类；evil 子类/容器/文本读 None，钩子不跑。"""
    return value if type(value) in _CONCRETE_PATHS else None


def judged_commit_pairs(value: Any) -> Optional[list]:
    """提交清单 exact 形状：list[(stage, final)]、落点不重复。

    垃圾读 None 由调用方整单拒绝（写第一个文件之前）；容器绝不
    repr 进错误、裸串绝不逐字拆、同一落点绝不后写覆盖先写。
    """
    if type(value) is not list or len(value) > _MAX_COMMIT_PAIRS:
        return None
    out = []
    seen = set()
    for item in value:
        if type(item) is not tuple or len(item) != 2:
            return None
        stage = judged_concrete_path(item[0])
        final = judged_concrete_path(item[1])
        if stage is None or final is None or stage == final:
            return None
        key = str(final).casefold()
        if key in seen:
            return None
        seen.add(key)
        out.append((stage, final))
    return out


def judged_stage_plan(value: Any) -> Optional[list]:
    """暂存计划 exact 形状：list[(final, entry dict, size int)]。

    final 文件名须单层真名（空/``.``/``..`` 拒绝，绝不把暂存
    目录本身当文件写）；entry 只认 exact dict；size 只认真 int。
    """
    if type(value) is not list or len(value) > _MAX_COMMIT_PAIRS:
        return None
    out = []
    for item in value:
        if type(item) is not tuple or len(item) != 3:
            return None
        final = judged_concrete_path(item[0])
        if final is None or final.name in ("", ".", "..") \
                or "/" in final.name or "\\" in final.name \
                or "\x00" in final.name:
            return None
        if type(item[1]) is not dict:
            return None
        size = item[2]
        if type(size) is not int or not 0 <= size <= 2**63 - 1:
            return None
        out.append((final, item[1], size))
    return out


def judged_rollback_shapes(created_files: Any, created_dirs: Any,
                           existed: Any) -> tuple:
    """回滚清单清洗：只留真 Path/真文本键，垃圾丢弃不崩不删。"""
    files = [p for p in created_files
             if judged_concrete_path(p) is not None] \
        if type(created_files) is list else []
    dirs = [p for p in created_dirs
            if judged_concrete_path(p) is not None] \
        if type(created_dirs) is list else []
    keys = {k for k in existed
            if type(k) is str and len(k) <= 4096} \
        if type(existed) is set else set()
    return files[:_MAX_COMMIT_PAIRS], dirs[:_MAX_COMMIT_PAIRS], keys
