"""发票标注字段解析（B05）：只解析 OCR 已得文本的标注字段
（发票代码/号码、购销方与税号、不含税金额/税率/税额/价税合计）
并做价税一致性校验。OCR 唯一权威 src/ocr（RapidOCR Apache-2.0），
金额候选选取唯一权威 src/calendar_ledger/ledger.parse_invoice_text
（TS 判定），本模块不重判、不假 OCR、不自动入账（auto_booked 恒
False，金额/税号须人工确认）。PaddleOCR Apache-2.0/invoice2data MIT
为 POC 候选，本轮零新依赖不引入；云 OCR 数据出境+花费 H 待批准。

判定唯一权威是 TS 核心
``sidecar/src/invoice-fields-judgement.ts``
（双引擎 271A 真移植，判定形态 Paperclip MIT
validators，IPC ``office.invoice_fields``）：
标注字段接受/购销方名称截断、税号格式门、金额
字段接受、税率接受、价税与税率一致性警告序、
发票号码缺失警告、needs_review/auto_booked
常量。此前 Python 判定已删，本模块只做旧序探针
适配：探针按旧序执行并在首个潜在拒绝/探针错误
处停探，typed facts 进 IPC（存在/真值布尔、
格式/一致性比较布尔、探针错误源），发票文本、
名称、税号、金额、税率与异常原文不进 IPC 本地
回填，正则抽取、Decimal 分转换、float 解析与
算术比较留 Python 数据面。信封为 global_legacy
（本函数无自有 Space；生产调用方
gateway/office_api 已做 Space 读门）。核心不可用
上抛 fail-closed，绝不本地编造判定。

怪癖保：名称匹配后 strip 为空仍留空字符串（非
None）且不截断；名称非空且含「纳税人识别号」
才截断、截断为空变 None；税号格式警告先于税率
解析警告，一致性警告按价税后税率序，发票号码
缺失警告最后；needs_review 恒 True、auto_booked
恒 False。收窄登记：evil 真值/str 钩子留 Python
探针按旧序执行并以捕获异常回抛，不超出探针复现。
"""
from __future__ import annotations

import re
from typing import Any

from src.common.invoice_value import (
    invoice_id_or_none, invoice_money_cents_or_none,
    invoice_name_or_none, invoice_rate_text_or_none,
    invoice_single_value_or_none, normalize_invoice_text)

from . import OfficeError

# invoice-check-c: "1 000.00"/"1_000.00" captured only "1"
# (100 cents presented for 1000 yuan) and "100.00%" rode as
# money; grouping/percent continuations refuse the capture.
# invoice-check-d: exponent/hex/letter/slash/operator/range/
# trailing-minus/per-mille continuations likewise truncated
# ("1e3" presented 100 cents, "100.00-" presented positive);
# a bare currency code suffix (CNY/RMB/USD) keeps.
_MONEY = (r"[¥￥]?\s*([\d,]+\.\d{1,2}|[\d,]+)"
          r"(?![\d._%‰/+\-−–—~*=:;|]"
          r"|(?!(?:CNY|RMB|USD)(?![A-Za-z0-9/]))[A-Za-z]"
          r"|[ _]\d{3}(?:[ _]\d{3})*(?:\.\d|$)"
          r"|元(?=[0-9角分])|[角分](?=$|[\s，。；;、）)])"
          # invoice-check-f: variant-separator / spaced-dot
          # cents truncated ("100•50"/"100 .50"/"100 50"
          # presented 100 yuan), and a foreign-currency
          # Chinese suffix rode as CNY ("100.00美元").
          r"|[•·⁄。](?=\d)|\s+\.\d|\s+\d{1,2}(?=$|[\s，。；;、）)])"
          r"|\s*(?:美元|欧元|港币|港元|英镑|日元|韩元|新台币"
          r"|台币|澳元|加元|瑞郎|卢布|泰铢|新加坡元|新西兰元)"
          r"|&(?:#\d+|#x[0-9A-Fa-f]+|\w+);)")
