"""合同到期提醒薄切片（经营组候选入列 2026-12-21）。

审计结论：成熟合同系统（ERPNext GPL-3.0 合同台账、Documenso/
OpenSign AGPL-3.0 签署平台）整包均不可嵌入，且签署平台无到期
台账；Jarvis 已有合同审查（contract_review）但无到期登记/提醒。
故在既有巡检/通知权威上补最小台账：登记合同到期日与提前期，
巡检每轮 poll_expiries 经既有 alert_push 呈现，同到期日只提醒
一次。只提醒、不自动续约、不外发（续约/对外沟通恒走审批门，
本模块无任何发送路径）。

不变量：每条记录带 space_id，跨 Space 读/改按不存在（负测）；
日期 ISO 校验 fail-closed；账本单一 JSON 原子落盘，与
external_requests / finance_ledger 同一套小账本机制。

双引擎 116A：到期判定（登记校验序、Space 隔离与到期序、
due 窗口与 days_left 序、巡检同到期日只提醒一次、续约校验
序）唯一权威在 TS 核心 sidecar/src/contract-expiry.ts
（IPC contract.expiry），本模块只提取 typed facts（在位/匹配
布尔、日期序数、lead 整数、行索引/排序秩）并按索引本地回填
标题/对方/id/Space/日期原文——这些值不进 IPC。核心不可用
fail-closed 抛错，不编造判定（巡检调用方已有 best-effort
兜底）。账本存储、日期解析、通知呈现留 Python。
"""
from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

logger = logging.getLogger("jarvis.contract_expiry")
_lock = threading.Lock()

# Lead facts are clamped to a range that preserves every
# comparison against a date-ordinal difference (max ~3.7M days).
_LEAD_CLAMP = 10_000_000


