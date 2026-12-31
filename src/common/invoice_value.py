"""Invoice extraction judgement (invoice check B 2026-12-28).

Single authority for the Python data-plane shapes of
labelled invoice fields: OCR text normalization
(fullwidth digits/punctuation read as one spelling,
bidi/zero-width filler never rides into buyer/seller
names), money cents (garbage comma grouping and
over-cap amounts rejected, never guessed), and tax
rate range.  Field acceptance/warnings stay with the
TS judgement core; this module only judges extracted
values so a truncated or shadow spelling cannot be
presented as a real invoice field.
"""
from __future__ import annotations

import math
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

MAX_INVOICE_TEXT_CHARS = 20000
MAX_INVOICE_CENTS = 10 ** 15
# Canonical spelling only (invoice-check-c): a leading-zero
# amount ("000100.00") is a shadow spelling beside the true
# one; "0.50"/"0" keep.
_MONEY_RE = re.compile(
    r"^(?:0|[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*)(?:\.\d{1,2})?$")
MAX_INVOICE_NAME_CHARS = 60


def normalize_invoice_text(raw: Any) -> str:
    """NFKC one-spelling OCR text, filler stripped, bounded.

    Other-number glyphs (superscript/fraction/circled) read
    as the per-mille sentinel, never merge into a money or
    id token ("100²" presented 1002 yuan, invoice-check-d).
    Truncated text ends with the same sentinel so a field
    cut mid-token at the bound refuses instead of
    presenting its partial digits as the real value.
    """
    if type(raw) is not str:
        return ""
    truncated = len(raw) > MAX_INVOICE_TEXT_CHARS
    bounded = "".join(
        "‰" if unicodedata.category(ch) == "No" else ch
        for ch in raw[:MAX_INVOICE_TEXT_CHARS])
    text = unicodedata.normalize("NFKC", bounded)
    text = "".join(
        ch for ch in text
        if ch in "\n\t" or unicodedata.category(ch) != "Cf")
    return text + "‰" if truncated else text


def invoice_money_cents_or_none(raw: Any) -> Optional[int]:
    """Exact cents for a labelled money string, else None."""
    # Bounded before Decimal: a 100k-digit string burned
    # 0.6s in conversion before the cap refused it (d).
    if type(raw) is not str or len(raw) > 32 \
            or not _MONEY_RE.fullmatch(raw):
        return None
    try:
        cents = int((Decimal(raw.replace(",", "")) * 100)
                    .to_integral_value())
    except InvalidOperation:
        return None
    return cents if 0 <= cents <= MAX_INVOICE_CENTS else None


def invoice_rate_or_none(value: Any) -> Optional[float]:
    """Tax-rate percent in [0, 100], else None."""
    if type(value) not in (int, float):
        return None
    try:
        rate = float(value)
    except OverflowError:
        return None  # giant int crashed the rate face (c)
    if not math.isfinite(rate) or not 0 <= rate <= 100:
        return None
    return rate + 0.0  # normalize -0.0


_RATE_TEXT_RE = re.compile(r"^(?:0|[1-9]\d{0,2})(?:\.\d{1,4})?$")


def invoice_rate_text_or_none(raw: Any) -> Optional[float]:
    """Canonical labelled rate text, else None (d).

    "013"/".13"/"13.5.5" rode float() into a presented
    rate beside the canonical spelling; only the canonical
    decimal spelling judges, range via invoice_rate_or_none.
    """
    if type(raw) is not str or len(raw) > 16 \
            or not _RATE_TEXT_RE.fullmatch(raw):
        return None
    return invoice_rate_or_none(float(raw))


def invoice_name_or_none(value: Any) -> Optional[str]:
    """Buyer/seller name, else None (invoice-check-c).

    Reserved placeholders ("null"), namespace prefixes
    ("agent:alice"), enclosing-mark / private-use shadow
    suffixes, secret-shaped text and overlong names rode
    into the presented buyer/seller name (the pattern
    silently truncated at 60 chars).  Judgement delegates
    to the label authority plus the reserved-identity
    authority; Chinese/café names keep.
    """
    from src.common.approval_value import _reserved_identity
    from src.common.catalog_value import label_or_none
    from src.common.mascot_value import _labelled_bad_text

    name = label_or_none(value, MAX_INVOICE_NAME_CHARS)
    # Labelled PII / bank-pin / leet-sensitive riding the
    # name line ("甲公司 身份证号-<n>", "pin code 1234")
    # presented as part of the company name (f); judgement
    # delegates to the mascot labelled-text authority.
    if name is None or _reserved_identity(name) \
            or _labelled_bad_text(name):
        return None
    # A second labelled field riding the same OCR line
    # ("甲公司 税额:100") is not part of the company name,
    # and the truncation/other-number sentinel never rides
    # a presented name (invoice-check-d).
    if "‰" in name or "%" in name or "�" in name \
            or ";" in name or "|" in name or re.search(
            r"(?:发票代码|发票号码|购买方|销售方|纳税人识别号"
            r"|不含税金额|价税合计|税额|税率|地址|电话|开户行"
            r"|银行账号|账号|联系方式)\s*[:：]"
            r"|(?:发票代码|发票号码|纳税人识别号|不含税金额"
            r"|价税合计|税额|税率)\s*\d", name):
        return None
    return name


def invoice_id_or_none(value: Any) -> Optional[str]:
    """Invoice code/number/tax-id, else None (e).

    An all-zero id is a placeholder template value, not
    a real invoice identity; presenting it beside the
    missing-number warning path hid that no real number
    was read.
    """
    if type(value) is not str or not value \
            or not value.isalnum() or set(value) == {"0"}:
        return None
    return value


def invoice_single_value_or_none(values: Any) -> Any:
    """The one judged value, else None (e).

    The same labelled field repeated with two different
    judged values (a shadow/garbage first total beside
    the real one) silently presented the first; a
    conflict refuses the field, an exact repeat (OCR
    header/footer) keeps.
    """
    distinct = []
    for value in values if type(values) in (list, tuple) else []:
        try:
            seen = value in distinct
        except Exception:
            return None
        if value is not None and not seen:
            distinct.append(value)
    return distinct[0] if len(distinct) == 1 else None
