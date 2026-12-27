"""上传会话形状判定唯一权威（upload-check 2026-12-27）。

此前 tus 会话记录从磁盘 JSON 原样载入：内层 ``id`` 可写成
``../../victim``，discard/finalize 拿它拼路径删/搬 tus 目录外
文件；``length`` 容器崩 ``int()``、字符串/bool/负数/天文数照收
（篡改 length 绕 10MB 上限续传灌盘）；``expires_at`` 容器/inf
崩过期头；filename/path/account/principal 容器直达路由判定。
垃圾 upload id 在 HEAD/PATCH/DELETE 抛 ValueError 变 500，
不是中性 404。Upload-Metadata 对数/键/值无界、重复键后者
静默覆盖。

现记录载入同一判定：内层 id 必须与文件名 id 逐字一致，
length 只认上限内真整数，文本有界真类型、时刻有限数，
未知键丢弃，垃圾整体 fail-closed（None）。metadata 上限
常量在此，解析仍归 tus 协议层。
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional

_ID_RE = re.compile(r"^[0-9a-f]{32}$")

MAX_METADATA_PAIRS = 32
MAX_METADATA_KEY = 64
MAX_METADATA_VALUE = 4096
# Raw header bound checked before splitting: 32 pairs of a 64-char
# key plus a base64 4096-byte value fit well under this.
MAX_METADATA_RAW = 200_000
# On-disk session record bound checked before json parsing.
MAX_RECORD_BYTES = 65_536
# Clock skew tolerated when judging session timestamps against now.
MAX_CLOCK_SKEW = 300.0

# 2100-01-01 UTC; session timestamps beyond this are tampering.
_MAX_EPOCH = 4_102_444_800.0


def judged_upload_id(value: Any) -> Optional[str]:
    if isinstance(value, str) and _ID_RE.match(value):
        return value
    return None


def _text(value: Any, limit: int, *, allow_empty: bool = False
          ) -> Optional[str]:
    if not isinstance(value, str) or len(value) > limit:
        return None
    if not allow_empty and not value:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def _epoch(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    parsed = float(value)
    if not math.isfinite(parsed) or not 0 <= parsed <= _MAX_EPOCH:
        return None
    return parsed


def judged_metadata_key(value: Any) -> Optional[str]:
    """Metadata keys are printable ASCII tokens, never controls."""
    if not isinstance(value, str) or not value \
            or len(value) > MAX_METADATA_KEY:
        return None
    if any(not 0x21 <= ord(c) <= 0x7E or c == "," for c in value):
        return None
    return value


def judged_metadata_value(value: Any) -> Optional[str]:
    """Decoded metadata values carry no control characters.

    A NUL/newline filename or path must be refused at the protocol
    edge, not ride into routing and filesystem calls.
    """
    if not isinstance(value, str) or len(value) > MAX_METADATA_VALUE:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def judged_part_offset(size: Any, length: Any) -> Optional[int]:
    """A .part size is a true offset only within the declared length."""
    if isinstance(size, bool) or not isinstance(size, int):
        return None
    if isinstance(length, bool) or not isinstance(length, int):
        return None
    if not 0 <= size <= length:
        return None
    return size


def judged_tus_record(record: Any, upload_id: Any,
                      max_length: int, *, now: Any = None,
                      max_ttl: Any = None) -> Optional[Dict[str, Any]]:
    """Judge an on-disk tus session record; garbage reads None."""
    judged_id = judged_upload_id(upload_id)
    if judged_id is None or not isinstance(record, dict):
        return None
    if record.get("id") != judged_id:
        return None
    principal = _text(record.get("principal"), 256)
    filename = _text(record.get("filename"), 255)
    path = _text(record.get("path", ""), 2048, allow_empty=True)
    logical = _text(record.get("logical_path", ""), 4096,
                    allow_empty=True)
    account_raw = record.get("account")
    account = None if account_raw is None else _text(account_raw, 256)
    if principal is None or filename is None or path is None \
            or logical is None \
            or (account_raw is not None and account is None):
        return None
    length = record.get("length")
    if isinstance(length, bool) or not isinstance(length, int) \
            or not 0 <= length <= max_length:
        return None
    created = _epoch(record.get("created_at"))
    expires = _epoch(record.get("expires_at"))
    if created is None or expires is None:
        return None
    # tus-check: a tampered expires_at at the 2100 cap never expired
    # and pinned its .part forever. When the caller supplies now and
    # the session TTL, expiry may lead now by at most TTL + skew
    # (sliding refresh rewrites expires_at, so this never rejects a
    # live session) and creation may not sit in the future.
    if isinstance(now, (int, float)) and not isinstance(now, bool) \
            and math.isfinite(float(now)):
        if created > float(now) + MAX_CLOCK_SKEW:
            return None
        if isinstance(max_ttl, (int, float)) \
                and not isinstance(max_ttl, bool) \
                and math.isfinite(float(max_ttl)) and float(max_ttl) > 0 \
                and expires > float(now) + float(max_ttl) + MAX_CLOCK_SKEW:
            return None
    return {
        "id": judged_id,
        "principal": principal,
        "account": account,
        "path": path,
        "filename": filename,
        "logical_path": logical,
        "length": length,
        "created_at": created,
        "expires_at": expires,
    }


# --- upload dual-adapter judgement (upload-check-b 20261227) ---
# Envelope/method/params/error delegate failure_value; verdicts
# only accept each TS core's real shapes. Probe-proven before:
# container space repr (secret) into IPC, unhashable method and
# bare-string params crashed build, secret params rode, non-
# mapping response/error crashed unwrap, container error repr
# echoed, transport/sidecar exceptions echoed raw text, garbage
# resumable action created a session and committed a negative
# offset, tampered scan ok="false" read ok=True, multipart
# raise source crashed / garbage check echoed.

def judged_upload_space(value):
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_upload_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_upload_params(value):
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def upload_error_parts(error, core_label):
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{core_label} core refused"
    return parts


_RESUMABLE_ACTIONS = {
    "create": {"create_ok", "refuse_space", "refuse_total",
               "refuse_filename"},
    "append": {"append_ok", "refuse_not_found", "refuse_complete",
               "refuse_offset", "refuse_exceeds"},
    "complete": {"complete_ok", "refuse_not_found",
                 "refuse_incomplete"},
}


def resumable_verdict_or_none(phase, verdict,
                              expected_new_offset=None):
    """Only the TS resumable core's real verdict shape per phase."""
    if type(verdict) is not dict:
        return None
    if phase == "append_commit":
        if set(verdict) != {"action", "new_offset_text"}:
            return None
        if verdict["action"] != "append_commit":
            return None
        text = verdict["new_offset_text"]
        if type(text) is not str or not re.fullmatch(
                r"0|[1-9][0-9]{0,18}", text):
            return None
        if expected_new_offset is not None \
                and int(text) != expected_new_offset:
            return None
        return {"action": "append_commit", "new_offset_text": text}
    actions = _RESUMABLE_ACTIONS.get(phase)
    if actions is None or set(verdict) != {"action"}:
        return None
    if type(verdict["action"]) is not str \
            or verdict["action"] not in actions:
        return None
    return {"action": verdict["action"]}


