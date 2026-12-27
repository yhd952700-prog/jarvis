"""社媒排期草稿队列一期（创作组候选审计 2026-12-21）。

只排期、不发布：草稿到期仅列入待审批清单，状态绝不自动推进；
发布恒走审批门（src/ai/approval.py 唯一权威），本模块不存在任何
发布入口，禁自动发布。平台连接/凭证不在一期范围。

成熟开源裁定：Postiz（AGPL-3.0，Postgres+Redis+Temporal 整包）
G 拒绝嵌入、E 仅外部独立部署 POC 候选；Mixpost Lite（MIT，仅
Facebook/X/Mastodon，Laravel 整包）F 参考其日历/队列形态，Pro/
Enterprise 商业许可 H 不碰。一期借队列形态在 Jarvis 内薄实现，
Space 隔离（仿 opinion_monitor 定式）。

判定唯一权威是 TS core
sidecar/src/social-queue-judgement.ts（IPC
social.queue，dual-engine 303批A）：Space 门、平台
白名单、正文非空、排期时间 ISO/时区门与 5000 字截断
长、账本损坏分类、list/due 行纳入、申请发布状态门与
取消迁移门，旧序不变。本模块只按旧序探针 typed facts
并本地回填原文，核心不可用 fail-closed。
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Dict, List, Optional
from uuid import uuid4

_lock = threading.Lock()
# 探针编码序：平台名原文不进 IPC，只送 code（-1=不在表内）；
# 白名单计数判定在 TS core。
_PLATFORM_ORDER = ("instagram", "facebook", "x", "tiktok", "youtube",
                   "linkedin", "threads", "mastodon", "bluesky",
                   "pinterest")
_PLATFORMS = set(_PLATFORM_ORDER)
_STATUS_CODES = {"scheduled": 0, "pending_approval": 1, "cancelled": 2}


class SocialQueueError(ValueError):
    """社媒草稿非法（fail-closed）。"""


def _judge(cleaned_space: str, phase: str, params: dict) -> dict:
    from src.dual_engine import social_queue_judgement as contract

    return contract.judge(
        "social_queue",
        contract.envelope_space_id(cleaned_space),
        {"phase": phase, **params})


def _require_space(space_id: Any) -> str:
    """Space gate verdict is the TS core's (IPC
    social.queue); Python only probes the
    stripped length and refills the local text.
    Shape judgement: social_value (container space
    reads empty, never repr identity)."""
    from src.common.social_value import soc_space_value

    space = soc_space_value(space_id)
    verdict = _judge(space, "space", {"space_len": len(space)})
    if verdict.get("action") == "raise_space":
        raise SocialQueueError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _probe_time(value: Any):
    """ISO parse probe only: (dt|None, parse_ok, has_tz).

    The format/tz verdict itself is the TS core's."""
    # social-check-d: str(evil/container) hooks crashed or
    # echoed; only exact bounded text parses.
    if type(value) is not str or len(value) > 64:
        return None, False, False
    try:
        dt = datetime.fromisoformat(value.strip())
    except ValueError:
        return None, False, False
    return dt, True, dt.tzinfo is not None


