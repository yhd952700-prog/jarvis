"""名片扫描薄切片（B06）：只解析 OCR 已得文本为结构化字段并导出
vCard 3.0，不假 OCR（OCR 唯一权威 src/ocr RapidOCR Apache-2.0，
与发票共用一套）、不写第二联系人库（saved 恒 False，入库归
客户账权威由调用方决定）。字段为确定性候选，needs_review 恒 True。
"""
from __future__ import annotations

import re

from . import OfficeError

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:\+?\d[\d\s-]{6,}\d)")
_URL = re.compile(r"https?://[^\s]+|www\.[^\s]+")
_ORG_HINTS = ("有限公司", "公司", "集团", "Ltd", "Inc", "LLC", "GmbH")
_TITLE_HINTS = ("经理", "总监", "CEO", "CTO", "创始人", "董事长", "主管",
                "工程师", "顾问", "代表", "Manager", "Director")
_LABELS = {"name": ("姓名",), "org": ("公司", "单位"), "title": ("职位", "职务"),
           "address": ("地址",)}


def parse_business_card_text(text) -> dict:
    raw = str(text or "").strip()
    if not raw:
        raise OfficeError("名片文本为空（先经 src/ocr 识别再解析）")
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    card = {"name": None, "org": None, "title": None, "address": None,
            "phones": [], "emails": [], "website": None}
    for line in lines:
        for field, labels in _LABELS.items():
            for label in labels:
                if line.startswith(label) and ("：" in line or ":" in line):
                    card[field] = line.split("：", 1)[-1].split(":", 1)[-1].strip()
        card["emails"] += [e for e in _EMAIL.findall(line)
                           if e not in card["emails"]]
        if card["website"] is None:
            match = _URL.search(line)
            if match:
                card["website"] = match.group(0)
        for phone in _PHONE.findall(line):
            digits = re.sub(r"\D", "", phone)
            if 7 <= len(digits) <= 15 and phone.strip() not in card["phones"]:
                # 排除纯年份/编号式短串：须含分隔或为 11 位手机号形
                if len(digits) >= 11 or " " in phone or "-" in phone or "+" in phone:
                    card["phones"].append(phone.strip())
    for line in lines:
        if card["org"] is None and any(h in line for h in _ORG_HINTS) \
                and "：" not in line and ":" not in line:
            card["org"] = line
        elif card["title"] is None and any(h in line for h in _TITLE_HINTS) \
                and len(line) <= 20 and not _EMAIL.search(line):
            card["title"] = line
    if card["name"] is None:
        for line in lines:
            if (len(line) <= 12 and not any(ch.isdigit() for ch in line)
                    and "@" not in line and "：" not in line and ":" not in line
                    and line not in (card["org"], card["title"])):
                card["name"] = line
                break
    warnings = []
    if card["name"] is None:
        warnings.append("未识别到姓名，请人工核对")
    if not card["phones"] and not card["emails"]:
        warnings.append("未识别到电话/邮箱，请人工核对")
    card["warnings"] = warnings
    card["needs_review"] = True
    card["saved"] = False
    card["source"] = "ocr_text"
    return card


def _escape(value) -> str:
    return (str(value).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def to_vcard(card) -> str:
    name = str((card or {}).get("name") or "").strip()
    if not name:
        raise OfficeError("vCard 必须有姓名（FN）")
    rows = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{_escape(name)}"]
    if card.get("org"):
        rows.append(f"ORG:{_escape(card['org'])}")
    if card.get("title"):
        rows.append(f"TITLE:{_escape(card['title'])}")
    rows += [f"TEL;TYPE=CELL:{_escape(p)}" for p in card.get("phones") or []]
    rows += [f"EMAIL:{_escape(e)}" for e in card.get("emails") or []]
    if card.get("website"):
        rows.append(f"URL:{_escape(card['website'])}")
    if card.get("address"):
        rows.append(f"ADR:;;{_escape(card['address'])};;;;")
    rows.append("END:VCARD")
    return "\r\n".join(rows) + "\r\n"


def parse_vcard(text) -> dict:
    raw = str(text or "")
    if "BEGIN:VCARD" not in raw or "END:VCARD" not in raw:
        raise OfficeError("不是 vCard 文本")
    card = {"name": None, "org": None, "title": None, "address": None,
            "phones": [], "emails": [], "website": None}
    for line in raw.replace("\r\n", "\n").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.split(";")[0].upper()
        value = value.replace("\\;", ";").replace("\\,", ",") \
                     .replace("\\n", "\n").replace("\\\\", "\\").strip()
        if key == "FN":
            card["name"] = value
        elif key == "ORG":
            card["org"] = value
        elif key == "TITLE":
            card["title"] = value
        elif key == "TEL":
            card["phones"].append(value)
        elif key == "EMAIL":
            card["emails"].append(value)
        elif key == "URL":
            card["website"] = value
        elif key == "ADR":
            parts = [p for p in value.split(";") if p]
            card["address"] = " ".join(parts) or None
    if not card["name"]:
        raise OfficeError("vCard 缺 FN 姓名")
    card["needs_review"] = True
    card["saved"] = False
    return card
