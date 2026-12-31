"""云形状判定唯一权威（cloud-check 20261226）。

snapshot-check 已覆盖 sidecar/settings 旗标与清单清洗；本模块管
残留面：云上传 provider 结果（假 ``ok`` 绝不报已上传、敏感键
绝不骑行、provider 拿到的 meta 不带 token）、settings 白名单
（未知/敏感键不落盘）、create/delete 参数（容器 actor/scope/
passphrase/label 与假 is_root 在导出前拒绝）。通用判定委托
upgrade_value/snapshot_value，不另立副本。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.snapshot_value import clean_public_meta, judged_retention
from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "clean_restore_result", "clean_settings", "clean_upload_meta",
    "clean_upload_result",
    "judged_actor", "judged_label", "judged_passphrase", "judged_scope",
]

SCOPES = ("all", "self")
_UPLOAD_RESULT_KEYS = ("remote_id", "url", "message", "status")


def judged_actor(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if not text:
        return None
    # Actor judgement is the actor authority, not a local
    # strip (actor-check-c): filler/QP-secret/entity/
    # ideographic-dot/injection cloud actors rode beside the
    # bare actor; alice smith / cafe keep, fullwidth folds
    # to the one identity.
    from src.common.actor_value import identity_text_or_empty

    return identity_text_or_empty(text, 512) or None


def judged_scope(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip().lower()
    return text if text in SCOPES else None


def judged_passphrase(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None or len(text) < 8 or len(text) > 256:
        return None
    return text


def judged_label(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = judged_required_text(value)
    return text.strip()[:80] if text else None


def clean_settings(value: Any) -> dict:
    """settings 白名单：只留 retention/cloud_upload_enabled 两键，
    均经判定；未知/敏感键不落盘、不骑行。"""
    row = value if isinstance(value, dict) else {}
    out: dict = {}
    if "retention" in row:
        out["retention"] = judged_retention(
            row.get("retention"), default=5, low=1, high=100)
    if "cloud_upload_enabled" in row:
        out["cloud_upload_enabled"] = judged_flag(
            row.get("cloud_upload_enabled"))
    return out


def clean_upload_meta(meta: Any) -> dict:
    """给 provider 的 meta：公开清单字段，不带 token/approval_id。"""
    return clean_public_meta(meta)


def clean_upload_result(value: Any) -> Optional[dict]:
    """provider 结果：只有 dict 且 ok 真 True 才算上传成功；
    成功也只回白名单标量字段，敏感/嵌套不骑行。坏形状读 None。"""
    if not isinstance(value, dict) or not judged_flag(value.get("ok")):
        return None
    out: dict = {"ok": True}
    for key in _UPLOAD_RESULT_KEYS:
        text = _redacted(value.get(key), 500)
        if text:
            out[key] = text
    return out


_RESTORE_TEXT_KEYS = ("kind", "base_bundle_id", "root_principal",
                      "imported_by", "mode")
_RESTORE_COUNT_KEYS = ("accounts", "credentials", "models",
                       "model_keys_restored", "memory_migrated", "merged")
_RESTORE_REPORT_KEYS = ("files", "employees", "goals", "knowledge",
                        "workbench", "knowledge_enterprise", "memory",
                        "conversations", "kernel_memory",
                        "personal_context")
_RESTORE_REPORT_FIELDS = ("restored", "skipped", "imported", "chunks",
                          "groups", "bots", "documents", "memories",
                          "entries", "total", "count")


def _redacted(value: Any, cap: int) -> str:
    text = judged_required_text(value)
    if not text:
        return ""
    from src.common.redaction import redact_text

    return redact_text(text.strip())[:cap]


def clean_restore_result(value: Any) -> Optional[dict]:
    """恢复结果：只有 dict 且 ok 真 True 才算恢复成功；计数/报告
    只认判定整数，文本脱敏，token/manifest/嵌套垃圾不骑行。
    坏形状/假 ok 读 None，调用方中性报错绝不假报恢复。"""
    if not isinstance(value, dict) or not judged_flag(value.get("ok")):
        return None
    from src.common.backup_value import judged_size

    def _count(v: Any) -> int:
        size = judged_size(v)
        return size if size is not None else 0

    out: dict = {"ok": True,
                 "base_missing": judged_flag(value.get("base_missing"))}
    for key in _RESTORE_TEXT_KEYS:
        text = _redacted(value.get(key), 200)
        if text:
            out[key] = text
    for key in _RESTORE_COUNT_KEYS:
        if key in value:
            out[key] = _count(value.get(key))
    for key in _RESTORE_REPORT_KEYS:
        row = value.get(key)
        if isinstance(row, dict):
            out[key] = {f: _count(row.get(f))
                        for f in _RESTORE_REPORT_FIELDS if f in row}
    notice = _redacted(value.get("notice"), 2000)
    if notice:
        out["notice"] = notice
    return out
