"""Invoice check E guards: id/money continuation tails,
duplicate-label conflict, all-zero placeholder ids,
name second-field riding."""
import re

from src.common.invoice_value import (
    invoice_id_or_none, invoice_money_cents_or_none,
    invoice_name_or_none, invoice_single_value_or_none,
    normalize_invoice_text)
from src.office.invoice_fields import _MONEY_PATTERNS, _PATTERNS


def _money(text):
    m = re.search(_MONEY_PATTERNS["total_cents"],
                  normalize_invoice_text(text))
    return invoice_money_cents_or_none(m.group(1)) if m else None


def _field(key, text):
    m = re.search(_PATTERNS[key], normalize_invoice_text(text))
    return m.group(1) if m else None


def test_id_continuation_tails_not_truncated():
    assert _field("invoice_number", "发票号码：12345678_90") is None
    assert _field("invoice_number", "发票号码：12345678/90") is None
    assert _field("invoice_number", "发票号码：12345678&#57;0") is None
    assert _field("invoice_code", "发票代码：1234567890:12") is None
    assert _field("buyer_tax_id",
                  "购买方纳税人识别号：91310000MA1K12345_XYZ") is None
    assert _field("invoice_number", "发票号码：12345678") == "12345678"
    assert _field("invoice_number", "发票号码：12345678，购买方：甲公司") \
        == "12345678"


def test_money_continuation_tails_not_truncated():
    assert _money("价税合计：100元5角") is None
    assert _money("价税合计：5角") is None
    assert _money("价税合计：100.00USD/EUR") is None
    assert _money("价税合计：100.00CNY2") is None
    assert _money("价税合计：100.00&#37;") is None
    assert _money("价税合计：100.00元") == 10000
    assert _money("价税合计：100元整") == 10000
    assert _money("价税合计：100.00CNY") == 10000
    assert _money("价税合计：100.00") == 10000


def test_duplicate_conflict_and_placeholder():
    assert invoice_single_value_or_none([99900, 11300]) is None
    assert invoice_single_value_or_none([11300, 11300]) == 11300
    assert invoice_single_value_or_none([None, 11300]) == 11300
    assert invoice_single_value_or_none([None, None]) is None
    assert invoice_single_value_or_none(["11111111", "22222222"]) is None
    assert invoice_id_or_none("00000000") is None
    assert invoice_id_or_none("000000000000000") is None
    assert invoice_id_or_none("12345678") == "12345678"
    assert invoice_id_or_none("91440300MA5XXXXXX1") == "91440300MA5XXXXXX1"


def test_name_second_field_not_riding():
    assert invoice_name_or_none("甲公司 地址：上海市") is None
    assert invoice_name_or_none("甲公司 电话：13800000000") is None
    assert invoice_name_or_none("甲公司 税额100") is None
    assert invoice_name_or_none("甲公司;乙公司") is None
    assert invoice_name_or_none("甲公司|乙公司") is None
    assert invoice_name_or_none("甲�乙公司") is None
    assert invoice_name_or_none("甲地址咨询有限公司") == "甲地址咨询有限公司"
    assert invoice_name_or_none("鎏灏国际贸易有限公司") == "鎏灏国际贸易有限公司"
