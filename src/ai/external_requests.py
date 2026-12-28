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

账本：单一 ``external-requests.json`` 原子落盘，整段
read-modify-write 在跨进程文件锁内（``json_ledger_write_txn``，
多网关/巡检进程并发不丢更新）；profile 与请求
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

from src.common.poll_value import poll_now_or_raise
from src.common.scheduler_value import due_epoch_or_none
from src.common.locale_value import currency_code_or_none
from src.common.refresh_value import decimal_or_none, quantity_or_none

logger = logging.getLogger("jarvis.external_requests")

_LOCK = threading.Lock()
_MAX_TEXT = 20000
_ADAPTER_CACHE: Dict[str, Any] = {}

OPEN_STATUSES = ("drafted", "unmatched", "pending_approval",
                 "ready_to_send")
# 批准只标待发送；待发送不是永久授权。超过 TTL 未真发，旧批准
# 内容（价格/底线口径可能已变）fail-closed 回草稿重新申请，
# 绝不让陈旧批准在真发送接通后被直接发出。
READY_TO_SEND_TTL_SECONDS = 7 * 86400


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


_REQ_KEYS = ("id", "space_id", "status", "lines", "contact",
             "draft", "followup_due_at", "below_floor")


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """账本不存在=空账本；损坏/形状非法 fail-closed，绝不吞空覆写。

    旧实现任何异常都返回空状态，下一次 _save 即把损坏账本整体
    覆写成空账本（全部 profile/请求静默丢失）。现在损坏即报错、
    原文件不动，交负责人处置。
    """
    from src.common.atomic_write import read_text_with_retry

    store = _store_path(path)
    try:
        text = read_text_with_retry(store)
    except FileNotFoundError:
        return {"profiles": {}, "requests": []}
    except OSError as exc:
        raise ExternalRequestError(f"账本读取失败：{exc}") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise ExternalRequestError(
            "账本损坏（JSON 解析失败），拒绝吞空覆写，请人工处置。"
        ) from exc
    if not isinstance(raw, dict) \
            or not isinstance(raw.get("profiles", {}), dict) \
            or not isinstance(raw.get("requests", []), list):
        raise ExternalRequestError("账本形状非法，拒绝继续（fail-closed）")
    raw.setdefault("profiles", {})
    raw.setdefault("requests", [])
    for prof in raw["profiles"].values():
        if not isinstance(prof, dict) \
                or not isinstance(prof.get("catalog"), list) \
                or "floor_margin" not in prof:
            raise ExternalRequestError(
                "账本 profile 形状非法，拒绝继续（fail-closed）")
    for req in raw["requests"]:
        if not isinstance(req, dict) or any(
                k not in req for k in _REQ_KEYS) \
                or not isinstance(req["lines"], list) \
                or not isinstance(req["contact"], dict) \
                or not isinstance(req["draft"], dict) \
                or due_epoch_or_none(req["followup_due_at"]) is None:
            raise ExternalRequestError(
                "账本请求条目形状非法，拒绝继续（fail-closed）")
    return raw


def _txn(path: Optional[Path] = None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_LOCK, description="外部请求账本")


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
    if isinstance(value, bool) or isinstance(
            value, (list, dict)) or "_" in str(value):
        raise ExternalRequestError(f"{what} 不是合法数字：{value!r}")
    try:
        out = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ExternalRequestError(f"{what} 不是合法数字：{value!r}") \
            from exc
    if not out.is_finite() or abs(out) > Decimal("1e15"):
        # 1e999 这类有限但天文数字会在 quantize 时溢出炸掉请求
        raise ExternalRequestError(f"{what} 不是有限数字：{value!r}")
    return out


def _money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------------------
# profile 配置（目录/底线/适配器全是数据，核心不认具体业务）
# ---------------------------------------------------------------------------

