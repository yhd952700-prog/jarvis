"""Invoice check F guards: foreign-currency suffix riding
as CNY, variant-separator money/id truncation, labelled
PII riding buyer/seller name."""
import re

from src.common.invoice_value import (
    invoice_money_cents_or_none, invoice_name_or_none,
    normalize_invoice_text)
from src.office.invoice_fields import _MONEY_PATTERNS, _PATTERNS


def _money(text):
    m = re.search(_MONEY_PATTERNS["total_cents"],
                  normalize_invoice_text(text))
    return invoice_money_cents_or_none(m.group(1)) if m else None


def _field(key, text):
    m = re.search(_PATTERNS[key], normalize_invoice_text(text))
    return m.group(1) if m else None


def test_foreign_currency_suffix_not_cny():
    for cur in ("美元", "欧元", "港币", "港元", "英镑", "日元",
                "韩元", "台币", "新台币", "澳元", "加元",
                "新加坡元", "新西兰元"):
        assert _money(f"价税合计：100.00{cur}") is None, cur
    assert _money("价税合计：100.00人民币") == 10000
    assert _money("价税合计：100.00元") == 10000
    assert _money("价税合计：¥100.00") == 10000
    assert _money("价税合计：100.00CNY") == 10000


def test_variant_separator_money_not_truncated():
    assert _money("价税合计：100•50") is None
    assert _money("价税合计：100·50") is None
    assert _money("价税合计：100⁄50") is None
    assert _money("价税合计：100。50") is None
    assert _money("价税合计：100 .50") is None
    assert _money("价税合计：100 50") is None
    assert _money("价税合计：100.50") == 10050
    assert _money("价税合计：100。购买方：甲公司") == 10000


def test_variant_separator_id_not_truncated():
    for sep in ("‐", "–", "—", "−", "•", "·", "⁄", "。"):
        assert _field("invoice_number",
                      f"发票号码：12345678{sep}90") is None, sep
    assert _field("invoice_number", "发票号码：12345678") == "12345678"
    assert _field("invoice_number",
                  "发票号码：12345678，购买方：甲公司") == "12345678"


def test_name_labelled_pii_not_riding():
    assert invoice_name_or_none(
        "甲公司 身份证号-110101199001011234") is None
    assert invoice_name_or_none("甲公司 magic_link-abc123xyz") is None
    assert invoice_name_or_none(
        "甲公司 bank_account-6222021234567890") is None
    assert invoice_name_or_none("甲公司 pin code 1234") is None
    assert invoice_name_or_none("甲公司 credit-score-750") is None
    assert invoice_name_or_none("甲公司 信用分 750") is None
    assert invoice_name_or_none("甲公司 passw0rd") is None
    assert invoice_name_or_none("鎏灏国际贸易有限公司") == "鎏灏国际贸易有限公司"
    assert invoice_name_or_none("甲地址咨询有限公司") == "甲地址咨询有限公司"