_SCAN_FINDINGS = frozenset({
    "eicar_test_signature", "archive_corrupt",
    "archive_too_many_entries", "archive_uncompressed_too_large",
    "archive_bomb_ratio", "archive_path_traversal",
    "office_macro_present", "ole_compound_legacy_office",
})


def scan_verdict_or_none(phase, verdict, finding_count=None):
    """Only the TS upload-scan core's real verdict shape; a
    tampered ok/findings never reads as a clean scan."""
    if type(verdict) is not dict:
        return None
    if phase == "preliminary":
        if set(verdict) != {"findings", "run_clamav"}:
            return None
        findings = verdict["findings"]
        if type(findings) is not list or len(findings) > 16 \
                or any(type(f) is not str
                       or f not in _SCAN_FINDINGS for f in findings) \
                or len(set(findings)) != len(findings):
            return None
        if type(verdict["run_clamav"]) is not bool \
                or verdict["run_clamav"] != (len(findings) == 0):
            return None
        return {"findings": list(findings),
                "run_clamav": verdict["run_clamav"]}
    if phase == "final":
        if set(verdict) != {"append", "scanner", "ok"}:
            return None
        append = verdict["append"]
        if append not in (None, "clamav_unavailable",
                          "clamav_infected"):
            return None
        scanner = verdict["scanner"]
        if scanner not in ("builtin-archive",
                           "clamav+builtin-archive"):
            return None
        if type(verdict["ok"]) is not bool:
            return None
        # Consistency with the TS core: ok only when nothing was
        # found before and ClamAV appended no finding.
        if verdict["ok"] and (append is not None
                              or (finding_count or 0) > 0):
            return None
        if append == "clamav_infected" \
                and scanner != "clamav+builtin-archive":
            return None
        return {"append": append, "scanner": scanner,
                "ok": verdict["ok"]}
    return None


_MULTIPART_CHECKS = {
    "form_gate": {"empty"},
    "field_gate": {"name", "value", "filename", "content_type"},
    "disposition_gate": {"disposition_filename"},
}


def multipart_verdict_or_none(phase, verdict, error_sources=None):
    """Only the TS multipart core's real verdict shape; raise
    source must be a probed error source the caller holds
    (adapter level: a bounded token, caller re-judges)."""
    if type(verdict) is not dict:
        return None
    action = verdict.get("action")
    if action == "ok" and set(verdict) == {"action"}:
        return {"action": "ok"}
    if action == "raise" and set(verdict) == {"action", "source"}:
        source = verdict["source"]
        if type(source) is str and (
                re.fullmatch(r"[a-z_]{1,32}", source)
                if error_sources is None
                else source in error_sources):
            return {"action": "raise", "source": source}
        return None
    if action == "refuse" and set(verdict) == {"action", "check"}:
        if type(verdict["check"]) is str and verdict["check"] \
                in _MULTIPART_CHECKS.get(phase, set()):
            return {"action": "refuse", "check": verdict["check"]}
        return None
    return None
