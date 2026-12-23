"""发票标注字段解析（B05）：只解析 OCR 已得文本的标注字段
（发票代码/号码、购销方与税号、不含税金额/税率/税额/价税合计）
并做价税一致性校验。OCR 唯一权威 src/ocr（RapidOCR Apache-2.0），
金额候选选取唯一权威 src/calendar_ledger/ledger.parse_invoice_text
（TS 判定），本模块不重判、不假 OCR、不自动入账（auto_booked 恒
False，金额/税号须人工确认）。PaddleOCR Apache-2.0/invoice2data MIT
为 POC 候选，本轮零新依赖不引入；云 OCR 数据出境+花费 H 待批准。
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from . import OfficeError

_MONEY = r"[¥￥]?\s*([\d,]+\.\d{1,2}|[\d,]+)"
_PATTERNS = {
    "invoice_code": r"发票代码[:：\s]*([0-9A-Z]{10,12})",
    "invoice_number": r"发票号码[:：\s]*([0-9]{8,20})",
    "buyer_name": r"购买方(?:名称)?[:：\s]*([^\n\r]{2,60})",
    "seller_name": r"销售方(?:名称)?[:：\s]*([^\n\r]{2,60})",
    "buyer_tax_id": r"购买方纳税人识别号[:：\s]*([0-9A-Z]{15,20})",
    "seller_tax_id": r"销售方纳税人识别号[:：\s]*([0-9A-Z]{15,20})",
}
_MONEY_PATTERNS = {
    "subtotal_cents": r"(?:金额（不含税）|不含税金额|金额)[:：\s]*" + _MONEY,
    "tax_cents": r"税额[:：\s]*" + _MONEY,
    "total_cents": r"价税合计(?:（小写）)?[:：\s]*" + _MONEY,
}
_TAX_ID = re.compile(r"^[0-9A-Z]{15,20}$")


def _cents(raw: str):
    try:
        value = Decimal(raw.replace(",", ""))
    except InvalidOperation:
        return None
    if value < 0:
        return None
    return int((value * 100).to_integral_value())


def parse_invoice_fields(text) -> dict:
    raw = str(text or "").strip()
    if not raw:
        raise OfficeError("发票文本为空（先经 src/ocr 识别再解析）")
    out = dict.fromkeys(list(_PATTERNS) + list(_MONEY_PATTERNS))
    out["tax_rate_percent"] = None
    warnings = []
    for key, pattern in _PATTERNS.items():
        match = re.search(pattern, raw)
        if match:
            out[key] = match.group(1).strip()
    # 购销方名称行可能误吞税号行尾巴：名称含「纳税人识别号」则截断
    for key in ("buyer_name", "seller_name"):
        if out[key] and "纳税人识别号" in out[key]:
            out[key] = out[key].split("纳税人识别号")[0].strip() or None
    for key in ("buyer_tax_id", "seller_tax_id"):
        if out[key] and not _TAX_ID.match(out[key]):
            warnings.append(f"{key} 格式可疑，请人工核对")
    for key, pattern in _MONEY_PATTERNS.items():
        match = re.search(pattern, raw)
        if match:
            out[key] = _cents(match.group(1))
    rate = re.search(r"税率[:：\s]*([\d.]+)\s*%", raw)
    if rate:
        try:
            out["tax_rate_percent"] = float(rate.group(1))
        except ValueError:
            warnings.append("税率解析可疑，请人工核对")
    subtotal, tax, total = (out["subtotal_cents"], out["tax_cents"],
                            out["total_cents"])
    if None not in (subtotal, tax, total) and subtotal + tax != total:
        warnings.append("价税合计与不含税金额+税额不一致，请人工核对")
    if (subtotal is not None and tax is not None
            and out["tax_rate_percent"] is not None):
        expected = round(subtotal * out["tax_rate_percent"] / 100)
        if abs(expected - tax) > 1:
            warnings.append("税额与不含税金额×税率不一致，请人工核对")
    if out["invoice_number"] is None:
        warnings.append("未识别到发票号码，请人工核对")
    out["warnings"] = warnings
    out["needs_review"] = True
    out["auto_booked"] = False
    return out
