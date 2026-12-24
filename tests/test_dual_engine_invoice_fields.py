"""Invoice-fields judgement sole authority is the TS
core (dual271 A): src/office/invoice_fields.py
judges through
sidecar/src/invoice-fields-judgement.ts via the
resident test transport injected in conftest; only
typed facts cross IPC (invoice text, names, tax ids
and amounts stay local) and a core outage fails
closed."""
from __future__ import annotations

import pytest

import src.dual_engine.invoice_fields_judgement as contract
from src.office import OfficeError
from src.office.invoice_fields import parse_invoice_fields

INVOICE = """电子发票
发票代码：044001900111
发票号码：12345678
购买方名称：鎏灏国际贸易有限公司
购买方纳税人识别号：91440300MA5XXXXXX1
销售方名称：深圳某科技有限公司
销售方纳税人识别号：91440300MA5YYYYYY2
金额（不含税）：¥1,000.00
税率：6%
税额：¥60.00
价税合计：¥1,060.00
"""


def test_full_invoice_no_warnings():
    out = parse_invoice_fields(INVOICE)
    assert out["invoice_code"] == "044001900111"
    assert out["invoice_number"] == "12345678"
    assert out["buyer_name"] == "鎏灏国际贸易有限公司"
    assert out["subtotal_cents"] == 100000
    assert out["tax_cents"] == 6000
    assert out["total_cents"] == 106000
    assert out["tax_rate_percent"] == 6.0
    assert out["warnings"] == []
    assert out["needs_review"] is True
    assert out["auto_booked"] is False


def test_mismatch_and_missing_number_warn_in_order():
    out = parse_invoice_fields(
        "金额：100.00 税额：10.00 价税合计：999.00")
    assert out["warnings"] == [
        "价税合计与不含税金额+税额不一致，请人工核对",
        "未识别到发票号码，请人工核对",
    ]
    assert out["total_cents"] == 99900


def test_name_truncation_and_tax_id_gate():
    out = parse_invoice_fields(
        "购买方名称：甲公司纳税人识别号 91440300MA5XXXXXX1\n"
        "发票号码：12345678")
    assert out["buyer_name"] == "甲公司"
    assert out["buyer_tax_id"] is None
    assert out["warnings"] == []


def test_empty_and_bad_rate_refused_or_warned():
    with pytest.raises(OfficeError, match="发票文本为空"):
        parse_invoice_fields("   ")
    with pytest.raises(OfficeError, match="发票文本为空"):
        parse_invoice_fields(None)
    out = parse_invoice_fields("发票号码：12345678 税率：1.2.3%")
    assert out["tax_rate_percent"] is None
    assert out["warnings"] == ["税率解析可疑，请人工核对"]


def test_contract_and_fail_closed(monkeypatch):
    assert frozenset({"invoice_fields"}) == contract.METHODS
    req = contract.build_request(
        "invoice_fields", contract.GLOBAL_SPACE, {})
    assert req["method"] == "invoice_fields"
    with pytest.raises(contract.InvoiceFieldsContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})

    def down(_request):
        raise RuntimeError("core down")

    client = contract.InvoiceFieldsClient(down)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_invoice_fields(INVOICE)
