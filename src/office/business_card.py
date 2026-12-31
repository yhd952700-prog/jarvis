"""名片扫描薄切片（B06）：只解析 OCR 已得文本为结构化字段并导出
vCard 3.0，不假 OCR（OCR 唯一权威 src/ocr RapidOCR Apache-2.0，
与发票共用一套）、不写第二联系人库（saved 恒 False，入库归
客户账权威由调用方决定）。字段为确定性候选，needs_review 恒 True。

判定唯一权威是 TS 核心 ``office.business_card``
（sidecar/src/business-card-judgement.ts，双引擎
234 批 A）：标签赋值/覆写、邮箱/电话去重与电话形态门、
首个网址、org/title/name 选取、warnings、vCard 行选取、
vCard 解析键映射与 FN 门全归 TS；本模块只按旧序探针并
提取 typed facts（在位/真值布尔、长度、数字位数、身份
索引），名片原文、姓名、电话、邮箱、网址、地址与 vCard
值不进 IPC、本地回填，正则提取/转义留 Python 探针；
vCard 解析探针唯一权威 vobject（Apache-2.0，2026-12-26
开源替换审计真替换手写 split/replace：行折叠/QP/组前缀/
ADR 结构）。无自有 Space，信封走 global_legacy。核心不可用
抛错 fail-closed，绝不编造判定。怪癖保：标签赋值跨行
覆写（空值也算已设）、邮箱去重按行前列表过滤（同行
重复保留）、电话去重按实时列表、org 选取须无冒号而
title 为 elif 支、vCard FN 空值仍不过 FN 门。
"""
from __future__ import annotations

import re
from typing import Any

from . import OfficeError

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:\+?\d[\d\s-]{6,}\d)")
_URL = re.compile(r"https?://[^\s]+|www\.[^\s]+")
_ORG_HINTS = ("有限公司", "公司", "集团", "Ltd", "Inc", "LLC", "GmbH")
_TITLE_HINTS = ("经理", "总监", "CEO", "CTO", "创始人", "董事长", "主管",
                "工程师", "顾问", "代表", "Manager", "Director")
_LABELS = {"name": ("姓名",), "org": ("公司", "单位"), "title": ("职位", "职务"),
           "address": ("地址",)}
_VCARD_KEYS = {"FN": 0, "ORG": 1, "TITLE": 2, "TEL": 3,
               "EMAIL": 4, "URL": 5, "ADR": 6}
_WARNINGS = {
    "name_missing": "未识别到姓名，请人工核对",
    "contact_missing": "未识别到电话/邮箱，请人工核对",
}


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.business_card_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    return judge("business_card", GLOBAL_SPACE, params)


class _Identities:
    """Exact-string identity indices; text stays local."""

    def __init__(self) -> None:
        self.texts: list[str] = []
        self._index: dict[str, int] = {}

    def of(self, text: str) -> int:
        index = self._index.get(text)
        if index is None:
            index = len(self.texts)
            self._index[text] = index
            self.texts.append(text)
        return index

    def refill(self, index: int) -> Any:
        return None if index == -1 else self.texts[index]


