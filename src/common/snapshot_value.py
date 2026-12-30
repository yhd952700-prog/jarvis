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
    "meta_visible", "judged_sha256", "judged_entry_kind",
    "judged_relpath_text", "clean_export_meta", "clean_key_tables",
    "clean_backup_list_row", "judged_list_limit",
    "meta_filename_matches", "bundle_size_matches",
    "clean_create_result", "clean_stored_meta",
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
    """排序只认快照编号里的时间戳；created_at 是可改坏的文本，
    垃圾未来时间绝不把旧快照顶成最新、把真新快照修剪掉。"""
    row = meta if isinstance(meta, dict) else {}
    snapshot_id = judged_snapshot_id(row.get("snapshot_id"))
    # Stamp only (snap-YYYYMMDDTHHMMSSZ-xxxxxx): the random suffix
    # must not order same-second snapshots, or retention prunes the
    # newer one at random; caller mtime breaks the tie instead.
    return snapshot_id[5:21] if snapshot_id else ""


def meta_filename_matches(meta: Any, filename_id: Any) -> bool:
    """清单文件须自称同一编号；不一致的 sidecar 不进清单，
    否则修剪会按 meta 编号删掉另一份真快照、留孤儿文件。"""
    row = meta if isinstance(meta, dict) else {}
    wanted = judged_snapshot_id(filename_id)
    return wanted is not None and judged_snapshot_id(
        row.get("snapshot_id")) == wanted


def bundle_size_matches(meta: Any, size: Any) -> bool:
    """meta 记的 bundle_bytes 须与包体实长对账；对不上即篡改/
    截断证据，不进恢复。计数判定委托 backup_value。"""
    row = meta if isinstance(meta, dict) else {}
    claimed = judged_size(row.get("bundle_bytes"))
    actual = judged_size(size)
    return claimed is not None and actual is not None and claimed == actual


def clean_create_result(result: Any, *, scope: Any,
                        bundle_bytes: Any) -> dict:
    """create 导出结果面清洗：非 dict 读 {}，容器 bundle_id/
    scope/notice 不骑行 meta/审计/回包；scope 用已判定入参，
    bundle_bytes 用落盘实长，不信结果自报计数。"""
    row = result if isinstance(result, dict) else {}
    manifest = row.get("manifest") if isinstance(
        row.get("manifest"), dict) else {}
    return {
        "bundle_id": _text(row.get("bundle_id"), 128),
        "scope": _text(scope, 32),
        "members": _count(row.get("members")),
        "files": _count(manifest.get("files")),
        "bytes": _count(manifest.get("bytes")),
        "bundle_bytes": _count(bundle_bytes),
        "notice": _text(row.get("notice"), 500),
    }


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


# --- snapshot-check-b: upgrade snapshot export/list/resolve ---

def judged_sha256(value: Any) -> Optional[str]:
    """真 sha256 十六进制（归一小写）；空/垃圾/容器 None，
    未核验文件绝不导出。"""
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip().lower()
    return text if _SHA256_RE.match(text) else None