# invoice-check-d: dash/dot/letter continuations truncated
# code/number/tax-id tokens to a presented shorter id.
# invoice-check-f: variant dash/separator continuations
# ("12345678‐90"/"12345678•90") likewise truncated.
_ID_TAIL = (r"(?![0-9A-Za-z‰]"
            r"|[.\-_/ :‐‑‒–—−•·⁄。](?=[0-9A-Za-z])"
            r"|&(?:#\d+|#x[0-9A-Fa-f]+|\w+);)")
_PATTERNS = {
    "invoice_code": r"发票代码[:：\s]*([0-9A-Za-z]{10,12})" + _ID_TAIL,
    "invoice_number": r"发票号码[:：\s]*([0-9]{8,20})" + _ID_TAIL,
    "buyer_name": r"购买方(?:名称)?[:：\s]*([^\n\r]{2,200})",
    "seller_name": r"销售方(?:名称)?[:：\s]*([^\n\r]{2,200})",
    "buyer_tax_id": r"购买方纳税人识别号[:：\s]*([0-9A-Za-z]{15,20})" + _ID_TAIL,
    "seller_tax_id": r"销售方纳税人识别号[:：\s]*([0-9A-Za-z]{15,20})" + _ID_TAIL,
}
_MONEY_PATTERNS = {
    "subtotal_cents": r"(?:金额[（(]不含税[）)]|不含税金额|金额)[:：\s]*" + _MONEY,
    "tax_cents": r"税额[:：\s]*" + _MONEY,
    "total_cents": r"价税合计(?:[（(]小写[）)])?[:：\s]*" + _MONEY,
}
_TAX_ID = re.compile(r"^[0-9A-Z]{15,20}$")
_WARNING_TEXT = {
    "buyer_tax_id_format": "buyer_tax_id 格式可疑，请人工核对",
    "seller_tax_id_format": "seller_tax_id 格式可疑，请人工核对",
    "rate_parse": "税率解析可疑，请人工核对",
    "total_mismatch": "价税合计与不含税金额+税额不一致，请人工核对",
    "rate_mismatch": "税额与不含税金额×税率不一致，请人工核对",
    "invoice_number_missing": "未识别到发票号码，请人工核对",
}


def _cents(raw: str):
    return invoice_money_cents_or_none(raw)