def _validate_template(template: Any) -> str:
    """草稿模板只许 {greeting}/{lines}/{name} 纯占位。

    判定唯一权威 template_value（template-check）：容器/非文本、
    属性/下标访问、未知占位、转换与无界格式宽度（填充 DoS）
    一律 fail-closed，不回吐模板内容。
    """
    from src.common.template_value import judged_template

    judged = judged_template(
        template, ("greeting", "lines", "name"), max_chars=5000)
    if judged is None:
        raise ExternalRequestError(
            "draft_template 只许 {greeting}/{lines}/{name} 纯占位")
    return judged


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
    if draft_template is not None:
        draft_template = _validate_template(draft_template)
    try:
        follow_days = int(followup_days)
    except (TypeError, ValueError) as exc:
        raise ExternalRequestError("followup_days 须为整数") from exc
    if isinstance(followup_days, bool) or not 1 <= follow_days <= 3650:
        raise ExternalRequestError("followup_days 须在 1..3650 内")
    items = []
    seen_sku = set()
    for raw in catalog:
        if not isinstance(raw, dict) or not str(
                raw.get("sku") or "").strip():
            raise ExternalRequestError("目录条目须带 sku")
        sku = str(raw["sku"]).strip()
        if sku in seen_sku:
            raise ExternalRequestError(f"目录 sku 重复：{sku}")
        seen_sku.add(sku)
        for field in ("keywords", "flags"):
            val = raw.get(field)
            if val is not None and (not isinstance(val, list)
                                    or not all(isinstance(x, str)
                                               for x in val)):
                raise ExternalRequestError(
                    f"目录 {field} 须为字符串列表")
        unit_cost = raw.get("unit_cost")
        if unit_cost is not None and _decimal(
                unit_cost, "unit_cost") < 0:
            raise ExternalRequestError("unit_cost 不得为负")
        list_price = raw.get("list_price")
        if list_price is not None and _decimal(
                list_price, "list_price") <= 0:
            raise ExternalRequestError("list_price 须 > 0")
        try:
            moq = int(raw.get("moq") or 1)
        except (TypeError, ValueError) as exc:
            raise ExternalRequestError("moq 须为整数") from exc
        if isinstance(raw.get("moq"), bool) or moq < 1:
            raise ExternalRequestError("moq 须 >= 1")
        items.append({
            "sku": sku,
            "name": str(raw.get("name") or raw["sku"]).strip(),
            "keywords": [k.strip().lower()
                         for k in (raw.get("keywords") or [])
                         if k.strip()],
            "supplier": str(raw.get("supplier") or ""),
            "unit_cost": (str(_decimal(unit_cost, "unit_cost"))
                          if unit_cost is not None else None),
            "list_price": (str(_decimal(list_price, "list_price"))
                           if list_price is not None else None),
            "moq": moq,
            "unit": str(raw.get("unit") or "pc"),
            "flags": list(raw.get("flags") or []),
        })
    profile = {
        "space_id": space, "name": str(name or space),
        "catalog": items, "pricing_adapter": pricing_adapter,
        "floor_margin": str(floor),
        "followup_days": follow_days,
        "draft_template": draft_template,
    }
    with _txn(path):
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
    skills_root = Path(__file__).resolve().parents[2] / "skills"
    resolved = target.resolve()
    if skills_root not in resolved.parents \
            or resolved.suffix != ".py":
        # 旧实现只查仓库内：配置任意仓库 .py 都会先 exec_module
        # 执行其顶层代码、后查 price_line，等于任意代码执行面。
        raise ExternalRequestError(
            "定价适配器只允许仓库 skills/ 技能层路径，"
            "拒绝其余代码。")
    # 缓存键带文件 stamp：适配器改价/修 bug 后下次报价即重载，
    # 不再进程生命周期内用旧定价（cache-sweep 2026-12-26）。
    stat = resolved.stat()
    key = str(resolved)
    stamp = (stat.st_mtime_ns, stat.st_size)
    cached = _ADAPTER_CACHE.get(key)
    if cached is None or cached[0] != stamp:
        spec = importlib.util.spec_from_file_location(
            f"ext_req_pricing_{abs(hash(key))}", target)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if not hasattr(mod, "price_line"):
            raise ExternalRequestError(
                f"定价适配器缺少 price_line：{adapter_path}")
        _ADAPTER_CACHE[key] = (stamp, mod)
        cached = _ADAPTER_CACHE[key]
    return cached[1]