def judged_entry_kind(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    return text if text in ("data", "extra") else None


def judged_relpath_text(value: Any) -> Optional[str]:
    """条目相对路径只认真文本，容器绝不 str() repr 成路径。"""
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    return text or None


def clean_export_meta(meta: Any, fallback_id: Any) -> dict:
    """导出 snapshot.json 的 meta 面：非 dict 读 {}，容器字段
    不骑行，backup_id 只认单层名否则回目录名。"""
    from src.common.backup_value import judged_backup_id

    row = meta if isinstance(meta, dict) else {}
    return {
        "backup_id": judged_backup_id(row.get("backup_id"))
        or judged_backup_id(fallback_id) or "",
        "from_version": _text(row.get("from_version"), 64),
        "to_version": _text(row.get("to_version"), 64),
    }


def clean_key_tables(value: Any) -> dict:
    """key_tables 是 dict[str, list[str]]；垃圾条目丢弃不骑行。"""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, tables in value.items():
        name = judged_required_text(key)
        if name is None or not isinstance(tables, (list, tuple)):
            continue
        cleaned = [t.strip()[:200] for t in tables
                   if judged_required_text(t)]
        out[name.strip()[:200]] = cleaned
    return out


def clean_backup_list_row(meta: Any, *, fallback_id: str,
                          has_data_snapshot: bool, path: str) -> dict:
    """升级快照清单一行：计数只认真 int，文本/容器清洗。"""
    from src.common.backup_value import judged_backup_id

    row = meta if isinstance(meta, dict) else {}
    return {
        "backup_id": judged_backup_id(row.get("backup_id"))
        or judged_backup_id(fallback_id) or "",
        "created_at": _text(row.get("created_at"), 64),
        "from_version": _text(row.get("from_version"), 64),
        "to_version": _text(row.get("to_version"), 64),
        "code_file_count": _count(row.get("code_file_count")),
        "data_file_count": _count(row.get("data_file_count")),
        "data_sqlite_count": _count(row.get("data_sqlite_count")),
        "data_total_bytes": _count(row.get("data_total_bytes")),
        "key_tables": clean_key_tables(row.get("key_tables")),
        "has_data_snapshot": judged_flag(has_data_snapshot),
        "path": path,
    }


def judged_list_limit(value: Any, *, default: int = 50) -> int:
    """清单 limit 只认真 int 钳 [1, 10000]；垃圾回默认不崩。"""
    return judged_retention(value, default=default, low=1, high=10000)


def clean_stored_meta(meta: Any) -> dict:
    """盘上 sidecar 清洗：只留已知字段且逐项判定，token/未知键/
    巨型 label 不骑行内部清单；归属/校验字段保活供可见性与恢复。"""
    row = meta if isinstance(meta, dict) else {}
    public = clean_public_meta(row)
    return {
        "format": _text(row.get("format"), 64),
        "snapshot_id": public["snapshot_id"],
        "bundle_id": _text(row.get("bundle_id"), 128),
        "created_at": public["created_at"],
        "label": public["label"],
        "scope": public["scope"],
        "exported_by": _text(row.get("exported_by"), 200),
        "members": public["members"],
        "files": public["files"],
        "bytes": public["bytes"],
        "bundle_bytes": public["bundle_bytes"],
        "bundle_sha256": judged_sha256(row.get("bundle_sha256")) or "",
    }


# --- snapshot-check-d: dual snapshot adapters ---

def judged_snapshot_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_snapshot_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_snapshot_params(value: Any) -> Optional[dict]:
    # org facts carry numeric equality tokens (token/parent_token/
    # reports_token); generic secret cleaner would drop them and
    # break validation. Token-domain cleaner keeps numeric facts,
    # drops secret-named keys.
    from collections.abc import Mapping

    from src.common.token_value import judged_token_params
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        return None
    node_tokens = value.get("node_tokens")
    rest = {k: v for k, v in value.items() if k != "node_tokens"}
    cleaned = judged_token_params(
        rest, ("token", "parent_token", "reports_token",
               "node_token"))
    if cleaned is None:
        return None
    if node_tokens is not None:
        if not isinstance(node_tokens, (list, tuple)) \
                or len(node_tokens) > 100000 or any(
                    not isinstance(t, int) or isinstance(t, bool)
                    for t in node_tokens):
            return None
        cleaned["node_tokens"] = list(node_tokens)
    return cleaned


def snapshot_error_parts(error: Any, label: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = label
    return parts


_KERNEL_VERDICTS = {
    "present": {"outcome": "present", "has_instance": True},
    "absent": {"outcome": "absent", "has_instance": False},
    "reason_entry": {"outcome": "reason_entry",
                     "reason_source": "entry"},
    "reason_default": {"outcome": "reason_default",
                       "reason_source": "default"},
    "lifecycle_null": {"outcome": "lifecycle_null",
                       "lifecycle_source": "null"},
    "lifecycle_enum": {"outcome": "lifecycle_enum",
                       "lifecycle_source": "enum_value"},
    "lifecycle_str": {"outcome": "lifecycle_str",
                      "lifecycle_source": "str"},
    "probe_lifecycle": {"outcome": "probe_lifecycle"},
    "skip": {"outcome": "skip", "include": False},
    "include": {"outcome": "include", "include": True},
    "exclude": {"outcome": "exclude", "include": False},
}

_ORG_CODES = frozenset({
    "structure_invalid", "node_invalid", "parent_missing", "cycle",
    "assignment_invalid", "reports_missing",
    "node_numeric_invalid", "assignment_numeric_invalid",
})


def kernels_snapshot_verdict_or_none(value: Any) -> Optional[dict]:
    """只认 TS 核真发形状（精确键值）；垃圾 None fail-closed。"""
    if not isinstance(value, dict):
        return None
    outcome = value.get("outcome")
    if not isinstance(outcome, str):
        return None
    expected = _KERNEL_VERDICTS.get(outcome)
    if expected is None or value != expected:
        return None
    return dict(expected)


def org_snapshot_verdict_or_none(value: Any) -> Optional[dict]:
    if not isinstance(value, dict):
        return None
    if value == {"outcome": "ok"}:
        return {"outcome": "ok"}
    if set(value) == {"outcome", "ref"} \
            and value.get("outcome") == "replay" \
            and isinstance(value["ref"], int) \
            and not isinstance(value["ref"], bool) \
            and 0 <= value["ref"] <= 1000000:
        return {"outcome": "replay", "ref": value["ref"]}
    if set(value) == {"outcome", "code"} \
            and value.get("outcome") == "invalid" \
            and isinstance(value.get("code"), str) \
            and value["code"] in _ORG_CODES:
        return {"outcome": "invalid", "code": value["code"]}
    return None