class ContractExpiryError(ValueError):
    """合同台账非法操作（fail-closed）。"""


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        from src.common.contract_value import store_path_or_none

        judged = store_path_or_none(path)
        if judged is None:
            raise ContractExpiryError("合同账本路径非法")
        return judged
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "contract-expiry.json",
        env_var="JARVIS_CONTRACT_EXPIRY_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    ContractExpiryError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"contracts": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise ContractExpiryError(
            f"合同账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    # contract-check-e: duplicate keys silently replaced the
    # ledger, extra secret fields rode every save, unbounded
    # rows hid true contracts behind garbage prefixes.
    if len(text) > 16 * 1024 * 1024:
        raise ContractExpiryError("合同账本过大，已停止操作，原文件保留。")

    def _no_dup(pairs):
        obj = {}
        for key, val in pairs:
            if key in obj:
                raise ValueError("duplicate key")
            obj[key] = val
        return obj
    try:
        raw = json.loads(text, object_pairs_hook=_no_dup)
    except ValueError as exc:
        raise ContractExpiryError(
            "合同账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise ContractExpiryError("合同账本已损坏（根节点不是对象），原文件保留。")
    if set(raw) - {"contracts"}:
        raise ContractExpiryError("合同账本已损坏（未知字段），原文件保留。")
    if not isinstance(raw.setdefault("contracts", []), list) \
            or len(raw["contracts"]) > 10000:
        raise ContractExpiryError("合同账本已损坏（contracts 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="合同账本")


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def _row_field(row: Any, field: str) -> Any:
    # contract-check-f wiring: shadow spellings are the same
    # ledger field; conflict/missing read None (fail closed).
    from src.common.contract_value import contract_row_field
    value = contract_row_field(row, field)
    return value if type(value) in (str, int, float, bool) \
        or value is None else None


def _row_space_matches(row: Any, space: str) -> bool:
    return isinstance(row, dict) and _space_value(_row_field(row, "space_id")) == space and bool(space)


def _space_value(space_id: Any) -> str:
    from src.common.contract_value import space_id_or_empty

    return space_id_or_empty(space_id)


def _date_fact(value: Any) -> tuple[bool, int, date | None]:
    from src.common.contract_value import date_fact

    return date_fact(value)


def _lead_fact(raw: Any, *, or_zero: bool) -> tuple[str, int]:
    from src.common.contract_value import lead_days_fact

    if or_zero:
        # Stored-row extraction: garbage lead reads 0 (due on the
        # expiry day), never coerced and never drags the patrol.
        state, lead = lead_days_fact(raw)
        return "ok", lead if state == "ok" and lead > 0 else 0
    state, lead = lead_days_fact(raw)
    if state != "ok":
        return state, 0
    return "ok", max(-_LEAD_CLAMP, min(_LEAD_CLAMP, lead))


def _rows_of(state: dict[str, Any]) -> tuple[list[Any], BaseException | None]:
    """Ledger rows as a list; a non-iterable store value is a
    pending extraction error the TS verdict order may pre-empt
    (space/today refusals surface first, as before)."""
    try:
        return list(state["contracts"]), None
    except TypeError as exc:
        return [], exc


def _judge(method: str, space: str, params: dict[str, Any],
           *, pending: BaseException | None = None) -> dict[str, Any]:
    from src.dual_engine import contract_expiry as contract

    if pending is not None:
        params = {**params, "rows_error": True}
    try:
        verdict = contract.judge(method, space, {
            k: v for k, v in params.items()
            if not k.startswith("_")})
    except contract.ContractExpiryRefusalError as refusal:
        if refusal.reason == "rows_error" and pending is not None:
            raise pending from None
        raise _refusal_error(refusal, params) from None
    if pending is not None:
        raise pending
    return verdict


def _date_label(value: Any) -> str:
    from src.common.contract_value import date_label

    return date_label(value)


def _refusal_error(refusal: Any, params: dict[str, Any]) -> BaseException:
    """Refill the exact local exception for a TS refusal reason.
    Message text and exception types match the deleted Python
    judgement verbatim; raw values never crossed IPC."""
    reason = refusal.reason
    index = refusal.params.get("index")
    rows = params.get("_rows") or []
    row = rows[index] if isinstance(index, int) and 0 <= index < len(rows) else None
    if reason == "space_missing":
        return ContractExpiryError(
            "必须带 space_id（Space 隔离，fail-closed）")
    if reason == "title_empty":
        return ContractExpiryError("合同标题不能为空")
    if reason == "date_invalid":
        return ContractExpiryError(
            f"expires_on 日期非法: {_date_label(params.get('_expires_on'))}")
    if reason == "today_invalid":
        return ContractExpiryError(
            f"today 日期非法: {_date_label(params.get('_today'))}")
    if reason == "lead_negative":
        return ContractExpiryError("lead_days 不能为负")
    if reason == "lead_error":
        return ContractExpiryError(
            "lead_days 必须是 0–3650 的整数")
    if reason == "row_lead_error" and isinstance(row, dict):
        return ContractExpiryError(
            "lead_days 必须是 0–3650 的整数")
    if reason == "row_date_invalid" and isinstance(row, dict):
        if "expires_on" not in row:
            try:
                row["expires_on"]
            except Exception as exc:  # noqa: BLE001 - exact refill
                return exc
        return ContractExpiryError(
            f"expires_on 日期非法: {_date_label(row['expires_on'])}")
    if reason == "row_error":
        return _row_access_error(params.get("_op"), row, params)
    if reason == "list_error":
        matched = [r for r in rows
                   if isinstance(r, dict)
                   and r.get("space_id") == params.get("_space")]
        try:
            sorted(matched, key=lambda r: r["expires_on"])
        except Exception as exc:  # noqa: BLE001 - exact refill
            return exc
    if reason == "not_found":
        return ContractExpiryError("合同不存在")
    return refusal


def _row_access_error(op: Any, row: Any,
                      params: dict[str, Any]) -> BaseException:
    """Re-execute the exact ledger-row access the former code
    performed first for this op, so the exception is identical."""
    try:
        if op in ("get", "renew"):
            _ = row["id"] == params.get("_contract_id") \
                and row["space_id"] == params.get("_space")
        elif op == "poll":
            row.get("status")
        elif op == "due":
            row.get("space_id")
        else:
            row.get("space_id")
    except Exception as exc:  # noqa: BLE001 - exact refill
        return exc
    return ContractExpiryError("合同台账行非法")


def _find_facts(rows: list[Any], contract_id: str,
                space: str) -> list[dict[str, Any]]:
    facts = []
    for row in rows:
        if not isinstance(row, dict) \
                or _row_field(row, "id") is None:
            facts.append({"row_error": True})
            continue
        from src.common.contract_value import contract_id_or_none

        judged_id = contract_id_or_none(contract_id)
        row_id = _row_field(row, "id")
        id_match = (judged_id is not None
                    and contract_id_or_none(row_id) == judged_id)
        if id_match and _row_field(row, "space_id") is None:
            facts.append({"row_error": True})
            continue
        facts.append({
            "row_error": False,
            "id_match": id_match,
            "space_match": _row_space_matches(row, space),
        })
    return facts


def _expiry_lead_facts(row: dict[str, Any]) -> dict[str, Any]:
    expires = _row_field(row, "expires_on")
    if expires is not None:
        valid, ordinal, _ = _date_fact(expires)
    else:
        valid, ordinal = False, 0
    lead_state, lead = _lead_fact(
        _row_field(row, "lead_days"), or_zero=True)
    return {
        "expiry_valid": valid,
        "expiry_ordinal": ordinal,
        "lead_state": lead_state,
        "lead": lead,
    }


def register_contract(*, space_id: str, title: str, counterparty: str,
                      expires_on: str, lead_days: int = 30,
                      path: Path | None = None) -> dict[str, Any]:
    from src.common.contract_value import label_or_none

    space = _space_value(space_id)
    label = label_or_none(title) or ""
    counterparty_label = label_or_none(counterparty)
    if counterparty_label is None:
        raise ContractExpiryError("合同对方非法")
    date_valid, _, expiry = _date_fact(expires_on)
    lead_state, lead_clamped = _lead_fact(lead_days, or_zero=False)
    verdict = _judge("register", space, {
        "space_present": bool(space),
        "title_present": bool(label),
        "date_valid": date_valid,
        "lead_state": lead_state,
        "lead": lead_clamped,
        "_expires_on": expires_on,
        "_lead_days": lead_days,
    })
    now = time.time()
    contract = {
        "id": f"ctr_{uuid4().hex[:12]}",
        "space_id": space,
        "title": label[:verdict["title_max"]],
        "counterparty": counterparty_label
        [:verdict["counterparty_max"]],
        "expires_on": expiry.isoformat(), "lead_days": lead_days,
        "status": "active", "notified_for": None,
        "created_at": now, "updated_at": now,
    }
    with _txn(path):
        state = _load(path)
        state["contracts"].append(contract)
        _save(state, path)
    return dict(contract)


def get_contract(contract_id: str, *, space_id: str,
                 path: Path | None = None) -> dict[str, Any] | None:
    space = _space_value(space_id)
    rows, pending = _rows_of(_load(path))
    verdict = _judge("get", space, {
        "space_present": bool(space),
        "rows": _find_facts(rows, contract_id, space),
        "_rows": rows, "_op": "get",
        "_contract_id": contract_id, "_space": space,
    }, pending=pending)
    index = verdict.get("index")
    if index is None:
        return None
    from src.common.contract_value import clean_contract_row

    return clean_contract_row(rows[index])


def list_contracts(*, space_id: str,
                   path: Path | None = None) -> list[dict[str, Any]]:
    space = _space_value(space_id)
    rows, pending = _rows_of(_load(path))
    matched = [i for i, r in enumerate(rows)
               if _row_space_matches(r, space)]
    ranks: dict[int, int] = {}
    list_error = None
    try:
        ordered = sorted(matched, key=lambda i: _date_fact(
            _row_field(rows[i], "expires_on"))[1])
        ranks = {index: rank for rank, index in enumerate(ordered)}
    except KeyError:
        list_error = "key"
    except TypeError:
        list_error = "type"
    facts = [{
        "row_error": not isinstance(row, dict),
        "space_match": _row_space_matches(row, space),
        "expiry_rank": ranks.get(i, 0),
    } for i, row in enumerate(rows)]
    verdict = _judge("list", space, {
        "space_present": bool(space),
        "rows": facts,
        "list_error": list_error,
        "_rows": rows, "_op": "list", "_space": space,
    }, pending=pending)
    from src.common.contract_value import clean_contract_row

    return [clean_contract_row(rows[i]) for i in verdict["indices"]]


def _status_active(row: dict[str, Any]) -> bool:
    from src.common.contract_value import status_is_active
    return status_is_active(_row_field(row, "status"))


def _notified_matches(row: dict[str, Any]) -> bool:
    from src.common.contract_value import notified_matches
    return notified_matches(_row_field(row, "notified_for"),
                            _row_field(row, "expires_on"))


def _today_fact(today: str | None) -> tuple[bool, int]:
    if today:
        valid, ordinal, _ = _date_fact(today)
        return valid, ordinal
    return True, date.today().toordinal()


def due_contracts(*, space_id: str, today: str | None = None,
                  path: Path | None = None) -> list[dict[str, Any]]:
    """本 Space 已进提前期窗口（含已过期）的 active 合同。"""
    space = _space_value(space_id)
    today_valid, today_ordinal = _today_fact(today)
    rows, pending = _rows_of(_load(path))
    facts = []
    for row in rows:
        if not isinstance(row, dict):
            facts.append({"row_error": True})
            continue
        facts.append({
            "row_error": False,
            "space_match": _row_space_matches(row, space),
            "status_active": _status_active(row),
            **_expiry_lead_facts(row),
        })
    verdict = _judge("due", space, {
        "space_present": bool(space),
        "today_valid": today_valid,
        "today_ordinal": today_ordinal,
        "rows": facts,
        "_rows": rows, "_op": "due", "_today": today,
    }, pending=pending)
    out = []
    for decided in verdict["rows"]:
        from src.common.contract_value import clean_contract_row

        enriched = clean_contract_row(rows[decided["index"]])
        enriched["days_left"] = decided["days_left"]
        out.append(enriched)
    return out


def renew_contract(contract_id: str, *, space_id: str,
                   expires_on: str,
                   path: Path | None = None) -> dict[str, Any]:
    """续约只更新台账到期日并清提醒标记；不代签、不外发。"""
    space = _space_value(space_id)
    date_valid, _, expiry = _date_fact(expires_on)
    with _txn(path):
        state = _load(path)
        rows, pending = _rows_of(state)
        verdict = _judge("renew", space, {
            "space_present": bool(space),
            "date_valid": date_valid,
            "rows": _find_facts(rows, contract_id, space),
            "_rows": rows, "_op": "renew",
            "_contract_id": contract_id, "_space": space,
            "_expires_on": expires_on,
        }, pending=pending)
        from src.common.contract_value import clean_contract_row

        row = clean_contract_row(rows[verdict["index"]])
        row["expires_on"] = expiry.isoformat()
        row["status"] = "active"
        row["notified_for"] = None
        row["updated_at"] = time.time()
        state["contracts"][verdict["index"]] = row
        _save(state, path)
        return dict(row)


def poll_expiries(*, today: str | None = None,
                  notifier: Callable[..., Any] | None = None,
                  path: Path | None = None) -> dict[str, Any]:
    """巡检每轮调用（与 external_requests.poll_followups 同挂点模式）：
    到期窗口内合同经既有通知面呈现，同到期日只提醒一次。"""
    today_valid, today_ordinal = _today_fact(today)
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    due = notified = errors = 0
    with _txn(path):
        state = _load(path)
        rows, pending = _rows_of(state)
        facts = []
        for row in rows:
            if not isinstance(row, dict):
                facts.append({"row_error": True})
                continue
            facts.append({
                "row_error": False,
                "status_active": _status_active(row),
                "notified_matches": _notified_matches(row),
                **_expiry_lead_facts(row),
            })
        verdict = _judge("poll", "", {
            "today_valid": today_valid,
            "today_ordinal": today_ordinal,
            "rows": facts,
            "_rows": rows, "_op": "poll", "_today": today,
        }, pending=pending)
        for decided in verdict["rows"]:
            if not decided["due"]:
                continue
            due += 1
            if not decided["notify"]:
                continue
            row = rows[decided["index"]]
            from src.common.contract_value import clean_contract_row

            clean = clean_contract_row(row)
            try:
                notifier(
                    f"contract-expiry-{clean['id']}-"
                    f"{clean['expires_on']}",
                    "合同到期提醒",
                    f"「{clean['title']}」（{clean['counterparty']}）"
                    f"{clean['expires_on']} 到期，剩余 "
                    f"{decided['days_left']} 天，请处理续约。")
                row["notified_for"] = clean["expires_on"]
                notified += 1
            except Exception:  # noqa: BLE001 - 通知失败不拖垮巡检
                logger.warning("contract expiry notify failed",
                               exc_info=True)
                errors += 1
        if verdict.get("error"):
            error = verdict["error"]
            raise _refusal_error(
                type("Refusal", (), {
                    "reason": error["reason"],
                    "params": {"index": error["index"]},
                })(),
                {"_rows": rows, "_op": "poll", "_today": today})
        _save(state, path)
    return {"due": due, "notified": notified, "errors": errors}
