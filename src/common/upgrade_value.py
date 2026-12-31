"""升级形状判定唯一权威（upgrade-check 20261226）。

download/version 已覆盖下载与版本一致性；本模块管升级模型直构、
自动更新签名门、查版间隔与通知结果形状。假值串绝不真值读
（``"false"`` 不是已验证/已通知/离线），容器绝不 repr 骑行，
坏形状读 None/False 由调用方按各自错误口径拒绝。sha256/size
判定委托 download_value，不另立副本。
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none, DOT_SEGMENTS
from src.common.policy_value import PATH_SEPARATOR_PREFIXES

import math
from typing import Any, Optional

from src.common.download_value import judged_release_size, judged_sha256, judged_signature
from src.common.sanitize_value import judged_text
from src.common.session_value import secret_shaped_text
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import TRAILING_DOT_OR_SPACE
from src.common.policy_value import has_surrogate as _has_surrogate
judged_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

CHANNELS = ("stable", "testing")
_INTERVAL_MIN = 60.0
_INTERVAL_CAP = 366 * 24 * 3600.0
_DELAY_CAP = 366 * 24 * 3600.0
_COUNT_CAP = 10**9


def judged_count(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if value < 0 or value > _COUNT_CAP:
        return None
    return value


def judged_required_text(value: Any) -> Optional[str]:
    text = judged_text(value)
    if text is None or not text.strip():
        return None
    return text


def judged_optional_text(value: Any) -> Any:
    """None 原样；文本原样；其余读 False 哨兵。"""
    if value is None:
        return None
    text = judged_text(value)
    return text if text is not None else False


def judged_channel(value: Any) -> Optional[str]:
    text = judged_text(value)
    if text is None:
        return None
    text = text.strip()
    return text if text in CHANNELS else None


def judged_interval(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        try:
            value = float(value.strip())
        except ValueError:
            return None
    out = finite_number_or_none(value)
    if out is None or out < _INTERVAL_MIN or out > _INTERVAL_CAP:
        return None
    return out


def judged_delay(value: Any) -> Optional[float]:
    out = finite_number_or_none(value)
    if out is None or out < 0 or out > _DELAY_CAP:
        return None
    return out


def judged_path_tuple(value: Any) -> Optional[tuple]:
    """裸串不是路径表（逐字拆是缺陷）；须 tuple/list 且全为非空文本。"""
    if type(value) not in (tuple, list):
        return None
    out = []
    for item in value:
        text = judged_required_text(item)
        if text is None:
            return None
        out.append(text)
    return tuple(out)


def clean_notify_row(row: Any) -> dict:
    """通知结果清洗：ok 只有真 True，channel/detail 只认文本。"""
    if type(row) is dict:
        ok, channel, detail = row.get("ok"), row.get("channel"), row.get("detail")
    elif row is None or type(row) in (str, bytes, list, tuple, int, float, bool):
        return {"channel": "unknown", "ok": False, "detail": ""}
    else:
        ok = getattr(row, "ok", False)
        channel = getattr(row, "channel", "unknown")
        detail = getattr(row, "detail", "")
    channel_text = judged_text(channel)
    detail_text = judged_text(detail)
    return {
        "channel": channel_text.strip() if channel_text and channel_text.strip() else "unknown",
        "ok": judged_flag(ok),
        "detail": detail_text if detail_text is not None else "",
    }


__all__ = [
    "CHANNELS", "clean_notify_row", "judged_channel", "judged_count",
    "judged_delay", "judged_flag", "judged_interval",
    "judged_optional_text", "judged_path_text", "judged_path_tuple", "judged_port",
    "judged_release_size", "clean_commit_marker", "clean_journal_data",
    "clean_mapping", "clean_request",
    "judged_required_text", "judged_sha256", "judged_signature",
    "judged_busy_timeout_ms", "judged_dotted_name", "judged_attr_name",
    "judged_data_paths", "judged_expected_tables",
    "judged_byte_cap", "judged_path_sequence", "clean_status_data",
    "clean_check_state", "clean_notify_results", "clean_backup_migration",
    "judged_bounded_text", "judged_optional_bounded_text",
    "clean_api_check", "clean_operation_record", "clean_member_backup",
    "judged_marker_field", "parse_marker_json", "read_marker_json_file",
    "judged_exact_int", "judged_lock_files", "clean_package_refusal",
    "judged_cmd_path", "parse_bounded_json", "read_bounded_json_file",
]


_SENSITIVE = ("token", "secret", "password", "api_key", "apikey", "credential")
_JOURNAL_TEXT = ("request_id", "message", "from_version", "target_version",
                 "backup_id", "started_at", "updated_at", "app_root",
                 "backup_root", "commit_marker", "recovered_from_phase")
_JOURNAL_MAPS = ("health", "stop", "wait_lock", "recovery_stop",
                 "data_compat", "detail")
_JOURNAL_LISTS = ("pruned_files", "kept_stale_files")


def judged_port(value: Any, *, allow_zero: bool = False) -> Optional[int]:
    # Exact only: subclass comparison/strip hooks never run (a50).
    if type(value) is str:
        text = value.strip()
        if not text.isdecimal() or len(text) > 10:
            return None
        value = int(text)
    if type(value) is not int:
        return None
    low = 0 if allow_zero is True else 1
    return value if low <= value <= 65535 else None


def judged_path_text(value: Any) -> Optional[str]:
    import os
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            return None
    text = judged_text(value)
    # ci-check-a48: a lone-surrogate path crashed lstat encode
    # (UnicodeEncodeError, not OSError) in every reader face.
    if text is None or _has_surrogate(text):
        return None
    return text if text.strip() else None


def clean_mapping(value: Any, _depth: int = 0) -> dict:
    if type(value) is not dict or _depth > 4:
        return {}
    out = {}
    for key, item in value.items():
        if type(key) is not str or any(s in key.lower() for s in _SENSITIVE):
            continue
        if type(item) is dict:
            out[key] = clean_mapping(item, _depth + 1)
        elif type(item) in (list, tuple):
            out[key] = [clean_mapping(i, _depth + 1) if type(i) is dict
                        else i for i in item
                        if type(i) in (str, int, float, bool, dict)][:200]
        elif type(item) in (str, int, float, bool) or item is None:
            if type(item) is float and not math.isfinite(item):
                continue
            out[key] = item
    return out


def clean_journal_data(data: Any, schema: str) -> dict:
    src = data if type(data) is dict else {}
    out: dict = {"schema": schema}
    phase = judged_text(src.get("phase"))
    out["phase"] = phase.strip() if phase and phase.strip() else "idle"
    for key in _JOURNAL_TEXT:
        text = judged_text(src.get(key))
        out[key] = text if text is not None else ""
    out["attempt"] = judged_count(src.get("attempt")) or 0
    out["gateway_pid"] = judged_count(src.get("gateway_pid")) or 0
    out["gateway_port"] = judged_port(src.get("gateway_port"), allow_zero=True) or 0
    events = []
    raw = src.get("events")
    if type(raw) is list:
        for row in raw[-200:]:
            if not isinstance(row, dict):
                continue
            events.append({k: (judged_text(row.get(k)) or "")
                           for k in ("at", "phase", "message")})
    out["events"] = events
    for key in _JOURNAL_MAPS:
        if isinstance(src.get(key), dict):
            out[key] = clean_mapping(src[key])
    for key in _JOURNAL_LISTS:
        paths = judged_path_tuple(src.get(key))
        if paths is not None:
            out[key] = list(paths)
    return out


def clean_commit_marker(data: Any, schema: str) -> Optional[dict]:
    if not type(data) is dict or data.get("schema") != schema:
        return None
    out = {"schema": schema}
    for key in ("committed_at", "from_version", "to_version", "backup_id"):
        text = judged_text(data.get(key))
        out[key] = text if text is not None else ""
    if type(data.get("health")) is dict:
        out["health"] = clean_mapping(data["health"])
    return out


def clean_request(data: Any, schema: str) -> Optional[dict]:
    if not type(data) is dict or data.get("schema") != schema:
        return None
    out = {"schema": schema}
    for key in ("request_id", "version", "app_root", "python", "created_at"):
        text = judged_required_text(data.get(key))
        if text is None:
            return None
        out[key] = text
    port = judged_port(data.get("port"), allow_zero=True)
    if port is None:
        return None
    out["port"] = port
    return out


def judged_busy_timeout_ms(value: Any) -> Optional[int]:
    """SQLite busy_timeout 只认真 int 0..600000，绝不进 f-string 拼接垃圾。"""
    return int_in_range_or_default(value, 0, 600000, None)


def judged_dotted_name(value: Any) -> Optional[str]:
    """模块名只认点分标识符；容器/空白/换行一律 None。"""
    text = judged_required_text(value)
    if text is None:
        return None
    parts = text.strip().split(".")
    if not parts or any(not part.isidentifier() for part in parts):
        return None
    return ".".join(parts)


def judged_attr_name(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    return text if text.isidentifier() else None


def judged_data_paths(value: Any) -> Optional[list]:
    """裸串/单个 Path 是一个路径（逐字拆扫全盘是缺陷）；表须全为路径文本。"""
    import os
    if isinstance(value, (str, os.PathLike)):
        text = judged_path_text(value)
        return [text] if text is not None else None
    if type(value) not in (list, tuple):
        return None
    out = []
    for item in value:
        text = judged_path_text(item)
        if text is None:
            return None
        out.append(text)
    return out


def judged_expected_tables(value: Any) -> Optional[dict]:
    """{db路径: [表名]}；裸串表名是一个表，垃圾条目整单拒绝。"""
    if value is None:
        return {}
    if not isinstance(value, dict):
        return None
    out = {}
    for key, tables in dict.items(value):
        path = judged_path_text(key)
        if path is None:
            return None
        if isinstance(tables, str):
            tables = [tables]
        if type(tables) not in (list, tuple):
            return None
        names = []
        for table in tables:
            name = judged_required_text(table)
            if name is None:
                return None
            names.append(name.strip())
        out[path] = names
    return out


_BYTE_CAP = 64 * 1024 * 1024 * 1024


def judged_byte_cap(value: Any) -> Optional[int]:
    """字节上限只认真 int 1..64GiB；NaN/负数/字符串/bool/天文一律 None。"""
    return int_in_range_or_default(value, 1, _BYTE_CAP, None)


def judged_path_sequence(value: Any) -> Optional[tuple]:
    """裸串/单个 Path 是一个路径（逐字拆是缺陷）；表须全为非空文本。"""
    import os
    if isinstance(value, (str, os.PathLike)):
        text = judged_path_text(value)
        return (text,) if text is not None else None
    if type(value) not in (list, tuple):
        return None
    out = []
    for item in value:
        text = judged_path_text(item)
        if text is None:
            return None
        if text not in out:
            out.append(text)
    return tuple(out)


def _clean_text_field(data: dict, key: str) -> str:
    text = judged_text(data.get(key))
    return text if text is not None else ""


def _clean_optional_field(data: dict, key: str) -> Optional[str]:
    text = judged_text(data.get(key))
    return text if text else None


def clean_status_data(data: Any) -> Optional[dict]:
    """状态文件读面清洗：非 dict 读 None，字段白名单、敏感键不骑行。"""
    if not type(data) is dict:
        return None
    detail = data.get("detail")
    return {
        "phase": _clean_text_field(data, "phase") or "unknown",
        "phase_text": _clean_text_field(data, "phase_text"),
        "message": _clean_text_field(data, "message"),
        "updated_at": _clean_text_field(data, "updated_at"),
        "current_version": _clean_optional_field(data, "current_version"),
        "target_version": _clean_optional_field(data, "target_version"),
        "backup_id": _clean_optional_field(data, "backup_id"),
        "last_error": _clean_optional_field(data, "last_error"),
        "technical_detail": _clean_optional_field(data, "technical_detail"),
        "record_id": _clean_optional_field(data, "record_id"),
        "detail": clean_mapping(detail) if type(detail) is dict else None,
    }


_LEGACY_CHECK_STATUSES = (
    "update_available", "up_to_date", "not_configured",
    "unreachable", "invalid_manifest", "version_unknown",
)


def clean_check_state(data: Any, schema: str) -> Optional[dict]:
    """上次检查记录读面清洗：schema 精确、旗标只认真 True。

    旧版程序目录迁移来的记录没有 schema 字段：只有 status 是
    已知检查状态时才按旧格式收敛（补 schema、白名单字段清洗
    同现行格式）；schema 写错、status 垃圾一律 None，不骑行。"""
    if not type(data) is dict:
        return None
    if data.get("schema") != schema:
        if "schema" in data or \
                data.get("status") not in _LEGACY_CHECK_STATUSES:
            return None
    out = {"schema": schema}
    for key in ("checked_at", "updated_at", "trigger", "status", "message",
                "current_version", "latest_version", "source", "channel",
                "next_check_at", "job_id", "record_id"):
        text = judged_text(data.get(key))
        if text:
            out[key] = text
    out["offline"] = judged_flag(data.get("offline"))
    out["notified"] = judged_flag(data.get("notified"))
    out["notify_results"] = clean_notify_results(data.get("notify_results"))
    return out


def clean_notify_results(value: Any) -> list:
    """通知结果表清洗：裸串逐字拆是缺陷，垃圾读空表。"""
    if type(value) is dict:
        return [clean_notify_row(value)]
    if type(value) not in (list, tuple):
        return []
    return [clean_notify_row(row) for row in value[:200]]


def clean_backup_migration(data: Any, schema: str) -> Optional[dict]:
    """旧备份迁移记录读面清洗：schema 精确、计数判定、敏感键不骑行。"""
    if not type(data) is dict or data.get("schema") != schema:
        return None
    return {
        "schema": schema,
        "from": _clean_text_field(data, "from"),
        "to": _clean_text_field(data, "to"),
        "moved": judged_count(data.get("moved")) or 0,
        "skipped": judged_count(data.get("skipped")) or 0,
        "at": _clean_text_field(data, "at"),
    }


def judged_bounded_text(value: Any, cap: int = 1024) -> str:
    """真文本有界截断；容器/垃圾读空串，绝不 repr 骑行。"""
    if type(cap) is not int:
        return ""
    text = judged_text(value)
    return text[:cap] if text is not None else ""


def judged_optional_bounded_text(value: Any, cap: int = 512) -> Optional[str]:
    if type(cap) is not int:
        return None
    text = judged_bounded_text(value, cap).strip()
    return text or None


_API_CHECK_TEXT = ("status", "message", "channel", "current_version",
                   "latest_version", "source", "checked_at")
_API_RELEASE_TEXT = ("version", "channel", "artifact", "sha256",
                     "signature_algorithm", "notes", "released_at",
                     "file_manifest_sha256")


def clean_api_check(data: Any) -> dict:
    """升级 HTTP 检查结果白名单清洗：敏感/未知键不骑行，旗标只认真 True。"""
    if not type(data) is dict:
        return {}
    out: dict = {}
    for key in _API_CHECK_TEXT:
        if key in data:
            text = judged_bounded_text(data.get(key))
            out[key] = text if text else (
                None if key in ("current_version", "latest_version") else "")
    if "offline" in data:
        out["offline"] = judged_flag(data.get("offline"))
    release = data.get("release")
    if type(release) is dict:
        clean_release: dict = {}
        for key in _API_RELEASE_TEXT:
            if key in release:
                text = judged_bounded_text(release.get(key))
                if text:
                    clean_release[key] = text
        if "size" in release:
            size = judged_release_size(release.get("size"))
            clean_release["size"] = size if size != -1 else None
        if "signature" in release:
            clean_release["signature"] = bool(
                judged_signature(release.get("signature")))
        if "files_count" in release:
            clean_release["files_count"] = judged_count(
                release.get("files_count"))
        if "data_schema_version" in release:
            clean_release["data_schema_version"] = judged_count(
                release.get("data_schema_version"))
        out["release"] = clean_release
    elif "release" in data:
        out["release"] = None
    return out


def clean_operation_record(data: Any) -> Optional[dict]:
    """升级历史行读面清洗：非 dict 读 None，字段有界文本不骑行。"""
    if not type(data) is dict:
        return None
    out = {key: judged_optional_bounded_text(data.get(key))
           for key in ("id", "kind", "status", "created_at",
                       "from_version", "to_version", "backup_id")}
    out["reason"] = judged_bounded_text(data.get("reason"))
    return out


def clean_member_backup(data: Any) -> dict:
    """成员可见备份摘要清洗：旗标只认真 True，计数/文本判定。"""
    src = data if type(data) is dict else {}
    available = judged_flag(src.get("available"))
    return {
        "enabled": available,
        "available": available,
        "configured": judged_flag(src.get("configured")),
        "cross_disk": judged_flag(src.get("cross_disk")),
        "same_volume": judged_flag(src.get("same_volume")),
        "label": judged_bounded_text(src.get("label"), 512),
        "warning": judged_bounded_text(src.get("warning"), 1024),
        "backup_count": judged_count(src.get("backup_count")),
        "last_backup_at": judged_optional_bounded_text(
            src.get("last_backup_at")),
        "last_backup_id": judged_optional_bounded_text(
            src.get("last_backup_id")),
    }


_MARKER_CAP = 64 * 1024
_MARKER_FIELD_CAP = 256


def judged_marker_field(value: Any) -> Optional[str]:
    """标记文本字段：None 读空串；真文本有界单行，容器/控制/双向读 None。"""
    if value is None:
        return ""
    if type(value) is not str or len(value) > _MARKER_FIELD_CAP:
        return None
    for ch in value:
        code = ord(ch)
        if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
            return None
        if code in (0x2028, 0x2029, 0x202A, 0x202B, 0x202C, 0x202D,
                    0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF):
            return None
    return value


def parse_marker_json(raw: Any) -> Optional[dict]:
    """标记 JSON：有界、重复键拒绝、NaN/Infinity 拒绝、只认 dict。"""
    import json as _json
    if type(raw) is bytes:
        if len(raw) > _MARKER_CAP:
            return None
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None
    if type(raw) is not str or len(raw) > _MARKER_CAP:
        return None

    from src.common.json_codec import strict_object_pairs as _pairs, finite_parse_float

    def _constant(_value):
        raise ValueError("non-finite constant")

    try:
        parsed = _json.loads(raw, object_pairs_hook=_pairs,
                             parse_constant=_constant, parse_float=finite_parse_float)
    except (ValueError, RecursionError):
        return None
    return parsed if type(parsed) is dict else None


def read_marker_json_file(path: Any) -> tuple:
    """读标记文件：返回 (missing|unreadable|ok, dict|None)。

    符号链接/非普通文件/超界一律 unreadable，绝不跟随、绝不无界读。
    """
    import os as _os
    import stat as _stat
    text = judged_path_text(path)
    if text is None:
        return ("unreadable", None)
    try:
        info = _os.lstat(text)
    except FileNotFoundError:
        return ("missing", None)
    except OSError:
        return ("unreadable", None)
    if _stat.S_ISLNK(info.st_mode) or not _stat.S_ISREG(info.st_mode):
        return ("unreadable", None)
    if info.st_size > _MARKER_CAP:
        return ("unreadable", None)
    try:
        fd = _os.open(text, _os.O_RDONLY | getattr(_os, "O_NOFOLLOW", 0))
        try:
            raw = _os.read(fd, _MARKER_CAP + 1)
        finally:
            _os.close(fd)
    except OSError:
        return ("unreadable", None)
    parsed = parse_marker_json(raw)
    return ("ok", parsed) if parsed is not None else ("unreadable", None)


# --- upgrade-check-f 20261228: selfupgrade policy/paths/rescue residual ---
# Direct Policy garbage read as config (auto="false" truthy, bool/float
# ints, traversal/secret lock_files), policy.json dup keys last-won
# (approval true->false), unbounded/symlink policy read, refusal
# secrets rode to_dict, a symlink under the test root resolved onto
# the live install, rescue wrote its .cmd before/without hash
# verification and quoted paths could break out of the command line.

_POLICY_FILE_CAP = 256 * 1024
_LOCK_FILES_CAP = 200
_CMD_PATH_CAP = 1024
_CMD_FORBIDDEN = frozenset('"%^&|<>`\r\n')


def judged_exact_int(value: Any, low: int, high: int) -> Optional[int]:
    """Exact int in range; bool/float/str/subclass garbage reads None."""
    if type(value) is not int or type(low) is not int \
            or type(high) is not int:
        return None
    return value if low <= value <= high else None


_secret_shaped = secret_shaped_text  # sole authority (ci-other-cluster-a18)


def judged_lock_files(value: Any) -> Optional[list]:
    """Package-refusal lock list: bounded relative paths, no shadows.

    Absolute/traversal/ADS/Windows-device/trailing-dot segments,
    control/bidi/secret shapes and casefold duplicates refuse the
    whole list (a second spelling must not hide a locked file).
    """
    from src.common.sanitize_value import windows_reserved
    if type(value) is not list or not 1 <= len(value) <= _LOCK_FILES_CAP:
        return None
    out: list = []
    seen: set = set()
    for item in value:
        if judged_marker_field(item) is None or not item.strip():
            return None
        text = item.strip()
        if len(text) > 256 or _secret_shaped(text):
            return None
        if text.startswith(PATH_SEPARATOR_PREFIXES) or ":" in text:
            return None
        segments = text.replace("\\", "/").split("/")
        if any(not seg or seg in DOT_SEGMENTS or seg.endswith(TRAILING_DOT_OR_SPACE)
               or windows_reserved(seg) for seg in segments):
            return None
        key = text.replace("\\", "/").casefold()
        if key in seen:
            return None
        seen.add(key)
        out.append(text)
    return out


def _clean_refusal_value(value: Any, depth: int) -> Any:
    if depth > 3:
        return None
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        return value if abs(value) <= _COUNT_CAP else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        if len(value) > 512 or judged_marker_field(value) is None \
                or _secret_shaped(value):
            return None
        return value
    if type(value) is list:
        if len(value) > 200:
            return None
        out = [_clean_refusal_value(item, depth + 1) for item in value]
        return out if all(item is not None or raw is None
                          for item, raw in zip(out, value)) else None
    if type(value) is dict:
        return _clean_refusal_map(value, depth + 1)
    return None


def _clean_refusal_map(value: Any, depth: int) -> Optional[dict]:
    if type(value) is not dict or len(value) > 100 or depth > 3:
        return None
    out: dict = {}
    for key, item in value.items():
        if type(key) is not str or not key or len(key) > 128 \
                or judged_marker_field(key) is None \
                or any(s in key.casefold() for s in _SENSITIVE) \
                or _secret_shaped(key):
            continue
        cleaned = _clean_refusal_value(item, depth)
        if cleaned is None and item is not None:
            continue
        out[key] = cleaned
    return out


def clean_package_refusal(value: Any) -> Optional[dict]:
    """Refusal map with judged lock_files; sensitive keys never ride."""
    if type(value) is not dict:
        return None
    lock_files = judged_lock_files(value.get("lock_files"))
    if lock_files is None:
        return None
    cleaned = _clean_refusal_map(
        {k: v for k, v in value.items() if k != "lock_files"}, 0)
    if cleaned is None:
        return None
    cleaned["lock_files"] = lock_files
    return cleaned


def judged_cmd_path(value: Any) -> Optional[str]:
    """Path safe inside a quoted .cmd line; quote/%/control refuse."""
    text = judged_path_text(value)
    if text is None or len(text) > _CMD_PATH_CAP:
        return None
    if any(ch in _CMD_FORBIDDEN or ord(ch) < 0x20 or ord(ch) == 0x7F
           for ch in text):
        return None
    if any(ord(ch) in (0x2028, 0x2029, 0x202A, 0x202B, 0x202C, 0x202D,
                       0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF)
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    # ci-other-cluster-b2: a directory name is a topic, not a
    # credential -- whole-path secret judgement refused legit
    # install dirs whose name merely mentions policy/secret
    # (pytest tmp dirs).  Judge per segment: a segment that
    # itself is a secret value or a label=value assignment
    # still refuses; topic segments keep.
    from src.common.redaction import contains_secret
    for segment in text.replace("\\", "/").split("/"):
        if not segment:
            continue
        if contains_secret(segment):
            return None
        head, sep, tail = segment.partition("=")
        if sep and tail and head.strip("._-").casefold() in (
                "password", "passwd", "secret", "token",
                "api-key", "apikey", "api_key", "credential",
                "private-key", "private_key"):
            return None
    if text != text.strip() or text.endswith(("\\", "/")):
        return None
    return text


def parse_bounded_json(raw: Any, cap: int) -> Optional[dict]:
    """Bounded dict JSON: dup keys / non-finite constants refuse."""
    import json as _json
    if type(cap) is not int:
        return None
    if type(raw) is bytes:
        if len(raw) > cap:
            return None
        try:
            raw = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            return None
    if type(raw) is not str or len(raw) > cap:
        return None

    from src.common.json_codec import strict_object_pairs as _pairs, finite_parse_float

    def _constant(_value):
        raise ValueError("non-finite constant")

    try:
        parsed = _json.loads(raw, object_pairs_hook=_pairs,
                             parse_constant=_constant, parse_float=finite_parse_float)
    except (ValueError, RecursionError):
        return None
    return parsed if type(parsed) is dict else None


def read_bounded_json_file(path: Any, cap: int = _POLICY_FILE_CAP) -> tuple:
    """(missing|unreadable|ok, dict|None); symlink/oversize refuse."""
    if type(cap) is not int or cap < 0:
        return ("unreadable", None)
    import os as _os
    import stat as _stat
    text = judged_path_text(path)
    if text is None:
        return ("unreadable", None)
    try:
        info = _os.lstat(text)
    except FileNotFoundError:
        return ("missing", None)
    except OSError:
        return ("unreadable", None)
    if _stat.S_ISLNK(info.st_mode) or not _stat.S_ISREG(info.st_mode) \
            or info.st_size > cap:
        return ("unreadable", None)
    try:
        fd = _os.open(text, _os.O_RDONLY | getattr(_os, "O_NOFOLLOW", 0))
        try:
            raw = _os.read(fd, info.st_size + 1)
        finally:
            _os.close(fd)
    except OSError:
        return ("unreadable", None)
    parsed = parse_bounded_json(raw, cap)
    return ("ok", parsed) if parsed is not None else ("unreadable", None)