def parse_business_card_text(text) -> dict:
    # Probes staged in legacy order; TS decides.
    raw = text.strip() if type(text) is str else ""
    values = _Identities()
    emails = _Identities()
    phones = _Identities()
    websites = _Identities()
    line_facts: list[dict[str, Any]] = []
    if raw:
        lines = [line.strip() for line in raw.splitlines()
                 if line.strip()]
        website_found = False
        for line in lines:
            has_fullwidth = "：" in line
            has_colon = ":" in line
            label_facts = []
            for _field, labels in _LABELS.items():
                candidates = []
                for label in labels:
                    starts = line.startswith(label)
                    value_index = -1
                    if starts:
                        value = line.split("：", 1)[-1] \
                            .split(":", 1)[-1].strip()
                        value_index = values.of(value)
                    candidates.append({
                        "starts": starts,
                        "value_index": value_index,
                    })
                label_facts.append({"candidates": candidates})
            email_facts = [emails.of(found)
                           for found in _EMAIL.findall(line)]
            website_index = -1
            if not website_found:
                match = _URL.search(line)
                if match:
                    website_found = True
                    website_index = websites.of(match.group(0))
            phone_facts = []
            for phone in _PHONE.findall(line):
                digits = re.sub(r"\D", "", phone)
                phone_facts.append({
                    "digits_len": len(digits),
                    "has_space": " " in phone,
                    "has_hyphen": "-" in phone,
                    "has_plus": "+" in phone,
                    "index": phones.of(phone.strip()),
                })
            line_facts.append({
                "value_index": values.of(line),
                "len": len(line),
                "has_fullwidth_colon": has_fullwidth,
                "has_colon": has_colon,
                "has_digit": any(ch.isdigit() for ch in line),
                "has_at": "@" in line,
                "has_email": _EMAIL.search(line) is not None,
                "org_hint": any(h in line for h in _ORG_HINTS),
                "title_hint": any(h in line for h in _TITLE_HINTS),
                "labels": label_facts,
                "emails": email_facts,
                "website_index": website_index,
                "phones": phone_facts,
            })
    verdict = _judge({
        "phase": "parse_text",
        "raw_nonempty": bool(raw),
        "lines": line_facts,
    })
    if verdict.get("action") == "refuse_empty":
        raise OfficeError("名片文本为空（先经 src/ocr 识别再解析）")
    return {
        "name": values.refill(verdict["name"]),
        "org": values.refill(verdict["org"]),
        "title": values.refill(verdict["title"]),
        "address": values.refill(verdict["address"]),
        "phones": [phones.texts[i] for i in verdict["phones"]],
        "emails": [emails.texts[i] for i in verdict["emails"]],
        "website": websites.refill(verdict["website"]),
        "warnings": [_WARNINGS[code]
                     for code in verdict["warnings"]],
        "needs_review": True,
        "saved": False,
        "source": "ocr_text",
    }


