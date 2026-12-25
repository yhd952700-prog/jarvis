"""客服草稿审批链一期（九能力审计 2026-12-21，组2裁定）。

真缺口是「客户消息 -> 草稿 -> 审批 -> 发送」薄链路；Chatwoot CE
只作外部 POC 候选（量起来再启），不嵌入。硬线：自动回复直发
永禁——草稿恒 pending_approval，发送必须先批准且经注入的发送器
（渠道适配器），本模块不自带任何渠道发送。内部反馈工单
（support/tickets）方向相反，不双写。Space 隔离 fail-closed。
草稿生成：注入 model_draft callable（模型网关）优先；未注入时
只产出透明模板草稿并标注 tier=template，绝不冒充 AI 回复。
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

_lock = threading.Lock()
STATUSES = ("pending_approval", "approved", "rejected", "sent")


class SupportDraftError(ValueError):
    pass


def _space(space_id: Any) -> str:
    s = str(space_id or "").strip()
    if not s:
        raise SupportDraftError("必须带 space_id（Space 隔离，fail-closed）")
    return s


def _path(path: Optional[Path]) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "support-drafts.json", env_var="JARVIS_SUPPORT_DRAFT_STORE"))


def _load(path):
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    SupportDraftError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"drafts": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise SupportDraftError(
            f"客服草稿账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise SupportDraftError(
            "客服草稿账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise SupportDraftError("客服草稿账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("drafts", []), list):
        raise SupportDraftError("客服草稿账本已损坏（drafts 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _path(path), lock=_lock, description="客服草稿账本")


def _save(state, path):
    from src.common.atomic_write import atomic_write_json
    atomic_write_json(_path(path), state)


def create_draft(*, space_id: str, channel: str, customer: str,
                 message: str, model_draft: Optional[Callable] = None,
                 path: Optional[Path] = None) -> Dict[str, Any]:
    space = _space(space_id)
    msg = str(message or "").strip()
    if not msg:
        raise SupportDraftError("客户消息为空")
    if model_draft is not None:
        text = str(model_draft(msg) or "").strip()
        tier = "model-gateway"
        if not text:
            raise SupportDraftError("模型草稿为空，不落空草稿")
    else:
        text = ("您好，感谢您的消息，我们已收到并会尽快回复。"
                f"（您的问题：{msg[:120]}）")
        tier = "template"
    draft = {"id": uuid4().hex[:12], "space_id": space,
             "channel": str(channel or "manual")[:40],
             "customer": str(customer or "")[:80],
             "message": msg[:4000], "draft": text[:4000], "tier": tier,
             "status": "pending_approval"}
    with _txn(path):
        state = _load(path)
        state["drafts"].append(draft)
        _save(state, path)
    return dict(draft)


def list_drafts(*, space_id: str, status: str = "",
                path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _space(space_id)
    return [dict(d) for d in _load(path)["drafts"]
            if d.get("space_id") == space
            and (not status or d.get("status") == status)]


def _transition(draft_id, space_id, expect, target, path, edit=None):
    space = _space(space_id)
    with _txn(path):
        state = _load(path)
        for d in state["drafts"]:
            if d.get("id") == draft_id and d.get("space_id") == space:
                if d.get("status") != expect:
                    raise SupportDraftError(
                        f"状态 {d.get('status')} 不能转 {target}")
                if edit:
                    d["draft"] = str(edit)[:4000]
                d["status"] = target
                _save(state, path)
                return dict(d)
    raise SupportDraftError("草稿不存在或不属于本 Space")


def approve_draft(draft_id, *, space_id, edited_text="",
                  path=None):
    return _transition(draft_id, space_id, "pending_approval",
                       "approved", path, edit=edited_text or None)


def reject_draft(draft_id, *, space_id, path=None):
    return _transition(draft_id, space_id, "pending_approval",
                       "rejected", path)


def send_draft(draft_id, *, space_id, sender: Callable,
               path=None) -> Dict[str, Any]:
    """仅 approved 可发送；sender 为渠道适配器注入，无默认直发。"""
    if sender is None:
        raise SupportDraftError("无渠道发送器，不发送（不假装已发）")
    space = _space(space_id)
    draft = next((d for d in _load(path)["drafts"]
                  if d.get("id") == draft_id
                  and d.get("space_id") == space), None)
    if draft is None:
        raise SupportDraftError("草稿不存在或不属于本 Space")
    if draft.get("status") != "approved":
        raise SupportDraftError("未批准禁止发送（自动直发永禁）")
    sender(draft["channel"], draft["customer"], draft["draft"])
    return _transition(draft_id, space_id, "approved", "sent", path)
