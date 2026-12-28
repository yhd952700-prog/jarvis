"""Invoice check B guards: extraction data-plane shapes."""
import re

from src.common.invoice_value import (
    invoice_money_cents_or_none, invoice_rate_or_none,
    normalize_invoice_text)
from src.office.invoice_fields import _MONEY_PATTERNS, _PATTERNS


def test_money_garbage_commas_and_huge_rejected():
    assert invoice_money_cents_or_none("1,2,3.45") is None
    assert invoice_money_cents_or_none("1,234.56") == 123456
    assert invoice_money_cents_or_none("9" * 40 + ".00") is None
    assert invoice_money_cents_or_none("100.999") is None


def test_fullwidth_and_filler_normalized():
    raw = normalize_invoice_text(
        "发票号码：１２３４５６７８ 价税合计：１００．９９ "
        "购买方名称：\u200b\u202e公司 税率：１３％")
    assert re.search(_PATTERNS["invoice_number"], raw).group(1) == "12345678"
    m = re.search(_MONEY_PATTERNS["total_cents"], raw)
    assert invoice_money_cents_or_none(m.group(1)) == 10099
    assert "\u200b" not in raw and "\u202e" not in raw


def test_long_ids_not_truncated():
    raw = "发票号码：123456789012345678901 发票代码：1234567890123"
    assert re.search(_PATTERNS["invoice_number"], raw) is None
    assert re.search(_PATTERNS["invoice_code"], raw) is None


def test_decimal_truncation_not_captured():
    assert re.search(_MONEY_PATTERNS["total_cents"],
                     "价税合计：100.999") is None


def test_rate_range():
    assert invoice_rate_or_none(13.0) == 13.0
    assert invoice_rate_or_none(999.0) is None
    assert invoice_rate_or_none(float("inf")) is None
