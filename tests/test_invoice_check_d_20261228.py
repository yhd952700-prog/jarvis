"""Invoice check D guards: continuation truncation, label injection,
truncation boundary, unbounded money text, rate spelling."""
import re

from src.common.invoice_value import (
    invoice_money_cents_or_none, invoice_name_or_none,
    invoice_rate_text_or_none, normalize_invoice_text)
from src.office.invoice_fields import _MONEY_PATTERNS, _PATTERNS

_RATE = re.compile(r"税率[:：\s]*([\d.]+)\s*%(?![%\dA-Za-z\-−~])")


def _money(text):
    m = re.search(_MONEY_PATTERNS["tax_cents"],
                  normalize_invoice_text(text))
    return invoice_money_cents_or_none(m.group(1)) if m else None


def _field(key, text):
    m = re.search(_PATTERNS[key], normalize_invoice_text(text))
    return m.group(1) if m else None


def test_money_continuation_not_truncated():
    for text in ("税额：1e3", "税额：0x100", "税额：100abc",
                 "税额：100/2", "税额：100.00-", "税额：100.00‰",
                 "税额：100.00~200", "税额：100.00-200.00",
                 "税额：100.00+50", "税额：100²", "税额：100.00:1"):
        assert _money(text) is None, text
    assert _money("税额：100.00元") == 10000
    assert _money("税额：100.00CNY") == 10000
    assert _money("税额：1,000.00") == 100000


def test_id_continuation_not_truncated():
    assert _field("invoice_number", "发票号码：12345678.9") is None
    assert _field("invoice_number", "发票号码：12345678-9") is None
    assert _field("invoice_number", "发票号码：12345678a") is None
    assert _field("invoice_code", "发票代码：1234567890-1") is None
    assert _field("buyer_tax_id",
                  "购买方纳税人识别号：123456789012345.6") is None
    assert _field("invoice_number", "发票号码：12345678") == "12345678"
    assert _field("invoice_number", "发票号码：12345678。") == "12345678"


def test_name_field_label_injection_refused():
    assert invoice_name_or_none("甲公司 税额:100") is None
    assert invoice_name_or_none("甲公司 发票号码:12345678") is None
    assert invoice_name_or_none("甲公司 价税合计:100") is None
    assert invoice_name_or_none("甲公司‰") is None
    assert invoice_name_or_none("甲税率咨询有限公司") == "甲税率咨询有限公司"
    assert invoice_name_or_none("鎏灏国际贸易有限公司") == "鎏灏国际贸易有限公司"


def test_truncation_boundary_not_presented():
    text = "x" * 19992 + "税额：123456.78"
    assert _money(text) is None
    text = "x" * 19995 + "税额：123456.78"
    assert _money(text) is None
    assert _money("税额：123456.78") == 12345678


def test_money_text_bounded_and_rate_spelling():
    assert invoice_money_cents_or_none("9" * 100000) is None
    assert invoice_rate_text_or_none("13") == 13.0
    assert invoice_rate_text_or_none("13.5") == 13.5
    assert invoice_rate_text_or_none("013") is None
    assert invoice_rate_text_or_none(".13") is None
    assert invoice_rate_text_or_none("13.5.5") is None
    assert invoice_rate_text_or_none("9" * 400) is None
    m = _RATE.search(normalize_invoice_text("税率：13%-17%"))
    assert m is None
    m = _RATE.search(normalize_invoice_text("税率：13%%"))
    assert m is None