def _status_code(draft: Dict[str, Any]) -> int:
    status = draft.get("status")
    return _STATUS_CODES.get(status, 3) \
        if isinstance(status, str) else 3


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        if type(path) not in (str, Path, PosixPath, WindowsPath) \
                or not str(path).strip() or len(str(path)) > 4096 \
                or any(ord(c) < 32 for c in str(path)):
            raise SocialQueueError("社交队列账本路径非法")
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "social-queue.json", env_var="JARVIS_SOCIAL_QUEUE_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    SocialQueueError 且原文件保留待人工恢复，绝不冒充空账本。
    损坏分类判定在 TS core（load phase，global_legacy
    信封）；本面只探针文件/JSON/形状 typed facts。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    facts: Dict[str, Any] = {"file_state": 2, "json_ok": False,
                             "root_is_dict": False, "drafts_state": 2}
    text = None
    read_exc: Optional[BaseException] = None
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        facts["file_state"] = 0
    except (OSError, UnicodeDecodeError) as exc:
        facts["file_state"] = 1
        read_exc = exc
    raw = None
    if text is not None and len(text) > 16 * 1024 * 1024:
        raise SocialQueueError(
            "社交队列账本过大，已停止操作，原文件保留。")
    if text is not None:
        def _no_dup(pairs):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise ValueError("duplicate key")
                obj[k] = v
            return obj
        try:
            # social-check-d: duplicate "drafts" keys silently
            # overwrote rows; extra top keys (api_key) rode
            # through load and back to disk on save.
            raw = json.loads(text, object_pairs_hook=_no_dup)
            facts["json_ok"] = True
        except ValueError:
            pass
    if isinstance(raw, dict):
        facts["root_is_dict"] = True
        drafts = raw.get("drafts", None)
        facts["drafts_state"] = (
            0 if "drafts" not in raw
            else 1 if isinstance(drafts, list) else 2)
    verdict = _judge("", "load", facts)
    action = verdict.get("action")
    if action == "empty":
        return {"drafts": []}
    if action == "raise_unreadable":
        raise SocialQueueError(
            f"社交队列账本不可读（{type(read_exc).__name__}），已停止操作，"
            "原文件保留。") from read_exc
    if action == "raise_json":
        raise SocialQueueError(
            "社交队列账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。")
    if action == "raise_root":
        raise SocialQueueError(
            "社交队列账本已损坏（根节点不是对象），原文件保留。")
    if action == "raise_drafts":
        raise SocialQueueError(
            "社交队列账本已损坏（drafts 形状非法），原文件保留。")
    return {"drafts": raw.get("drafts") or []}


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="社交队列账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def add_draft(*, space_id: str, platform: str, text: str,
              scheduled_at: str,
              path: Optional[Path] = None) -> Dict[str, Any]:
    from src.common.social_value import (
        soc_platform_id, soc_space_value)

    space = soc_space_value(space_id)
    plat = soc_platform_id(platform)
    # Length probe only (old gate order); text judgement runs
    # after the TS gate, before anything is stored.
    body_probe = text.strip() if type(text) is str else ""
    when, parse_ok, has_tz = _probe_time(scheduled_at)
    verdict = _judge(space, "add", {
        "space_len": len(space),
        "platform_code": (
            _PLATFORM_ORDER.index(plat) if plat in _PLATFORMS else -1),
        "body_len": len(body_probe),
        "parse_ok": parse_ok,
        "has_tz": has_tz,
    })
    action = verdict.get("action")
    if action == "raise_space":
        raise SocialQueueError("必须带 space_id（Space 隔离，fail-closed）")
    if action == "raise_platform":
        raise SocialQueueError("不支持的平台")
    if action == "raise_body":
        raise SocialQueueError("草稿正文不能为空")
    if action == "raise_time_format":
        raise SocialQueueError(
            "时间格式非法（须 ISO 8601）")
    if action == "raise_time_tz":
        raise SocialQueueError("排期时间必须带时区")
    from src.common.draft_value import draft_body_or_none

    body = draft_body_or_none(text)
    if body is None:
        raise SocialQueueError(
            "草稿正文非法（须为安全文本，拒绝落盘）")
    from src.common.social_value import soc_verdict_text_len

    text_len = soc_verdict_text_len(verdict.get("text_len"), len(body))
    if text_len is None:
        raise SocialQueueError("草稿判定结果非法，拒绝落盘")
    draft = {"id": uuid4().hex[:12], "space_id": space, "platform": plat,
             "text": body[:text_len],
             "scheduled_at": when.isoformat(),
             "status": "scheduled"}
    with _txn(path):
        state = _load(path)
        state["drafts"].append(draft)
        _save(state, path)
    return dict(draft)


def list_drafts(*, space_id: str,
                path: Optional[Path] = None) -> List[Dict[str, Any]]:
    from src.common.social_value import soc_draft_rows

    space = _require_space(space_id)
    drafts = soc_draft_rows(_load(path)["drafts"])
    verdict = _judge(space, "list", {
        "space_len": len(space),
        "rows": [{"space_match": d.get("space_id") == space}
                 for d in drafts],
    })
    from src.common.social_value import soc_verdict_indices

    return [dict(drafts[i]) for i in soc_verdict_indices(
        verdict.get("indices"), len(drafts))
        if drafts[i].get("space_id") == space]