def _price_line(profile: Dict[str, Any], item: Dict[str, Any],
                qty: int, target_price: Optional[str]) -> Dict[str, Any]:
    adapter_path = profile.get("pricing_adapter")
    if adapter_path:
        try:
            priced = _load_adapter(adapter_path).price_line(
                item, qty, target_price)
        except ExternalRequestError:
            raise
        except Exception as exc:  # noqa: BLE001 - 适配器坏=配置坏
            raise ExternalRequestError(
                f"定价适配器执行失败：{exc}") from exc
        if not isinstance(priced, dict):
            raise ExternalRequestError("定价适配器返回形状非法")
        priced = dict(priced)
        for field, positive in (("unit_price", True),
                                ("floor_price", True),
                                ("margin", False),
                                ("target_margin", False)):
            val = priced.get(field)
            if val is not None:
                num = _decimal(val, f"适配器 {field}")
                if positive and num <= 0:
                    raise ExternalRequestError(
                        f"适配器 {field} 须 > 0：{val!r}")
                # Canonical string form: adapter Decimal/float/
                # padded values must not crash JSON ledger save
                # or leak raw forms into the draft.
                priced[field] = (_money(num) if positive else
                                 str(num.quantize(Decimal("0.0001"))))
        return priced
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
    r"(?<![\d.])(\d[\d,]*)\s*"
    r"(?:pcs?|pieces?|units?|sets?|packs?|hours?|件|个|套)",
    re.IGNORECASE)
_QTY_LABEL_RE = re.compile(
    r"(?:quantity|qty|数量)\s*[:：]?\s*(?<![\d.])(\d[\d,]*)",
    re.IGNORECASE)
_AMOUNT = r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
_CUR = r"(USD|US\$|\$|EUR|€|GBP|£|CNY|RMB|¥|JPY|AUD|CAD|SGD|HKD)"
_CUR_NORM = {"$": "USD", "US$": "USD", "€": "EUR", "£": "GBP",
             "¥": "CNY", "RMB": "CNY"}
_TARGET_EXPLICIT_RE = re.compile(
    r"(?:target\s+price|target|our\s+price|price\s+of|at)\b"
    r"[^0-9$€£¥]{0,24}?(?:" + _CUR + r"\s*)?" + _AMOUNT
    + r"(?:\s*" + _CUR + r")?", re.IGNORECASE)
_TARGET_ANY_USD_RE = re.compile(
    r"(?:USD|US\$|\$)\s*" + _AMOUNT + r"|" + _AMOUNT
    + r"\s*(?:USD|US\$)", re.IGNORECASE)


