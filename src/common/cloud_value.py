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
    "clean_settings", "clean_upload_meta", "clean_upload_result",
    "judged_actor", "judged_label", "judged_passphrase", "judged_scope",
]

SCOPES = ("all", "self")
_UPLOAD_RESULT_KEYS = ("remote_id", "url", "message", "status")


def judged_actor(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    return text.strip() if text else None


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
    if value is None or value == "":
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
        text = judged_required_text(value.get(key))
        if text:
            out[key] = text.strip()[:500]
    return out
