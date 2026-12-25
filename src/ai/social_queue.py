"""社媒排期草稿队列一期（创作组候选审计 2026-12-21）。

只排期、不发布：草稿到期仅列入待审批清单，状态绝不自动推进；
发布恒走审批门（src/ai/approval.py 唯一权威），本模块不存在任何
发布入口，禁自动发布。平台连接/凭证不在一期范围。

成熟开源裁定：Postiz（AGPL-3.0，Postgres+Redis+Temporal 整包）
G 拒绝嵌入、E 仅外部独立部署 POC 候选；Mixpost Lite（MIT，仅
Facebook/X/Mastodon，Laravel 整包）F 参考其日历/队列形态，Pro/
Enterprise 商业许可 H 不碰。一期借队列形态在 Jarvis 内薄实现，
Space 隔离（仿 opinion_monitor 定式）。
"""
from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

_lock = threading.Lock()
_PLATFORMS = {"instagram", "facebook", "x", "tiktok", "youtube",
              "linkedin", "threads", "mastodon", "bluesky", "pinterest"}


class SocialQueueError(ValueError):
    """社媒草稿非法（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise SocialQueueError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _parse_time(value: Any) -> datetime:
    try:
        dt = datetime.fromisoformat(str(value or "").strip())
    except ValueError:
        raise SocialQueueError(f"时间格式非法（须 ISO 8601）：{value!r}")
    if dt.tzinfo is None:
        raise SocialQueueError("排期时间必须带时区")
    return dt


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "social-queue.json", env_var="JARVIS_SOCIAL_QUEUE_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    SocialQueueError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"drafts": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise SocialQueueError(
            f"社交队列账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise SocialQueueError(
            "社交队列账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise SocialQueueError("社交队列账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("drafts", []), list):
        raise SocialQueueError("社交队列账本已损坏（drafts 形状非法），原文件保留。")
    return raw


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
    space = _require_space(space_id)
    plat = str(platform or "").strip().lower()
    if plat not in _PLATFORMS:
        raise SocialQueueError(f"不支持的平台：{platform!r}")
    body = str(text or "").strip()
    if not body:
        raise SocialQueueError("草稿正文不能为空")
    when = _parse_time(scheduled_at)
    draft = {"id": uuid4().hex[:12], "space_id": space, "platform": plat,
             "text": body[:5000], "scheduled_at": when.isoformat(),
             "status": "scheduled"}
    with _txn(path):
        state = _load(path)
        state["drafts"].append(draft)
        _save(state, path)
    return dict(draft)


def list_drafts(*, space_id: str,
                path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    return [dict(d) for d in _load(path)["drafts"]
            if d.get("space_id") == space]


def due_drafts(*, space_id: str, now: str,
               path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """到期草稿清单（只读）：到期不发布、不改状态，等审批。"""
    space = _require_space(space_id)
    moment = _parse_time(now)
    return [dict(d) for d in _load(path)["drafts"]
            if d.get("space_id") == space
            and d.get("status") == "scheduled"
            and _parse_time(d["scheduled_at"]) <= moment]


def request_publish(*, space_id: str, draft_id: str,
                    path: Optional[Path] = None) -> Dict[str, Any]:
    """生成审批载荷并置 pending_approval；真正的发布由审批通过后
    的执行面完成，本模块不执行发布。"""
    space = _require_space(space_id)
    with _txn(path):
        state = _load(path)
        for d in state["drafts"]:
            if d.get("id") == draft_id and d.get("space_id") == space:
                if d.get("status") != "scheduled":
                    raise SocialQueueError(
                        f"草稿状态 {d.get('status')} 不可申请发布")
                d["status"] = "pending_approval"
                _save(state, path)
                return {"action": "social_publish",
                        "requires_approval": True,
                        "space_id": space, "draft_id": draft_id,
                        "platform": d["platform"], "text": d["text"],
                        "scheduled_at": d["scheduled_at"]}
    raise SocialQueueError("草稿不存在或不属于本 Space")


def cancel_draft(draft_id: str, *, space_id: str,
                 path: Optional[Path] = None) -> bool:
    space = _require_space(space_id)
    with _txn(path):
        state = _load(path)
        for d in state["drafts"]:
            if d.get("id") == draft_id and d.get("space_id") == space:
                if d.get("status") in ("scheduled", "pending_approval"):
                    d["status"] = "cancelled"
                    _save(state, path)
                    return True
                return False
    return False