def due_drafts(*, space_id: str, now: str,
               path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """到期草稿清单（只读）：到期不发布、不改状态，等审批。"""
    space = _require_space(space_id)
    moment, parse_ok, has_tz = _probe_time(now)
    verdict = _judge(space, "due_gate", {
        "space_len": len(space), "parse_ok": parse_ok, "has_tz": has_tz})
    if verdict.get("action") == "raise_time_format":
        raise SocialQueueError("时间格式非法（须 ISO 8601）")
    if verdict.get("action") == "raise_time_tz":
        raise SocialQueueError("排期时间必须带时区")
    from src.common.social_value import soc_draft_rows

    drafts = soc_draft_rows(_load(path)["drafts"])
    rows = []
    for d in drafts:
        space_match = d.get("space_id") == space
        status_code = _status_code(d)
        row = {"space_match": space_match, "status_code": status_code,
               "parse_ok": False, "has_tz": False, "delta_us": 0}
        if space_match and status_code == 0:
            # 只对同 Space scheduled 行探针其 scheduled_at；
            # 缺键/垃圾时间判定拒绝，不再 KeyError 崩面。
            when, ok, tz = _probe_time(d.get("scheduled_at"))
            row["parse_ok"] = ok
            row["has_tz"] = tz
            if ok and tz:
                row["delta_us"] = (
                    (moment - when) // timedelta(microseconds=1))
        rows.append(row)
    verdict = _judge(space, "due_rows", {"rows": rows})
    action = verdict.get("action")
    if action in ("raise_time_format", "raise_time_tz"):
        if action == "raise_time_format":
            raise SocialQueueError("时间格式非法（须 ISO 8601）")
        raise SocialQueueError("排期时间必须带时区")
    from src.common.social_value import soc_verdict_indices

    return [dict(drafts[i]) for i in soc_verdict_indices(
        verdict.get("indices"), len(drafts))
        if drafts[i].get("space_id") == space
        and drafts[i].get("status") == "scheduled"]


def request_publish(*, space_id: str, draft_id: str,
                    path: Optional[Path] = None) -> Dict[str, Any]:
    """生成审批载荷并置 pending_approval；真正的发布由审批通过后
    的执行面完成，本模块不执行发布。"""
    space = _require_space(space_id)
    from src.common.social_value import soc_draft_row, soc_id_value

    judged_id = soc_id_value(draft_id)
    with _txn(path):
        state = _load(path)
        drafts = state["drafts"]
        verdict = _judge(space, "request", {
            "space_len": len(space),
            "rows": [{"match": bool(judged_id)
                      and isinstance(d, dict)
                      and soc_id_value(d.get("id")) == judged_id
                      and d.get("space_id") == space,
                      "status_code": _status_code(d)
                      if isinstance(d, dict) else 3}
                     for d in drafts],
        })
        action = verdict.get("action")
        from src.common.social_value import soc_verdict_index

        idx = soc_verdict_index(verdict.get("index"), len(drafts))
        if action == "raise_status" and idx is not None:
            bad = soc_draft_row(drafts[idx])
            raise SocialQueueError(
                f"草稿状态 {bad['status'] or '未知'} 不可申请发布")
        if action == "ok" and idx is not None:
            d = drafts[idx]
            # social-check-d: tampered index pointed at another
            # space's draft and published its text in payload.
            if not isinstance(d, dict) \
                    or soc_id_value(d.get("id")) != judged_id \
                    or d.get("space_id") != space:
                raise SocialQueueError("草稿不存在或不属于本 Space")
            clean = soc_draft_row(d)
            when, parse_ok, has_tz = _probe_time(
                clean["scheduled_at"])
            if clean["platform"] not in _PLATFORMS \
                    or not clean["text"] \
                    or not parse_ok or not has_tz:
                raise SocialQueueError(
                    "草稿内容已损坏（平台/正文/排期时间非法），"
                    "拒绝申请发布")
            d["status"] = "pending_approval"
            _save(state, path)
            return {"action": "social_publish",
                    "requires_approval": True,
                    "space_id": space, "draft_id": judged_id,
                    "platform": clean["platform"],
                    "text": clean["text"],
                    "scheduled_at": when.isoformat()}
    raise SocialQueueError("草稿不存在或不属于本 Space")


def cancel_draft(draft_id: str, *, space_id: str,
                 path: Optional[Path] = None) -> bool:
    space = _require_space(space_id)
    from src.common.social_value import soc_id_value

    judged_id = soc_id_value(draft_id)
    with _txn(path):
        state = _load(path)
        drafts = state["drafts"]
        verdict = _judge(space, "cancel", {
            "space_len": len(space),
            "rows": [{"match": bool(judged_id)
                      and isinstance(d, dict)
                      and soc_id_value(d.get("id")) == judged_id
                      and d.get("space_id") == space,
                      "status_code": _status_code(d)
                      if isinstance(d, dict) else 3}
                     for d in drafts],
        })
        from src.common.social_value import soc_verdict_index

        idx = soc_verdict_index(verdict.get("index"), len(drafts))
        if verdict.get("action") == "cancel" and idx is not None:
            row = drafts[idx]
            if not isinstance(row, dict) \
                    or soc_id_value(row.get("id")) != judged_id \
                    or row.get("space_id") != space:
                return False
            row["status"] = "cancelled"
            _save(state, path)
            return True
    return False