def parse_invoice_fields(text) -> dict:
    from src.dual_engine.invoice_fields_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    facts: dict[str, Any] = {
        "phase": "parse", "stop": None, "error_source": None,
        "raw_nonempty": False, "fields": [], "tax_ids": [],
        "money": [], "rate": {"matched": False, "parse_ok": False},
        "all_money_present": False, "total_mismatch": False,
        "rate_check_applicable": False, "rate_mismatch": False,
        "invoice_number_present": False,
    }
    errors: dict[str, BaseException] = {}
    values: dict[str, Any] = {}
    truncated: dict[str, Any] = {}
    cents: dict[str, Any] = {}
    rate_value = None
    try:
        raw = normalize_invoice_text(str(text or "")).strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        raw = ""
        facts["stop"] = "error"
        facts["error_source"] = "text_probe"
        errors["text_probe"] = exc
    if facts["stop"] is None:
        facts["raw_nonempty"] = bool(raw)
        if not raw:
            facts["stop"] = "refuse_empty"
    if facts["stop"] is None:
        for key, pattern in _PATTERNS.items():
            match = re.search(pattern, raw)
            value = match.group(1).strip() if match else None
            if value and key in ("invoice_code", "buyer_tax_id",
                                 "seller_tax_id"):
                value = value.upper()
            if value and key in ("buyer_name", "seller_name") \
                    and "纳税人识别号" not in value:
                # Shadow/reserved/secret/overlong names refuse
                # (invoice-check-c); the marker-truncation
                # quirk below keeps its established path.
                value = invoice_name_or_none(value)
            # invoice-check-e: a repeated label with a
            # different judged value (shadow first total/
            # number/name) refuses the field instead of
            # silently presenting the first; an exact
            # repeat keeps. All-zero ids are placeholders.
            if key in ("invoice_code", "invoice_number",
                       "buyer_tax_id", "seller_tax_id"):
                judged = [invoice_id_or_none(
                    m.group(1).strip().upper())
                    for m in re.finditer(pattern, raw)]
                value = invoice_single_value_or_none(judged)
            elif key in ("buyer_name", "seller_name"):
                judged = [invoice_name_or_none(
                    m.group(1).strip())
                    for m in re.finditer(pattern, raw)
                    if "纳税人识别号" not in m.group(1)]
                if len({v for v in judged if v}) > 1:
                    value = None
            values[key] = value
            contains = bool(
                value and "纳税人识别号" in value)
            cut = (value.split("纳税人识别号")[0].strip()
                   if contains else None)
            if cut and key in ("buyer_name", "seller_name"):
                cut = invoice_name_or_none(cut)
            truncated[key] = cut or None
            facts["fields"].append({
                "matched": match is not None,
                "value_nonempty": bool(value),
                "contains_marker": contains,
                "cut_nonempty": bool(cut),
            })
        for key in ("buyer_tax_id", "seller_tax_id"):
            value = values[key]
            facts["tax_ids"].append({
                "present": bool(value),
                "format_ok": bool(
                    value and _TAX_ID.match(value)),
            })
        for key, pattern in _MONEY_PATTERNS.items():
            match = re.search(pattern, raw)
            cents[key] = invoice_single_value_or_none(
                [_cents(m.group(1))
                 for m in re.finditer(pattern, raw)])
            facts["money"].append({
                "matched": match is not None,
                "cents_present": cents[key] is not None,
            })
        # invoice-check-d: "13%-17%"/"13%%" presented 13;
        # canonical rate text judges in the authority.
        rates = re.findall(
            r"税率[:：\s]*([\d.]+)\s*%(?![%\dA-Za-z\-−~])", raw)
        facts["rate"]["matched"] = bool(rates)
        if rates:
            rate_value = invoice_single_value_or_none(
                [invoice_rate_text_or_none(r) for r in rates])
            if rate_value is not None:
                facts["rate"]["parse_ok"] = True
        subtotal = cents["subtotal_cents"]
        tax = cents["tax_cents"]
        total = cents["total_cents"]
        facts["all_money_present"] = None not in (
            subtotal, tax, total)
        if facts["all_money_present"]:
            facts["total_mismatch"] = subtotal + tax != total
        facts["rate_check_applicable"] = (
            subtotal is not None and tax is not None
            and rate_value is not None)
        if facts["rate_check_applicable"]:
            try:
                expected = round(subtotal * rate_value / 100)
                facts["rate_mismatch"] = abs(expected - tax) > 1
            except BaseException as exc:  # noqa: BLE001 - TS selects
                facts["stop"] = "error"
                facts["error_source"] = "rate_round_probe"
                errors["rate_round_probe"] = exc
        facts["invoice_number_present"] = (
            values["invoice_number"] is not None)
    verdict = judge("invoice_fields", GLOBAL_SPACE, facts)
    action = verdict.get("action")
    if action == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"invoice fields probe {source} failed "
            "without a captured error")
    if action == "refuse_empty":
        raise OfficeError("发票文本为空（先经 src/ocr 识别再解析）")
    if action != "ok":
        raise TypeError(
            f"invoice fields verdict unexpected: {action!r}")
    out: dict[str, Any] = {}
    for key, disposition in zip(_PATTERNS, verdict["fields"], strict=True):
        if disposition == "value":
            out[key] = values[key]
        elif disposition == "cut":
            out[key] = truncated[key]
        else:
            out[key] = None
    for key, disposition in zip(_MONEY_PATTERNS, verdict["money"], strict=True):
        out[key] = cents[key] if disposition == "value" else None
    out["tax_rate_percent"] = (
        rate_value if verdict["rate"] == "value" else None)
    out["warnings"] = [
        _WARNING_TEXT[code] for code in verdict["warnings"]]
    out["needs_review"] = verdict["needs_review"]
    out["auto_booked"] = verdict["auto_booked"]
    return out
