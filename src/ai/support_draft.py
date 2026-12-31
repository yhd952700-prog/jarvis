"""客服草稿审批链一期（九能力审计 2026-12-21，组2裁定）。

真缺口是「客户消息 -> 草稿 -> 审批 -> 发送」薄链路；Chatwoot CE
只作外部 POC 候选（量起来再启），不嵌入。硬线：自动回复直发
永禁——草稿恒 pending_approval，发送必须先批准且经注入的发送器
（渠道适配器），本模块不自带任何渠道发送。内部反馈工单
（support/tickets）方向相反，不双写。Space 隔离 fail-closed。
草稿生成：注入 model_draft callable（模型网关）优先；未注入时
只产出透明模板草稿并标注 tier=template，绝不冒充 AI 回复。

判定唯一权威是 TS core
sidecar/src/support-draft-judgement.ts（IPC
support.draft，dual-engine 305批A）：Space 门、客户消息空门、
模型/模板模式与空模型门、截断长与 tier/status、账本损坏分类、
list 行纳入、approve/reject/send 迁移门与 send 旧序（sender
先于 Space），旧序不变。本模块只按旧序探针 typed facts 并
本地回填原文，核心不可用 fail-closed。
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

_lock = threading.Lock()
STATUSES = ("pending_approval", "approved", "rejected", "sent")
# 探针编码序：状态原文不进 IPC，只送 code（4=不在表内）；
# 状态迁移判定在 TS core。
_STATUS_CODES = {name: code for code, name in enumerate(STATUSES)}


class SupportDraftError(ValueError):
    pass


def _judge(cleaned_space: str, phase: str, params: dict) -> dict:
    from src.dual_engine import support_draft_judgement as contract

    return contract.judge(
        "support_draft",
        contract.envelope_space_id(cleaned_space),
        {"phase": phase, **params})


def _space(space_id: Any) -> str:
    """Space gate verdict is the TS core's (IPC
    support.draft); Python only probes the
    stripped length and refills the local text.
    support-check: a container space stringified (secret
    included) and rode as identity; garbage refuses."""
    from src.common.support_value import support_space_or_none

    space = support_space_or_none(space_id) or ""
    verdict = _judge(space, "space", {"space_len": len(space)})
    if verdict.get("action") == "raise_space":
        raise SupportDraftError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return space


def _status_code(draft: Dict[str, Any]) -> int:
    status = draft.get("status")
    if not isinstance(status, str):
        return len(STATUSES)
    return _STATUS_CODES.get(status, len(STATUSES))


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
    损坏分类判定在 TS core（load phase，global_legacy
    信封）；本面只探针文件/JSON/形状 typed facts。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _path(path)
    try:
        if target.stat().st_size > 16 * 1024 * 1024:
            raise SupportDraftError(
                "客服草稿账本过大，已停止操作，原文件保留。")
    except OSError:
        pass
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
    if text is not None:
        try:
            raw = json.loads(text)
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
        raise SupportDraftError(
            f"客服草稿账本不可读（{type(read_exc).__name__}），已停止操作，"
            "原文件保留。") from read_exc
    if action == "raise_json":
        raise SupportDraftError(
            "客服草稿账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。")
    if action == "raise_root":
        raise SupportDraftError(
            "客服草稿账本已损坏（根节点不是对象），原文件保留。")
    if action == "raise_drafts":
        raise SupportDraftError(
            "客服草稿账本已损坏（drafts 形状非法），原文件保留。")
    raw.setdefault("drafts", [])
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
    from src.common.support_value import (
        support_len_or_none, support_space_or_none,
        support_verdict_or_none)

    space = support_space_or_none(space_id) or ""
    # Length probe only (old gate order: Space, empty message);
    # the text judgement itself runs after the gate, before any
    # model call, so a bad channel/customer burns no model.
    msg_probe = message.strip() if isinstance(message, str) \
        else str(message or "").strip()
    verdict = support_verdict_or_none(_judge(space, "create_gate", {
        "space_len": len(space),
        "msg_len": len(msg_probe),
        "model_present": model_draft is not None,
    })) or {}
    action = verdict.get("action")
    if action == "raise_space":
        raise SupportDraftError(
            "必须带 space_id（Space 隔离，fail-closed）")
    if action == "raise_empty_message":
        raise SupportDraftError("客户消息为空")
    from src.ai.governance_control import scrub_credentials
    from src.common.draft_value import (
        draft_body_or_none, draft_label_or_none)

    msg = draft_body_or_none(message)
    channel_judged = draft_label_or_none(channel)
    customer_judged = draft_label_or_none(customer)
    if msg is None or channel_judged is None \
            or customer_judged is None:
        raise SupportDraftError(
            "草稿字段非法（须为安全文本，拒绝落盘）")
    if action == "model":
        if not callable(model_draft):
            raise SupportDraftError("模型草稿不可用，拒绝落盘")
        raw_text = model_draft(msg)
        text = draft_body_or_none(
            scrub_credentials(raw_text)[0]
            if isinstance(raw_text, str) else raw_text)
        if text is None:
            raise SupportDraftError(
                "模型草稿非法（须为安全文本，拒绝落盘）")
        mode_code = 0
    else:
        from src.common.welcome_value import greeting_quote_or_empty

        clean_msg, _findings = scrub_credentials(msg)
        quote = greeting_quote_or_empty(
            clean_msg, support_len_or_none(
                verdict.get("template_msg_len"), 100000) or 0)
        text = ("您好，感谢您的消息，我们已收到并会尽快回复。"
                + (f"（您的问题：{quote}）"
                   if quote else ""))
        mode_code = 1
    # 候选原文长度探针：channel/customer 原文不进 IPC，
    # 默认值与截断长判定在 TS core，本地按判定回填切片。
    channel_candidate = channel_judged or "manual"
    customer_candidate = customer_judged
    verdict = support_verdict_or_none(_judge(space, "create_final", {
        "mode_code": mode_code,
        "text_len": len(text),
        "channel_present": bool(channel_judged),
        "channel_len": len(channel_candidate),
        "customer_len": len(customer_candidate),
        "msg_len": len(msg),
    })) or {}
    if verdict.get("action") == "raise_empty_model":
        raise SupportDraftError("模型草稿为空，不落空草稿")
    lens = [support_len_or_none(verdict.get(key), 100000)
            for key in ("channel_len", "customer_len",
                        "message_len", "draft_len")]
    if (any(item is None for item in lens)
            or not isinstance(verdict.get("channel_default"), bool)
            or verdict.get("tier") not in ("template", "model-gateway")
            or verdict.get("status") not in STATUSES):
        raise SupportDraftError("客服草稿判定不可用，拒绝落盘")
    channel_text = ("manual" if verdict["channel_default"]
                    else channel_candidate)
    draft = {"id": uuid4().hex[:12], "space_id": space,
             "channel": channel_text[:lens[0]],
             "customer": customer_candidate[:lens[1]],
             "message": msg[:lens[2]],
             "draft": text[:lens[3]],
             "tier": verdict["tier"],
             "status": verdict["status"]}
    with _txn(path):
        state = _load(path)
        state["drafts"].append(draft)
        _save(state, path)
    return dict(draft)


def list_drafts(*, space_id: str, status: str = "",
                path: Optional[Path] = None) -> List[Dict[str, Any]]:
    from src.common.support_value import (
        support_indices_or_none, support_row_or_none,
        support_verdict_or_none)

    space = _space(space_id)
    if not isinstance(status, str) or len(status) > 64:
        return []
    raw = _load(path)["drafts"]
    drafts = [support_row_or_none(d) for d in raw]
    verdict = support_verdict_or_none(_judge(space, "list", {
        "space_len": len(space),
        "status_filter_present": bool(status),
        "rows": [{"space_match": d is not None
                  and d["space_id"] == space,
                  "status_match": d is not None
                  and d["status"] == status}
                 for d in drafts],
    })) or {}
    indices = support_indices_or_none(
        verdict.get("indices"), len(drafts))
    if indices is None:
        raise SupportDraftError("客服草稿判定不可用")
    return [dict(drafts[i]) for i in indices
            if drafts[i] is not None]


def _transition(draft_id, space_id, expect, target, path, edit=None):
    from src.common.support_value import (
        support_index_or_none, support_len_or_none,
        support_row_or_none, support_verdict_or_none)

    space = _space(space_id)
    with _txn(path):
        state = _load(path)
        drafts = state["drafts"]
        cleaned = [support_row_or_none(d) for d in drafts]
        verdict = support_verdict_or_none(_judge(space, "transition", {
            "space_len": len(space),
            "expect_code": _STATUS_CODES[expect],
            "target_code": _STATUS_CODES[target],
            "edit_present": bool(edit),
            "rows": [{"match": d is not None
                      and d["id"] == draft_id
                      and d["space_id"] == space,
                      "status_code": _status_code(d or {})}
                     for d in cleaned],
        })) or {}
        action = verdict.get("action")
        index = support_index_or_none(
            verdict.get("index"), len(drafts))
        if action == "raise_status" and index is not None \
                and cleaned[index] is not None:
            raise SupportDraftError(
                f"状态 {cleaned[index]['status']} 不能转 {target}")
        if action == "transition" and index is not None \
                and cleaned[index] is not None:
            edit_len = support_len_or_none(
                verdict.get("edit_len"), 100000)
            if (not isinstance(verdict.get("apply_edit"), bool)
                    or verdict.get("target_status") != target
                    or (verdict["apply_edit"] and edit_len is None)):
                raise SupportDraftError("客服草稿判定不可用")
            d = cleaned[index]
            if verdict["apply_edit"]:
                d["draft"] = str(edit)[:edit_len]
            d["status"] = target
            drafts[index] = d
            _save(state, path)
            return dict(d)
    raise SupportDraftError("草稿不存在或不属于本 Space")


def approve_draft(draft_id, *, space_id, edited_text="",
                  path=None):
    edit = None
    if edited_text:
        from src.ai.governance_control import scrub_credentials
        from src.common.draft_value import draft_body_or_none

        edit = draft_body_or_none(
            scrub_credentials(edited_text)[0]
            if isinstance(edited_text, str) else edited_text)
        if edit is None:
            raise SupportDraftError(
                "批准编辑非法（须为安全文本，拒绝落盘）")
        edit = edit or None
    return _transition(draft_id, space_id, "pending_approval",
                       "approved", path, edit=edit)


def reject_draft(draft_id, *, space_id, path=None):
    return _transition(draft_id, space_id, "pending_approval",
                       "rejected", path)


def send_draft(draft_id, *, space_id, sender: Callable,
               path=None) -> Dict[str, Any]:
    """仅 approved 可发送；sender 为渠道适配器注入，无默认直发。"""
    from src.common.support_value import (
        support_index_or_none, support_row_or_none,
        support_space_or_none, support_verdict_or_none)

    space = support_space_or_none(space_id) or ""
    verdict = support_verdict_or_none(_judge(space, "send_gate", {
        "sender_present": callable(sender),
        "space_len": len(space),
    })) or {}
    action = verdict.get("action")
    if action == "raise_no_sender":
        raise SupportDraftError("无渠道发送器，不发送（不假装已发）")
    if action == "raise_space":
        raise SupportDraftError(
            "必须带 space_id（Space 隔离，fail-closed）")
    if not callable(sender):
        raise SupportDraftError("无渠道发送器，不发送（不假装已发）")
    raw = _load(path)["drafts"]
    drafts = [support_row_or_none(d) for d in raw]
    verdict = support_verdict_or_none(_judge(space, "send_row", {
        "rows": [{"match": d is not None
                  and d["id"] == draft_id
                  and d["space_id"] == space,
                  "status_code": _status_code(d or {})}
                 for d in drafts],
    })) or {}
    action = verdict.get("action")
    if action == "raise_missing":
        raise SupportDraftError("草稿不存在或不属于本 Space")
    if action == "raise_not_approved":
        raise SupportDraftError("未批准禁止发送（自动直发永禁）")
    index = support_index_or_none(verdict.get("index"), len(drafts))
    if action != "send" or index is None or drafts[index] is None \
            or drafts[index]["status"] != "approved":
        raise SupportDraftError("草稿不存在或不属于本 Space")
    draft = drafts[index]
    sender(draft["channel"], draft["customer"], draft["draft"])
    return _transition(draft_id, space_id, "approved", "sent", path)
