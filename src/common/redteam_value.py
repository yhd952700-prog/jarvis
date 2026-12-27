"""红队安检形状判定唯一权威（redteam-check 20261227）。

残留面：security/redteam_selfcheck 运行/状态读面/发现建任务。
垃圾形状曾崩溃（检查返回裸串/字典/缺指纹、容器 check 名）、
假报（空检查集跑全部、篡改状态文件原样回吐含秘密字段且
findings>0 仍报 ok）、容器 repr 骑行进任务账本。通用文本
判定委托 gate_value，不另立副本。
"""
from __future__ import annotations

import hashlib
import math
from typing import Any, Dict, List, Optional

from src.common.gate_value import gate_identity_or_none

__all__ = [
    "clean_finding", "clean_findings", "clean_status",
    "finding_or_raise", "never_run_status",
]

_MAX_FINDINGS = 1000
_MAX_DETAIL = 500
_STATES = ("ok", "findings", "error", "never_run")


def _text(value: Any, limit: int) -> Optional[str]:
    text = gate_identity_or_none(value)
    if not text or len(text) > limit:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def _fingerprint(check: str, detail: str) -> str:
    return hashlib.sha256(
        f"{check}\0{detail}".encode()).hexdigest()[:16]


def finding_or_raise(check: Any, detail: Any) -> Dict[str, Any]:
    clean_check = _text(check, 100)
    clean_detail = _text(detail, _MAX_DETAIL)
    if clean_check is None or clean_detail is None:
        raise ValueError("finding check/detail must be clean text")
    return {"check": clean_check, "detail": clean_detail,
            "fingerprint": _fingerprint(clean_check, clean_detail)}


def clean_finding(item: Any) -> Optional[Dict[str, Any]]:
    """读面：指纹一律按 check+detail 重算，容器/篡改指纹不骑行。"""
    if not isinstance(item, dict):
        return None
    check = _text(item.get("check"), 100)
    detail = _text(item.get("detail"), _MAX_DETAIL)
    if check is None or detail is None:
        return None
    return {"check": check, "detail": detail,
            "fingerprint": _fingerprint(check, detail)}


def clean_findings(raw: Any) -> Optional[List[Dict[str, Any]]]:
    """检查返回值：只认 list/tuple 且条条合法，否则整项判坏。

    返回 None 表示形状垃圾（调用方记该检查 error，不假报通过）；
    合法空列表返回 []。
    """
    if not isinstance(raw, (list, tuple)) or len(raw) > _MAX_FINDINGS:
        return None
    out: List[Dict[str, Any]] = []
    seen = set()
    for item in raw:
        finding = clean_finding(item)
        if finding is None:
            return None
        if finding["fingerprint"] not in seen:
            seen.add(finding["fingerprint"])
            out.append(finding)
    return out


def never_run_status() -> Dict[str, Any]:
    return {"state": "never_run", "checks_run": 0, "findings": 0,
            "finding_checks": [], "tasks_created": 0, "errors": [],
            "ran_at": None, "duration_seconds": None}


def _count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(max(value, 0), _MAX_FINDINGS)


def _names(value: Any) -> List[str]:
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value[:_MAX_FINDINGS]:
        text = _text(item, 100)
        if text and text not in out:
            out.append(text)
    return out


def _moment(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return number


def clean_status(data: Any) -> Dict[str, Any]:
    """状态读面：白名单字段、计数判定、状态与计数一致才报 ok。"""
    if not isinstance(data, dict):
        return never_run_status()
    state = data.get("state")
    if state not in _STATES:
        return never_run_status()
    findings = _count(data.get("findings"))
    errors = _names(data.get("errors"))
    if errors and state == "ok":
        state = "error"
    elif findings and state == "ok":
        state = "findings"
    return {
        "state": state,
        "checks_run": _count(data.get("checks_run")),
        "findings": findings,
        "finding_checks": _names(data.get("finding_checks")),
        "tasks_created": _count(data.get("tasks_created")),
        "errors": errors,
        "ran_at": _moment(data.get("ran_at")),
        "duration_seconds": _moment(data.get("duration_seconds")),
    }
