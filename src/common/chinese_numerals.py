"""Chinese numeral conversion via cn2an (MIT).

Single exit point: Arabic <-> Chinese numerals (plain, formal
uppercase for contracts, and RMB amount-in-words for invoices)
delegate to the mature ``cn2an`` library (MIT License, Copyright
(c) 2017 Ailln; transitive ``proces`` MIT, Copyright (c) 2021
Ailln) instead of hand-written digit/unit tables at call sites.
Added 2026-12-30 patrol takeover92; verified by real install/run
(0.5.24 isolated target, LICENSE read; previously only a transitive
lock entry, src zero direct import). English number words stay
with inflect (``english_inflect``); this exit is Chinese only, no
dual authority.

Fail-closed pitfalls measured upstream and blocked here: float
input is silently truncated with a warning (0.1+0.2 artefacts),
RMB mode silently truncates past the fen digit (1234.567 ->
...伍角陆分, no rounding), and bool crashes with a decimal
exception. So this exit accepts only int or plain decimal strings
(no float, no bool, no exponent/grouping), RMB amounts carry at
most two decimal places, magnitude stays below 10**16 (upstream
16-digit cap), and garbage returns None, never a guess. Measured
asymmetry: upstream cannot parse back some of its own RMB output
('伍元零伍分', '伍角' -> ValueError in every mode; 22/200 blind
RMB amounts), so parsing those returns None rather than a
hand-written money parser second authority.
"""
from __future__ import annotations

import re
from typing import Optional, Union

_MAX_MAGNITUDE = 10**16
_DECIMAL_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
_MODES = ("low", "up", "rmb")


def arabic_to_chinese(
    number: object, mode: object = "low"
) -> Optional[str]:
    """1234567 -> '一百二十三万四千五百六十七'; mode 'rmb' spells an
    invoice amount in formal uppercase. Garbage -> None."""
    if type(mode) is not str or mode not in _MODES:
        return None
    if type(number) is int:
        text = str(number)
    elif type(number) is str and _DECIMAL_RE.match(number):
        text = number
    else:
        return None
    integer, _, fraction = text.lstrip("-").partition(".")
    if int(integer) >= _MAX_MAGNITUDE:
        return None
    if mode == "rmb" and len(fraction) > 2:
        return None
    try:
        import cn2an

        out = cn2an.an2cn(text, mode)
    except Exception:
        return None
    return out if isinstance(out, str) and out else None


def chinese_to_arabic(text: object) -> Optional[Union[int, float]]:
    """'一百二十三万...' -> 1234567; '壹佰贰拾叁元肆角伍分' -> 123.45.
    Garbage -> None."""
    if type(text) is not str or not text.strip() or len(text) > 64:
        return None
    try:
        import cn2an

        out = cn2an.cn2an(text.strip(), "strict")
    except Exception:
        return None
    if isinstance(out, bool) or not isinstance(out, (int, float)):
        return None
    return out
