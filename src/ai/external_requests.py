"""通用外部请求处理面（能力扩展第二轮分片C，Hughes 自用优先）。

JARVIS 通用能力之一，与安全/续跑/备份/花费/证据并列，不以任何
单一业务为中心：外部请求（询盘/咨询/报价请求等）手工粘贴或转发
文本进系统 → 按 Space 配置的目录匹配（匹配不上如实标未匹配，
绝不编产品编价）→ 生成回复草稿（定价经 profile 配置的适配器，
破毛利底线标红并拦截审批）→ 跟进提醒（挂既有巡检/通知面）→
发送只建审批请求，批准也只标「待发送」，本模块没有任何外发
代码路径（真发送等 Hughes 定邮箱后另批，不接邮箱凭证）。

业务专用逻辑不硬编码进核心：目录、底线、跟进天数、草稿模板、
定价适配器路径都是 per-Space 配置数据。贸易是第一个配置
profile（目录 + skills/trade-sourcing 定价适配器，价格真相只有
quote.py 一套）；无适配器时用通用目录价 + 通用毛利口径。

账本：单一 ``external-requests.json`` 原子落盘；profile 与请求
必带 ``space_id``，跨 Space 读/改/审批一律按不存在（隔离负测）。
草稿生成面诚实分档：无模型接入时为模板草稿并明示
``generation_mode="template"``，绝不冒充模型生成。
"""
from __future__ import annotations

import importlib.util
import json
import logging
import re
import threading
import time
import uuid
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("jarvis.external_requests")

_LOCK = threading.Lock()
_MAX_TEXT = 20000
_ADAPTER_CACHE: Dict[str, Any] = {}

OPEN_STATUSES = ("drafted", "unmatched", "pending_approval",
                 "ready_to_send")


class ExternalRequestError(ValueError):
    """外部请求契约非法（fail-closed）。"""


class ExternalRequestBlocked(ExternalRequestError):
    """破底线等硬拦截：不建审批、不推进状态。"""


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "external-requests.json",
        env_var="JARVIS_EXTERNAL_REQUESTS_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    try:
        raw = json.loads(_store_path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"profiles": {}, "requests": []}
    if not isinstance(raw, dict):
        return {"profiles": {}, "requests": []}
    raw.setdefault("profiles", {})
    raw.setdefault("requests", [])
    return raw


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise ExternalRequestError(
            "外部请求必须带 space_id（Space 隔离，fail-closed）")
    return space


def _decimal(value: Any, what: str) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ExternalRequestError(f"{what} 不是合法数字：{value!r}") \
            from exc


def _money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------------------
# profile 配置（目录/底线/适配器全是数据，核心不认具体业务）
# ---------------------------------------------------------------------------