def _escape(value) -> str:
    text = value if type(value) is str else ""
    return (text.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def to_vcard(card) -> str:
    # Probes staged in legacy order, stopping where
    # the old name gate would have raised; TS decides
    # the row plan, escaped text is refilled locally.
    if type(card) is not dict:
        card = {}
    _name = card.get("name")
    name = _name.strip() if type(_name) is str else ""
    facts: dict[str, Any] = {
        "phase": "to_vcard",
        "name_nonempty": bool(name),
        "org_present": None,
        "title_present": None,
        "phone_count": 0,
        "email_count": 0,
        "website_present": None,
        "address_present": None,
    }
    escaped: dict[str, Any] = {"fn": _escape(name) if name else None}
    if name:
        org_present = type(card.get("org")) is str and bool(card.get("org"))
        facts["org_present"] = org_present
        if org_present:
            escaped["org"] = _escape(card["org"])
        title_present = type(card.get("title")) is str and bool(card.get("title"))
        facts["title_present"] = title_present
        if title_present:
            escaped["title"] = _escape(card["title"])
        escaped["tel"] = [_escape(p)
                          for p in (card.get("phones") if type(card.get("phones")) is list else [])]
        facts["phone_count"] = len(escaped["tel"])
        escaped["email"] = [_escape(e)
                            for e in (card.get("emails") if type(card.get("emails")) is list else [])]
        facts["email_count"] = len(escaped["email"])
        website_present = type(card.get("website")) is str and bool(card.get("website"))
        facts["website_present"] = website_present
        if website_present:
            escaped["url"] = _escape(card["website"])
        address_present = type(card.get("address")) is str and bool(card.get("address"))
        facts["address_present"] = address_present
        if address_present:
            escaped["adr"] = _escape(card["address"])
    verdict = _judge(facts)
    if verdict.get("action") == "refuse_name":
        raise OfficeError("vCard 必须有姓名（FN）")
    rows: list[str] = []
    tel_at = 0
    email_at = 0
    for code in verdict["rows"]:
        if code == "begin":
            rows.append("BEGIN:VCARD")
        elif code == "version":
            rows.append("VERSION:3.0")
        elif code == "fn":
            rows.append(f"FN:{escaped['fn']}")
        elif code == "org":
            rows.append(f"ORG:{escaped['org']}")
        elif code == "title":
            rows.append(f"TITLE:{escaped['title']}")
        elif code == "tel":
            rows.append(f"TEL;TYPE=CELL:{escaped['tel'][tel_at]}")
            tel_at += 1
        elif code == "email":
            rows.append(f"EMAIL:{escaped['email'][email_at]}")
            email_at += 1
        elif code == "url":
            rows.append(f"URL:{escaped['url']}")
        elif code == "adr":
            rows.append(f"ADR:;;{escaped['adr']};;;;")
        elif code == "end":
            rows.append("END:VCARD")
    return "\r\n".join(rows) + "\r\n"


def _vcard_line_facts(raw: str, values: _Identities) -> list[dict[str, Any]]:
    """vobject（Apache-2.0）唯一 vCard 解析探针：行折叠、vCard 2.1
    quoted-printable/CHARSET、组前缀（item1.EMAIL）、转义与 ADR
    结构全归成熟库，删手写 split/replace 探针（四类真缺陷见
    JOURNAL-oss-replacement-audit-20261226）。缺库/解析失败
    fail-closed，绝不回落手写解析。判定仍归 TS 核心。"""
    try:
        import vobject
    except ImportError as exc:
        raise OfficeError("vCard 解析组件未安装") from exc
    try:
        card = vobject.readOne(raw)
    except Exception as exc:  # noqa: BLE001 - 畸形 vCard fail-closed
        raise OfficeError("vCard 解析失败") from exc
    facts: list[dict[str, Any]] = []
    for child in card.getChildren():
        key = str(child.name or "").upper()
        raw_value = child.value
        if key == "ADR":
            parts = [str(part).strip() for part in (
                getattr(raw_value, "box", ""),
                getattr(raw_value, "extended", ""),
                getattr(raw_value, "street", ""),
                getattr(raw_value, "city", ""),
                getattr(raw_value, "region", ""),
                getattr(raw_value, "code", ""),
                getattr(raw_value, "country", ""),
            ) if str(part).strip()]
            value = " ".join(parts)
        elif isinstance(raw_value, (list, tuple)):
            # ORG/N 等结构值：分量以 ; 连接（旧面未转义分号形态）。
            parts = [str(part).strip() for part in raw_value
                     if str(part).strip()]
            value = ";".join(parts)
        else:
            value = str(raw_value or "").strip()
            parts = [part for part in value.split(";") if part]
        facts.append({
            "has_colon": True,
            "key_code": _VCARD_KEYS.get(key, 7),
            "value_index": values.of(value),
            "value_nonempty": bool(value),
            "adr_part_count": len(parts),
            "adr_joined_index": values.of(" ".join(parts))
            if parts else -1,
        })
    return facts


def parse_vcard(text) -> dict:
    # Probes staged in legacy order; TS decides.
    raw = text if type(text) is str else ""
    has_begin = "BEGIN:VCARD" in raw
    has_end = "END:VCARD" in raw if has_begin else False
    values = _Identities()
    line_facts: list[dict[str, Any]] = []
    if has_begin and has_end:
        line_facts = _vcard_line_facts(raw, values)
    verdict = _judge({
        "phase": "parse_vcard",
        "has_begin": has_begin,
        "has_end": has_end,
        "lines": line_facts,
    })
    action = verdict.get("action")
    if action == "refuse_not_vcard":
        raise OfficeError("不是 vCard 文本")
    if action == "refuse_missing_fn":
        raise OfficeError("vCard 缺 FN 姓名")
    return {
        "name": values.refill(verdict["name"]),
        "org": values.refill(verdict["org"]),
        "title": values.refill(verdict["title"]),
        "address": values.refill(verdict["address"]),
        "phones": [values.texts[i] for i in verdict["phones"]],
        "emails": [values.texts[i] for i in verdict["emails"]],
        "website": values.refill(verdict["website"]),
        "needs_review": True,
        "saved": False,
    }
