"""Phone number parsing single exit.

Backed by phonenumberslite (Apache-2.0, Google libphonenumber
lite port, already the repo phone authority via screen_privacy)
used directly as a library -- no second phone dependency -- no numbering-plan tables
reimplemented here.  Fail-closed: unparseable, invalid (upstream
``parse`` succeeds for e.g. ``+852 123``), extension-bearing
(upstream silently keeps the extension we would drop), oversized
or region-less national input returns ``None`` instead of a
guessed number.
"""

from __future__ import annotations

import phonenumbers
from phonenumbers import PhoneNumberFormat, PhoneNumberType

_MAX_RAW = 32
_TYPE_NAMES = {
    PhoneNumberType.FIXED_LINE: "fixed_line",
    PhoneNumberType.MOBILE: "mobile",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixed_line_or_mobile",
    PhoneNumberType.TOLL_FREE: "toll_free",
    PhoneNumberType.PREMIUM_RATE: "premium_rate",
    PhoneNumberType.SHARED_COST: "shared_cost",
    PhoneNumberType.VOIP: "voip",
    PhoneNumberType.PERSONAL_NUMBER: "personal_number",
    PhoneNumberType.PAGER: "pager",
    PhoneNumberType.UAN: "uan",
    PhoneNumberType.VOICEMAIL: "voicemail",
}


def parse_phone_number(raw: object, region: object = None) -> dict | None:
    """Parse to E.164 + region + type, or ``None`` if invalid."""
    if not isinstance(raw, str) or not 3 <= len(raw) <= _MAX_RAW:
        return None
    if region is not None:
        if not isinstance(region, str) or region not in phonenumbers.SUPPORTED_REGIONS:
            return None
    elif not raw.lstrip().startswith("+"):
        return None
    try:
        number = phonenumbers.parse(raw, region)
    except Exception:
        return None
    if number.extension or not phonenumbers.is_valid_number(number):
        return None
    e164 = phonenumbers.format_number(number, PhoneNumberFormat.E164)
    code = phonenumbers.region_code_for_number(number)
    kind = _TYPE_NAMES.get(phonenumbers.number_type(number))
    if not e164.startswith("+") or not code or kind is None:
        return None
    return {"e164": e164, "region": code, "type": kind}