def configure_profile(*, space_id: str, name: str,
                      catalog: List[Dict[str, Any]],
                      pricing_adapter: Optional[str] = None,
                      floor_margin: str = "0.25",
                      followup_days: int = 3,
                      draft_template: Optional[str] = None,
                      path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    if not isinstance(catalog, list):
        raise ExternalRequestError("catalog 须为列表（可配置目录）")
    floor = _decimal(floor_margin, "floor_margin")
    if not (Decimal("0") <= floor < Decimal("1")):
        raise ExternalRequestError("floor_margin 须在 [0,1) 内")
    if pricing_adapter:
        _load_adapter(pricing_adapter)  # 配置即验，坏路径 fail-closed
    items = []
    for raw in catalog:
        if not isinstance(raw, dict) or not str(
                raw.get("sku") or "").strip():
            raise ExternalRequestError("目录条目须带 sku")
        items.append({
            "sku": str(raw["sku"]).strip(),
            "name": str(raw.get("name") or raw["sku"]).strip(),
            "keywords": [str(k).strip().lower()
                         for k in (raw.get("keywords") or [])
                         if str(k).strip()],
            "supplier": str(raw.get("supplier") or ""),
            "unit_cost": (str(raw["unit_cost"])
                          if raw.get("unit_cost") is not None else None),
            "list_price": (str(raw["list_price"])
                           if raw.get("list_price") is not None
                           else None),
            "moq": max(1, int(raw.get("moq") or 1)),
            "unit": str(raw.get("unit") or "pc"),
            "flags": [str(f) for f in (raw.get("flags") or [])],
        })
    profile = {
        "space_id": space, "name": str(name or space),
        "catalog": items, "pricing_adapter": pricing_adapter,
        "floor_margin": str(floor),
        "followup_days": max(1, int(followup_days or 3)),
        "draft_template": draft_template,
    }
    with _LOCK:
        state = _load(path)
        state["profiles"][space] = profile
        _save(state, path)
    return profile


def get_profile(space_id: str,
                path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    return _load(path)["profiles"].get(_require_space(space_id))


def _load_adapter(adapter_path: str):
    """按配置路径加载定价适配器（技能层）；缺失/坏文件 fail-closed。"""
    raw = Path(str(adapter_path))
    candidates = [raw] if raw.is_absolute() else [
        Path(__file__).resolve().parents[2] / raw, Path.cwd() / raw]
    target = next((c for c in candidates if c.is_file()), None)
    if target is None:
        raise ExternalRequestError(
            f"定价适配器不存在（配置路径）：{adapter_path}")
    repo_root = Path(__file__).resolve().parents[2]
    if repo_root not in target.resolve().parents:
        raise ExternalRequestError(
            "定价适配器只允许仓库内技能层路径，拒绝仓库外代码。")
    key = str(target)
    if key not in _ADAPTER_CACHE:
        spec = importlib.util.spec_from_file_location(
            f"ext_req_pricing_{abs(hash(key))}", target)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if not hasattr(mod, "price_line"):
            raise ExternalRequestError(
                f"定价适配器缺少 price_line：{adapter_path}")
        _ADAPTER_CACHE[key] = mod
    return _ADAPTER_CACHE[key]


def _price_line(profile: Dict[str, Any], item: Dict[str, Any],
                qty: int, target_price: Optional[str]) -> Dict[str, Any]:
    adapter_path = profile.get("pricing_adapter")
    if adapter_path:
        return _load_adapter(adapter_path).price_line(
            item, qty, target_price)
    # 通用口径：目录价为报价，毛利=(价-成本)/价，底线价反解。
    floor = Decimal(profile["floor_margin"])
    if item.get("list_price") is None:
        return {"unit_price": None, "floor_price": None,
                "margin": None, "raised_to_floor": False,
                "target_margin": None, "target_below_floor": False,
                "notes": ["目录未配置价格，无法报价。"],
                "excluded_reason": "目录未配置价格，无法报价。"}
    price = Decimal(str(item["list_price"]))
    cost = (Decimal(str(item["unit_cost"]))
            if item.get("unit_cost") is not None else None)

    def margin_at(p: Decimal) -> Optional[Decimal]:
        if cost is None or p <= 0:
            return None
        return (p - cost) / p

    margin = margin_at(price)
    floor_price = (cost / (Decimal("1") - floor)
                   if cost is not None else None)
    target_margin = (margin_at(Decimal(target_price))
                     if target_price else None)
    return {
        "unit_price": _money(price),
        "floor_price": _money(floor_price) if floor_price else None,
        "margin": (str(margin.quantize(Decimal("0.0001")))
                   if margin is not None else None),
        "raised_to_floor": False,
        "target_margin": (str(target_margin.quantize(
            Decimal("0.0001"))) if target_margin is not None else None),
        "target_below_floor": bool(
            target_margin is not None and target_margin < floor),
        "notes": [], "excluded_reason": None,
    }


def _margin_at(profile: Dict[str, Any], item: Dict[str, Any],
               qty: int, unit_price: str) -> Optional[str]:
    adapter_path = profile.get("pricing_adapter")
    if adapter_path:
        mod = _load_adapter(adapter_path)
        if hasattr(mod, "margin_at"):
            return mod.margin_at(item, qty, unit_price)
    if item.get("unit_cost") is None:
        return None
    price = Decimal(str(unit_price))
    if price <= 0:
        return "-1.0000"
    margin = (price - Decimal(str(item["unit_cost"]))) / price
    return str(margin.quantize(Decimal("0.0001")))


# ---------------------------------------------------------------------------
# 文本解析（只抽明确写出的信息，抽不到如实留空，不编）
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_QTY_RE = re.compile(
    r"(\d[\d,]*)\s*(?:pcs?|pieces?|units?|sets?|packs?|hours?|件|个|套)",
    re.IGNORECASE)
_QTY_LABEL_RE = re.compile(
    r"(?:quantity|qty|数量)\s*[:：]?\s*(\d[\d,]*)", re.IGNORECASE)
_TARGET_RE = re.compile(
    r"(?:target price|our price|at|price of)?\s*"
    r"(?:USD|US\$|\$)\s*(\d+(?:\.\d+)?)", re.IGNORECASE)


def _parse_contact(text: str) -> Dict[str, Optional[str]]:
    email_match = _EMAIL_RE.search(text)
    name = None
    company = None
    subject = None
    for line in text.splitlines():
        low = line.strip().lower()
        if low.startswith("from:"):
            name = re.sub(r"<[^>]*>", "", line.split(":", 1)[1]).strip() \
                or None
        elif low.startswith("company:"):
            company = line.split(":", 1)[1].strip() or None
        elif low.startswith("subject:"):
            subject = line.split(":", 1)[1].strip() or None
    return {"name": name,
            "email": email_match.group(0) if email_match else None,
            "company": company, "subject": subject}


def _qty_near(text_low: str, keyword: str) -> Optional[int]:
    start = 0
    while True:
        idx = text_low.find(keyword, start)
        if idx < 0:
            return None
        window = text_low[idx:idx + len(keyword) + 60]
        match = _QTY_RE.search(window) or _QTY_LABEL_RE.search(window)
        if match:
            return int(match.group(1).replace(",", ""))
        start = idx + len(keyword)


def _match_catalog(profile: Dict[str, Any],
                   text: str) -> List[Dict[str, Any]]:
    text_low = text.lower()
    target_match = _TARGET_RE.search(text)
    target_price = target_match.group(1) if target_match else None
    lines = []
    for item in profile["catalog"]:
        keywords = item["keywords"] or [item["name"].lower()]
        hit = next((k for k in keywords if k and k in text_low), None)
        if hit is None and item["sku"].lower() in text_low:
            hit = item["sku"].lower()
        if hit is None:
            continue
        qty = _qty_near(text_low, hit)
        qty_assumed = qty is None
        if qty is None:
            global_qty = _QTY_LABEL_RE.search(text) or \
                _QTY_RE.search(text)
            qty = (int(global_qty.group(1).replace(",", ""))
                   if global_qty else item["moq"])
            qty_assumed = global_qty is None
        priced = _price_line(profile, item, qty, target_price)
        lines.append({
            "sku": item["sku"], "name": item["name"], "qty": qty,
            "qty_assumed": qty_assumed, "unit": item["unit"],
            "moq": item["moq"],
            "moq_ok": qty >= item["moq"],
            "target_price": target_price,
            "unit_price": priced.get("unit_price"),
            "floor_price": priced.get("floor_price"),
            "margin": priced.get("margin"),
            "raised_to_floor": bool(priced.get("raised_to_floor")),
            "target_margin": priced.get("target_margin"),
            "target_below_floor": bool(
                priced.get("target_below_floor")),
            "notes": list(priced.get("notes") or []),
            "excluded_reason": priced.get("excluded_reason"),
        })
    return lines


def _draft_body(profile: Dict[str, Any], contact: Dict[str, Any],
                lines: List[Dict[str, Any]]) -> str:
    greeting_name = (contact.get("name") or "").split(" ")[0] \
        if contact.get("name") else ""
    greeting = f"Dear {greeting_name}," if greeting_name else "Hello,"
    priced = [ln for ln in lines if ln["unit_price"] is not None]
    if not lines:
        return (
            f"{greeting}\n\nThank you for your inquiry. Could you "
            "please share more details about the item you are looking "
            "for (specification, quantity and destination), so we can "
            "check availability and come back with a quotation?\n\n"
            "Best regards")
    if not priced:
        names = ", ".join(ln["name"] for ln in lines)
        return (
            f"{greeting}\n\nThank you for your inquiry about {names}. "
            "We are checking the details on our side and will come "
            "back to you shortly.\n\nBest regards")
    rows = []
    for ln in priced:
        rows.append(
            f"- {ln['name']}: USD {ln['unit_price']} per {ln['unit']} "
            f"(quantity {ln['qty']})")
    template = profile.get("draft_template")
    if template:
        return template.format(
            greeting=greeting, lines="\n".join(rows),
            name=contact.get("name") or "")
    return (
        f"{greeting}\n\nThank you for your inquiry. Our quotation:\n"
        + "\n".join(rows)
        + "\n\nPlease let us know if the quantity or specification "
          "changes, and we will update the quotation accordingly.\n\n"
          "Best regards")


def _refresh_flags(profile: Dict[str, Any],
                   req: Dict[str, Any]) -> None:
    floor = Decimal(profile["floor_margin"])
    flags: List[str] = []
    below = False
    for ln in req["lines"]:
        if ln.get("excluded_reason"):
            flags.append(f"{ln['name']}：{ln['excluded_reason']}")
        if ln.get("raised_to_floor"):
            flags.append(
                f"{ln['name']}：阶梯价净利率低于 "
                f"{floor * 100:.0f}% 底线，已抬至底线价 "
                f"USD {ln['unit_price']}，请确认。")
        if ln.get("target_below_floor"):
            below = True
            flags.append(
                f"{ln['name']}：客户目标价 USD {ln['target_price']} "
                f"净利率 {ln['target_margin']}，破 "
                f"{floor * 100:.0f}% 毛利底线，标红交负责人，"
                "不得按目标价回复。")
        if ln.get("margin") is not None and \
                Decimal(str(ln["margin"])) < floor:
            below = True
            flags.append(
                f"{ln['name']}：草稿价 USD {ln['unit_price']} "
                f"净利率 {ln['margin']} 破 {floor * 100:.0f}% "
                "毛利底线，标红交负责人，审批拦截。")
        if not ln.get("moq_ok", True):
            flags.append(
                f"{ln['name']}：数量 {ln['qty']} 低于起订量 "
                f"{ln['moq']}。")
        if ln.get("qty_assumed"):
            flags.append(
                f"{ln['name']}：询盘未写数量，按起订量 {ln['qty']} "
                "估算报价，回复前请确认。")
    req["flags"] = flags
    req["below_floor"] = below


# ---------------------------------------------------------------------------
# 登记 / 查询 / 改价
# ---------------------------------------------------------------------------

def register_request(*, space_id: str, raw_text: str,
                     source: str = "paste",
                     now: Optional[float] = None,
                     path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    text = str(raw_text or "").strip()
    if not text:
        raise ExternalRequestError("请求文本不能为空")
    if len(text) > _MAX_TEXT:
        raise ExternalRequestError("请求文本过长")
    ts = float(now if now is not None else time.time())
    with _LOCK:
        state = _load(path)
        profile = state["profiles"].get(space)
        if profile is None:
            raise ExternalRequestError(
                "该 Space 尚未配置外部请求 profile（目录未配置），"
                "不借用其他 Space 的目录。")
        contact = _parse_contact(text)
        lines = _match_catalog(profile, text)
        req: Dict[str, Any] = {
            "id": f"req_{uuid.uuid4().hex[:12]}",
            "space_id": space, "source": str(source or "paste"),
            "raw_text": text, "contact": contact, "lines": lines,
            "status": "drafted" if lines else "unmatched",
            "created_at": ts, "updated_at": ts,
            "followup_due_at": ts + profile["followup_days"] * 86400,
            "followup_notified_for": None,
            "approval_id": None, "sent_at": None,
            "draft": {
                "body": _draft_body(profile, contact, lines),
                "generation_mode": "template",
                "generation_note": (
                    "模板草稿（无模型接入时按模板生成，明示分档；"
                    "发送前请人工核对）。"),
            },
        }
        _refresh_flags(profile, req)
        state["requests"].append(req)
        _save(state, path)
        return req


def _find(state: Dict[str, Any], request_id: str,
          space_id: str) -> Optional[Dict[str, Any]]:
    for req in state["requests"]:
        if req["id"] == request_id and req["space_id"] == space_id:
            return req
    return None


def get_request(request_id: str, *, space_id: str,
                path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    space = _require_space(space_id)
    return _find(_load(path), request_id, space)


def list_requests(*, space_id: str,
                  path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    rows = [r for r in _load(path)["requests"]
            if r["space_id"] == space]
    return sorted(rows, key=lambda r: r["created_at"], reverse=True)


def update_draft_price(request_id: str, *, space_id: str, sku: str,
                       unit_price: str,
                       path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    price = _decimal(unit_price, "unit_price")
    if price <= 0:
        raise ExternalRequestError("unit_price 须 > 0")
    with _LOCK:
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        profile = state["profiles"][space]
        item = next((i for i in profile["catalog"]
                     if i["sku"] == sku), None)
        line = next((ln for ln in req["lines"]
                     if ln["sku"] == sku), None)
        if item is None or line is None:
            raise ExternalRequestError("该请求无此目录行")
        line["unit_price"] = _money(price)
        line["margin"] = _margin_at(profile, item, line["qty"],
                                     line["unit_price"])
        req["draft"]["body"] = _draft_body(
            profile, req["contact"], req["lines"])
        _refresh_flags(profile, req)
        req["updated_at"] = time.time()
        _save(state, path)
        return req


# ---------------------------------------------------------------------------
# 发送审批门（只建审批；批准只标待发送；绝不真发）
# ---------------------------------------------------------------------------

def request_send_approval(
        request_id: str, *, space_id: str,
        card_creator: Callable[[Dict[str, Any]], str],
        path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    with _LOCK:
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        if req["below_floor"]:
            raise ExternalRequestBlocked(
                "草稿破毛利底线（标红），审批拦截：先改价或由 "
                "负责人裁定，不建发送审批。")
        if req["status"] in ("pending_approval", "ready_to_send"):
            raise ExternalRequestBlocked(
                f"该请求已是 {req['status']}，不重复建审批。")
        approval_id = card_creator(dict(req))
        if not approval_id:
            raise ExternalRequestError("审批单创建失败，状态未推进")
        req["approval_id"] = str(approval_id)
        req["status"] = "pending_approval"
        req["updated_at"] = time.time()
        _save(state, path)
        return req


def sync_approval_status(
        request_id: str, *, space_id: str,
        approval_lookup: Callable[[str], Optional[str]],
        path: Optional[Path] = None) -> Dict[str, Any]:
    """把审批结果同步回请求：批准→待发送（绝不真发），拒绝→草稿。"""
    space = _require_space(space_id)
    with _LOCK:
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        if req["status"] == "pending_approval" and req["approval_id"]:
            decision = approval_lookup(req["approval_id"])
            if decision == "approved":
                req["status"] = "ready_to_send"
            elif decision in ("rejected", "expired"):
                req["status"] = "drafted" if req["lines"] \
                    else "unmatched"
                req["approval_id"] = None
            req["updated_at"] = time.time()
            _save(state, path)
        return req


# ---------------------------------------------------------------------------
# 跟进提醒（挂既有巡检/通知面，不造第二调度/第二通知）
# ---------------------------------------------------------------------------

def due_followups(*, now: Optional[float] = None,
                  path: Optional[Path] = None) -> List[Dict[str, Any]]:
    ts = float(now if now is not None else time.time())
    return [r for r in _load(path)["requests"]
            if r["status"] in OPEN_STATUSES
            and float(r["followup_due_at"]) <= ts]


def reschedule_followup(request_id: str, *, space_id: str,
                        due_at: float,
                        path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    with _LOCK:
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        req["followup_due_at"] = float(due_at)
        req["followup_notified_for"] = None
        req["updated_at"] = time.time()
        _save(state, path)
        return req


def poll_followups(*, now: Optional[float] = None,
                   notifier: Optional[Callable[..., Any]] = None,
                   path: Optional[Path] = None) -> Dict[str, Any]:
    """巡检每轮调用：到期跟进经既有通知面呈现，同周期只提醒一次。"""
    ts = float(now if now is not None else time.time())
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    due = notified = errors = 0
    with _LOCK:
        state = _load(path)
        for req in state["requests"]:
            if req["status"] not in OPEN_STATUSES:
                continue
            if float(req["followup_due_at"]) > ts:
                continue
            due += 1
            if req.get("followup_notified_for") == \
                    req["followup_due_at"]:
                continue
            contact = req["contact"].get("email") or \
                req["contact"].get("name") or "外部请求"
            try:
                notifier(
                    f"external-request-followup-{req['id']}-"
                    f"{int(req['followup_due_at'])}",
                    "外部请求跟进到期",
                    f"{contact} 的请求已到跟进时间"
                    f"（状态 {req['status']}），请查看草稿。")
                req["followup_notified_for"] = req["followup_due_at"]
                notified += 1
            except Exception:  # noqa: BLE001 - 通知失败不拖垮巡检
                logger.warning("external request followup notify "
                               "failed", exc_info=True)
                errors += 1
        _save(state, path)
    return {"due": due, "notified": notified, "errors": errors}


def status(*, space_id: str,
           path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    rows = [r for r in _load(path)["requests"]
            if r["space_id"] == space]
    now = time.time()
    return {
        "space_id": space,
        "configured": space in _load(path)["profiles"],
        "total": len(rows),
        "drafted": sum(1 for r in rows if r["status"] == "drafted"),
        "unmatched": sum(1 for r in rows
                         if r["status"] == "unmatched"),
        "below_floor": sum(1 for r in rows if r["below_floor"]),
        "pending_approval": sum(
            1 for r in rows if r["status"] == "pending_approval"),
        "ready_to_send": sum(
            1 for r in rows if r["status"] == "ready_to_send"),
        "due_followups": sum(
            1 for r in rows if r["status"] in OPEN_STATUSES
            and float(r["followup_due_at"]) <= now),
        "latest": [{
            "id": r["id"], "status": r["status"],
            "contact": r["contact"].get("email")
            or r["contact"].get("name") or "",
            "below_floor": r["below_floor"],
            "lines": [{"sku": ln["sku"], "name": ln["name"],
                       "qty": ln["qty"],
                       "unit_price": ln["unit_price"]}
                      for ln in r["lines"]],
            "followup_due_at": r["followup_due_at"],
        } for r in sorted(rows, key=lambda x: x["created_at"],
                          reverse=True)[:5]],
    }
