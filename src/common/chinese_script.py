"""Simplified/Traditional Chinese conversion via OpenCC (Apache-2.0).

Single exit point: script conversion (s2t/t2s plus Taiwan/Hong Kong
variants) delegates to ``opencc-python-reimplemented`` 0.1.7, the
pure-Python port of OpenCC (Apache License 2.0, LICENSE.txt read;
zero runtime dependencies), instead of hand-written character
tables at call sites. Added 2026-12-30 patrol takeover93; verified
by real install/run (isolated target). ``zhconv`` was rejected:
its code is MIT but its conversion data is GPLv2+ (MediaWiki),
a restricted licence for this repo. Pinyin stays with pypinyin
(``pinyin_convert``) and Chinese numerals with cn2an
(``chinese_numerals``); this exit is script conversion only, no
dual authority.

Fail-closed pitfalls measured upstream and blocked here: an unknown
config name raises FileNotFoundError leaking an install path, and
non-str input raises TypeError, so the direction is whitelisted
and input type/length checked before delegating; garbage returns
None, never a guess. Converter construction loads dictionaries
(~90 ms measured), so converters are cached per direction.
"""
from __future__ import annotations

from typing import Dict, Optional

_DIRECTIONS = (
    "s2t",
    "t2s",
    "s2tw",
    "tw2s",
    "s2twp",
    "tw2sp",
    "s2hk",
    "hk2s",
    "t2tw",
    "t2hk",
)
_MAX_LENGTH = 100_000
_converters: Dict[str, object] = {}


def convert_chinese_script(
    text: object, direction: object = "s2t"
) -> Optional[str]:
    """'简体中文' -> '簡體中文'; direction 't2s' reverses, 's2twp'
    also localises Taiwan vocabulary (软件 -> 軟體). Garbage -> None."""
    if type(text) is not str or not text or len(text) > _MAX_LENGTH:
        return None
    if direction not in _DIRECTIONS:
        return None
    try:
        converter = _converters.get(direction)
        if converter is None:
            from opencc import OpenCC

            converter = OpenCC(direction)
            _converters[direction] = converter
        out = converter.convert(text)
    except Exception:
        return None
    return out if isinstance(out, str) and out else None