def _parse_target(text: str):
    """客户目标价：显式 target 短语优先，币种如实带出。

    旧实现取文本里第一个 $ 金额：budget $10000 / shipping $5 会
    掩盖真目标价；45 USD（后缀）、$.45、EUR 45 全部漏检，
    破底线目标价静默放行。非 USD 目标价不换算、不猜汇率，
    由 _refresh_flags 标红拦截交负责人。
    """
    match = _TARGET_EXPLICIT_RE.search(text)
    if match:
        cur = match.group(1) or match.group(3)
        amount = match.group(2).replace(",", "")
        if cur:
            return amount, _CUR_NORM.get(cur.upper(), cur.upper())
        return amount, "USD"
    match = _TARGET_ANY_USD_RE.search(text)
    if match:
        amount = (match.group(1) or match.group(2)).replace(",", "")
        return amount, "USD"
    return None, None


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
    target_price, target_currency = _parse_target(text)
    priced_target = target_price if target_currency == "USD" else None
    lines = []
    for item in profile["catalog"]:
        keywords = item["keywords"] or [item["name"].lower()]
        hit = next((k for k in keywords if k and k in text_low), None)
        if hit is None and item["sku"].lower() in text_low:
            hit = item["sku"].lower()
        if hit is None:
            continue
        qty = _qty_near(text_low, hit)
        if qty == 0:
            qty = None  # 0 件不是数量，按未写处理并标 assumed
        qty_assumed = qty is None
        if qty is None:
            global_qty = _QTY_LABEL_RE.search(text) or \
                _QTY_RE.search(text)
            qty = (int(global_qty.group(1).replace(",", ""))
                   if global_qty else item["moq"])
            if qty == 0:
                qty = item["moq"]
                qty_assumed = True
            else:
                qty_assumed = global_qty is None
        priced = _price_line(profile, item, qty, priced_target)
        lines.append({
            "sku": item["sku"], "name": item["name"], "qty": qty,
            "qty_assumed": qty_assumed, "unit": item["unit"],
            "moq": item["moq"],
            "moq_ok": qty >= item["moq"],
            "target_price": target_price,
            "target_currency": target_currency,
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
    from src.common.welcome_value import (
        contact_name_or_empty, greeting_first_name)

    greeting_name = greeting_first_name(contact.get("name"))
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
    unpriced = [ln for ln in lines if ln["unit_price"] is None]
    for ln in priced:
        rows.append(
            f"- {ln['name']}: USD {ln['unit_price']} per {ln['unit']} "
            f"(quantity {ln['qty']})")
    template = profile.get("draft_template")
    if template:
        # 篡改账本的模板渲染时复判（template-check）：垃圾模板
        # 回落默认草稿，不崩、不漏属性、不无界填充。
        from src.common.template_value import render_judged_template

        rendered = render_judged_template(
            template,
            {"greeting": greeting, "lines": "\n".join(rows),
             "name": contact_name_or_empty(contact.get("name"))},
            ("greeting", "lines", "name"), max_chars=5000)
        if rendered is not None:
            return rendered
    extra = ""
    if unpriced:
        extra = ("\n\nWe are still checking: "
                 + ", ".join(ln["name"] for ln in unpriced)
                 + " and will confirm separately.")
    return (
        f"{greeting}\n\nThank you for your inquiry. Our quotation:\n"
        + "\n".join(rows) + extra
        + "\n\nPlease let us know if the quantity or specification "
          "changes, and we will update the quotation accordingly.\n\n"
          "Best regards")


def _recompute_margin(profile, item, qty, unit_price):
    """按当前 profile 重算净利率；适配器无 margin_at 时不猜。"""
    adapter_path = profile.get("pricing_adapter")
    if adapter_path and not hasattr(
            _load_adapter(adapter_path), "margin_at"):
        return None
    return _margin_at(profile, item, qty, unit_price)


def _refresh_flags(profile: Dict[str, Any],
                   req: Dict[str, Any]) -> None:
    """按当前 profile（底线/目录成本/MOQ）重算标红，不信旧快照。

    旧实现只看登记时算好的 below_floor：登记后抬高底线、改目录
    成本，旧草稿照样建审批。审批/同步前必须先过这里。
    形状判定（refresh-check）：篡改账本的容器 floor/qty/margin/
    catalog 行曾崩整面、容器币种 repr 骑行进 flags；现判定后
    无法复核一律标红 fail-closed，不崩不回吐。
    """
    if not isinstance(req, dict):
        return
    flags: List[str] = []
    below = False

    def _block(message: str) -> None:
        nonlocal below
        below = True
        flags.append(message)

    if not isinstance(profile, dict):
        req["flags"] = ["目录配置形状非法，草稿价无法复核，"
                        "标红交负责人，审批拦截。"]
        req["below_floor"] = True
        return
    floor = decimal_or_none(profile.get("floor_margin"))
    if floor is None or not (Decimal("0") <= floor < Decimal("1")):
        req["flags"] = ["毛利底线配置非法，草稿价无法复核，"
                        "标红交负责人，审批拦截。"]
        req["below_floor"] = True
        return
    catalog: Dict[str, Dict[str, Any]] = {}
    raw_catalog = profile.get("catalog")
    if not isinstance(raw_catalog, list):
        _block("目录形状非法，草稿价无法按当前目录复核，"
               "标红交负责人，审批拦截。")
    else:
        for row in raw_catalog:
            sku = row.get("sku") if isinstance(row, dict) else None
            if not isinstance(sku, str) or not sku.strip():
                _block("目录含非法条目，草稿价无法完整复核，"
                       "标红交负责人，审批拦截。")
                continue
            catalog[sku] = row
    raw_lines = req.get("lines")
    if not isinstance(raw_lines, list):
        _block("草稿行形状非法，无法复核，标红交负责人，审批拦截。")
        req["flags"] = flags
        req["below_floor"] = True
        return
    for ln in raw_lines:
        if not isinstance(ln, dict):
            _block("草稿含非法行，无法复核，标红交负责人，审批拦截。")
            continue
        raw_name = ln.get("name")
        name = (raw_name.strip()[:128]
                if isinstance(raw_name, str) and raw_name.strip()
                else "未命名行")
        sku = ln.get("sku")
        item = catalog.get(sku) if isinstance(sku, str) else None
        qty = quantity_or_none(ln.get("qty"))
        if item is None:
            # Catalog line removed since drafting: price/margin/
            # MOQ can no longer be rechecked against the current
            # profile, so the stale snapshot must not carry the
            # draft into approval / ready_to_send (fail-closed).
            _block(f"{name}：目录行已不存在，草稿价无法按当前"
                   "目录复核，标红交负责人，审批拦截。")
        else:
            moq = quantity_or_none(item.get("moq"))
            if qty is None or moq is None:
                ln["moq_ok"] = False
                _block(f"{name}：数量或起订量形状非法，无法复核，"
                       "标红交负责人，审批拦截。")
            else:
                ln["moq"] = item["moq"]
                ln["moq_ok"] = qty >= moq
            if ln.get("unit_price") is not None:
                price = decimal_or_none(ln.get("unit_price"))
                margin = None
                if price is not None and qty is not None:
                    try:
                        margin = decimal_or_none(_recompute_margin(
                            profile, item, ln["qty"],
                            ln["unit_price"]))
                    except Exception:  # noqa: BLE001 - 复核失败标红
                        margin = None
                if margin is not None:
                    ln["margin"] = str(margin)
                else:
                    _block(f"{name}：草稿价毛利无法按当前目录"
                           "复核（成本/适配器缺失），标红交负责人，"
                           "审批拦截。")
            target_price = decimal_or_none(ln.get("target_price"))
            # Currency judgement is locale_value's alone
            # (currency-check-b): shadow USD (usd/fullwidth/
            # padded) is USD, not a second non-USD bucket.
            _raw_cur = ln.get("target_currency", "USD")
            _cur_code = (None if _raw_cur is None
                         else currency_code_or_none(_raw_cur))
            if target_price is not None and _cur_code == "USD" \
                    and qty is not None:
                try:
                    tm = decimal_or_none(_recompute_margin(
                        profile, item, ln["qty"],
                        ln["target_price"]))
                except Exception:  # noqa: BLE001 - 复核失败标红
                    tm = None
                if tm is not None:
                    ln["target_margin"] = str(tm)
                    ln["target_below_floor"] = tm < floor
        currency = ln.get("target_currency")
        _code = (None if currency is None
                 else currency_code_or_none(currency))
        if currency is not None and _code != "USD":
            # Only a judged code is shown; junk/secret/bidi
            # currency never echoes into flags.
            shown = _code or "非法币种"
            _block(f"{name}：客户目标价币种 {shown} 非 USD，"
                   "未换算，标红交负责人，审批拦截。")
        excluded = ln.get("excluded_reason")
        if isinstance(excluded, str) and excluded.strip():
            flags.append(f"{name}：{excluded.strip()[:256]}")
        if ln.get("raised_to_floor") is True:
            price = decimal_or_none(ln.get("unit_price"))
            flags.append(
                f"{name}：阶梯价净利率低于 {floor * 100:.0f}% "
                f"底线，已抬至底线价 USD "
                f"{price if price is not None else '未知'}，请确认。")
        if ln.get("target_below_floor") is True:
            below = True
            target_price = decimal_or_none(ln.get("target_price"))
            target_margin = decimal_or_none(ln.get("target_margin"))
            flags.append(
                f"{name}：客户目标价 USD "
                f"{target_price if target_price is not None else '未知'} "
                f"净利率 "
                f"{target_margin if target_margin is not None else '未知'}，"
                f"破 {floor * 100:.0f}% 毛利底线，标红交负责人，"
                "不得按目标价回复。")
        margin = decimal_or_none(ln.get("margin"))
        if ln.get("margin") is not None and margin is None:
            _block(f"{name}：草稿价净利率形状非法，无法复核，"
                   "标红交负责人，审批拦截。")
        elif margin is not None and margin < floor:
            below = True
            price = decimal_or_none(ln.get("unit_price"))
            flags.append(
                f"{name}：草稿价 USD "
                f"{price if price is not None else '未知'} "
                f"净利率 {margin} 破 {floor * 100:.0f}% "
                "毛利底线，标红交负责人，审批拦截。")
        if ln.get("moq_ok") is False and qty is not None:
            moq = quantity_or_none(ln.get("moq"))
            if moq is not None:
                flags.append(
                    f"{name}：数量 {qty} 低于起订量 {moq}。")
        if ln.get("qty_assumed") is True and qty is not None:
            flags.append(
                f"{name}：询盘未写数量，按起订量 {qty} "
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
    with _txn(path):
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
    with _txn(path):
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        if req["status"] not in ("drafted", "unmatched"):
            # 审批卡上是旧草稿；待审批/待发送后改价等于绕过审批
            # 内容（批准后降价仍 ready_to_send）。先拒绝/过期回
            # 草稿态再改。
            raise ExternalRequestBlocked(
                f"该请求已是 {req['status']}，审批内容已锁定，"
                "不得改价。")
        profile = state["profiles"].get(space)
        if profile is None:
            raise ExternalRequestError("该 Space profile 不存在")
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
    with _txn(path):
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        profile = state["profiles"].get(space)
        if profile is None:
            raise ExternalRequestError("该 Space profile 不存在")
        _refresh_flags(profile, req)
        if req["below_floor"]:
            _save(state, path)
            raise ExternalRequestBlocked(
                "草稿破毛利底线（标红），审批拦截：先改价或由 "
                "负责人裁定，不建发送审批。")
        if any(not ln.get("moq_ok", True) or ln["qty"] <= 0
               for ln in req["lines"]):
            _save(state, path)
            raise ExternalRequestBlocked(
                "草稿数量低于起订量，审批拦截：确认数量或调整 "
                "目录 MOQ 后再申请。")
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
    with _txn(path):
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        if req["status"] == "pending_approval" and req["approval_id"]:
            decision = approval_lookup(req["approval_id"])
            profile = state["profiles"].get(space)
            if profile is not None:
                _refresh_flags(profile, req)
            if decision == "approved" and profile is not None \
                    and not req["below_floor"] \
                    and all(ln.get("moq_ok", True)
                            for ln in req["lines"]):
                req["status"] = "ready_to_send"
                req["ready_at"] = time.time()
            elif decision == "approved":
                # 批准的是旧草稿；当前口径已破底线/破 MOQ，
                # 或 profile 已不存在无法复核（fail-closed），
                # 不得标待发送，回草稿重新申请。
                req["status"] = "drafted" if req["lines"] \
                    else "unmatched"
                req["approval_id"] = None
                req["ready_at"] = None
                req["flags"] = list(req["flags"]) + [
                    "审批通过后按当前底线复核未过，已回草稿，"
                    "请改价后重新申请。"]
            elif decision in ("rejected", "expired",
                              "superseded", "invalidated"):
                # superseded/invalidated 是审批中心终态，旧实现
                # 不处理会让请求永久卡在 pending_approval。
                req["status"] = "drafted" if req["lines"] \
                    else "unmatched"
                req["approval_id"] = None
                req["ready_at"] = None
            req["updated_at"] = time.time()
            _save(state, path)
        return req


# ---------------------------------------------------------------------------
# 跟进提醒（挂既有巡检/通知面，不造第二调度/第二通知）
# ---------------------------------------------------------------------------

def due_followups(*, now: Optional[float] = None,
                  path: Optional[Path] = None) -> List[Dict[str, Any]]:
    ts = poll_now_or_raise(now)  # garbage clock: neutral refusal
    return [r for r in _load(path)["requests"]
            if r["status"] in OPEN_STATUSES
            and float(r["followup_due_at"]) <= ts]


def reschedule_followup(request_id: str, *, space_id: str,
                        due_at: float,
                        path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    # schedule-check-d: bool/str/astronomical due coerced (True=1970
    # due now, huge never fires). Exact sane epoch only.
    due = due_epoch_or_none(due_at)
    if due is None:
        raise ExternalRequestError("due_at 须为有限正时间戳")
    with _txn(path):
        state = _load(path)
        req = _find(state, request_id, space)
        if req is None:
            raise ExternalRequestError("请求不存在")
        req["followup_due_at"] = due
        req["followup_notified_for"] = None
        req["updated_at"] = time.time()
        _save(state, path)
        return req


def _expire_stale_ready(state: Dict[str, Any], ts: float) -> int:
    """ready_to_send 超 TTL 回草稿（fail-closed）；返回过期数。

    旧账本无 ready_at 时用 updated_at 兜底；时间缺失/非法/
    非有限一律过期，绝不把无法证明新鲜度的批准留作待发送。
    """
    expired = 0
    for req in state["requests"]:
        if req["status"] != "ready_to_send":
            continue
        from src.common.expiry_value import fresh_within

        ready_at = req.get("ready_at", req.get("updated_at"))
        fresh = fresh_within(ready_at, ts, READY_TO_SEND_TTL_SECONDS)
        if fresh:
            continue
        req["status"] = "drafted" if req["lines"] else "unmatched"
        req["approval_id"] = None
        req["ready_at"] = None
        req["flags"] = list(req.get("flags") or []) + [
            "待发送批准已过期（超过 7 天未发送），已回草稿，"
            "请复核后重新申请审批。"]
        req["updated_at"] = ts
        expired += 1
    return expired


def poll_followups(*, now: Optional[float] = None,
                   notifier: Optional[Callable[..., Any]] = None,
                   path: Optional[Path] = None) -> Dict[str, Any]:
    """巡检每轮调用：到期跟进经既有通知面呈现，同周期只提醒一次。"""
    ts = poll_now_or_raise(now)  # garbage clock: neutral refusal
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    due = notified = errors = 0
    with _txn(path):
        state = _load(path)
        expired_ready = _expire_stale_ready(state, ts)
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
    return {"due": due, "notified": notified, "errors": errors,
            "expired_ready": expired_ready}


def status(*, space_id: str,
           path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    state = _load(path)
    rows = [r for r in state["requests"]
            if r["space_id"] == space]
    now = time.time()
    return {
        "space_id": space,
        "configured": space in state["profiles"],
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
