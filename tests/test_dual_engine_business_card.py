"""Dual-engine 234A: business card judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.business_card_judgement import build_request
from src.office import OfficeError
from src.office.business_card import (
    parse_business_card_text,
    parse_vcard,
    to_vcard,
)

CARD = """张三
深圳某科技有限公司
销售经理
手机：138 0013 8000
邮箱：zhangsan@example.com
网址：https://example.com
地址：深圳市南山区科技园路1号
"""


def test_contract_shape():
    request = build_request("business_card", "global_legacy",
                            {"phase": "parse_text"})
    assert request["method"] == "business_card"
    assert request["space_id"] == "global_legacy"


def test_parse_fields_and_warnings():
    card = parse_business_card_text(CARD)
    assert card["name"] == "张三"
    assert card["org"] == "深圳某科技有限公司"
    assert card["title"] == "销售经理"
    assert card["address"] == "深圳市南山区科技园路1号"
    assert card["emails"] == ["zhangsan@example.com"]
    assert card["phones"] == ["138 0013 8000"]
    assert card["website"] == "https://example.com"
    assert card["warnings"] == []
    assert card["needs_review"] is True
    assert card["saved"] is False
    assert card["source"] == "ocr_text"
    bare = parse_business_card_text("13800138000")
    assert bare["name"] is None
    assert bare["phones"] == ["13800138000"]
    assert bare["warnings"] == ["未识别到姓名，请人工核对"]


def test_gates_fail_closed():
    with pytest.raises(OfficeError, match="名片文本为空"):
        parse_business_card_text("  ")
    with pytest.raises(OfficeError, match="vCard 必须有姓名"):
        to_vcard({"name": " "})
    with pytest.raises(OfficeError, match="不是 vCard 文本"):
        parse_vcard("not a vcard")
    with pytest.raises(OfficeError, match="vCard 缺 FN"):
        parse_vcard("BEGIN:VCARD\r\nORG:Acme\r\nEND:VCARD\r\n")


def test_vcard_roundtrip_and_escaping():
    card = parse_business_card_text(CARD)
    vcf = to_vcard(card)
    assert vcf.startswith("BEGIN:VCARD\r\nVERSION:3.0\r\nFN:张三\r\n")
    assert vcf.endswith("END:VCARD\r\n")
    back = parse_vcard(vcf)
    assert back["name"] == "张三"
    assert back["org"] == card["org"]
    assert back["emails"] == card["emails"]
    assert back["phones"] == card["phones"]
    assert back["needs_review"] is True
    assert back["saved"] is False
    tricky = to_vcard({"name": "A;B,C\\D", "org": "X\nY"})
    assert "FN:A\\;B\\,C\\\\D\r\n" in tricky
    assert "ORG:X\\nY\r\n" in tricky
    assert parse_vcard(tricky)["name"] == "A;B,C\\D"


def test_vcard_mature_parser_forms():
    # vobject 真替换：行折叠 / vCard2.1 QP / 组前缀 / ADR 转义分号。
    folded = parse_vcard(
        "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Long Name Fo\r\n lded\r\n"
        "EMAIL:a@b.com\r\nEND:VCARD\r\n")
    assert folded["name"] == "Long Name Folded"
    qp = parse_vcard(
        "BEGIN:VCARD\r\nVERSION:2.1\r\n"
        "FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:"
        "=E5=BC=A0=E4=B8=89\r\nTEL;CELL:13800138000\r\nEND:VCARD\r\n")
    assert qp["name"] == "张三"
    assert qp["phones"] == ["13800138000"]
    grouped = parse_vcard(
        "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Bob\r\n"
        "item1.EMAIL;TYPE=INTERNET:bob@x.com\r\nEND:VCARD\r\n")
    assert grouped["emails"] == ["bob@x.com"]
    adr = parse_vcard(
        "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Bob\r\n"
        "ADR;TYPE=WORK:;;123 Main\\; Suite 4;Springfield;IL;62701;USA\r\n"
        "END:VCARD\r\n")
    assert "123 Main; Suite 4" in adr["address"]
    with pytest.raises(OfficeError, match="vCard 解析失败"):
        parse_vcard("BEGIN:VCARD\r\nFN\r\nEND:VCARD\r\n")
