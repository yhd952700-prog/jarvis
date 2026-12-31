"""Invoice check C guards: separator truncation, name shadow, rate crash."""
import re

from src.common.invoice_value import (
    invoice_money_cents_or_none, invoice_name_or_none,
    invoice_rate_or_none, normalize_invoice_text)
from src.office.invoice_fields import _MONEY_PATTERNS, _PATTERNS


def _money(text):
    m = re.search(_MONEY_PATTERNS["total_cents"],
                  normalize_invoice_text(text))
    return invoice_money_cents_or_none(m.group(1)) if m else None


def test_separator_grouping_not_truncated():
    assert _money("价税合计：1 000.00") is None
    assert _money("价税合计：1_000.00") is None
    assert _money("价税合计：100.00%") is None
    assert _money("价税合计：1,000.00") == 100000
    assert _money("价税合计：100.00 2026年") == 10000


def test_money_canonical_spelling():
    assert invoice_money_cents_or_none("000100.00") is None
    assert invoice_money_cents_or_none("00.50") is None
    assert invoice_money_cents_or_none("0.50") == 50
    assert invoice_money_cents_or_none("0") == 0


def test_name_shadow_refused():
    assert invoice_name_or_none("鎏灏国际贸易有限公司") == "鎏灏国际贸易有限公司"
    assert invoice_name_or_none("null") is None
    assert invoice_name_or_none("agent:alice") is None
    assert invoice_name_or_none("alice\u20d0") is None
    assert invoice_name_or_none("\ue000公司") is None
    assert invoice_name_or_none("sk-" + "A" * 24) is None
    assert invoice_name_or_none("公" * 61) is None
    raw = normalize_invoice_text("购买方名称：" + "公" * 70)
    m = re.search(_PATTERNS["buyer_name"], raw)
    assert invoice_name_or_none(m.group(1).strip()) is None


def test_rate_giant_int_no_crash():
    assert invoice_rate_or_none(10 ** 400) is None
    assert invoice_rate_or_none(True) is None
    assert invoice_rate_or_none(13) == 13.0
