"""Cursor shape judgement sole authority (cursor-check 20261228).

Opaque pagination cursors: exact str only (evil subclass hooks
never run), NFKC shadow spelling is one identity, invisible/
bidi/filler/noncharacter/homoglyph/pure-punctuation and
secret/split-secret cursors refuse (identity delegated to
usage_value.usage_label_or_none, no second copy); internal
whitespace never rides.  Legit opaque tokens (base64 ``+/=``,
café, CJK) keep.
"""
from __future__ import annotations


def cursor_or_none(value, maximum=1024):
    """Judged cursor or None (blank/garbage reads None)."""
    if type(maximum) is not int or maximum <= 0:
        return None
    if value is None or (type(value) is str and not value.strip()):
        return None
    from src.common.usage_value import usage_label_or_none
    label = usage_label_or_none(value, maximum)
    if not label or " " in label:
        return None
    return label


def cursor_or_raise(value, maximum=1024, what="cursor"):
    text = cursor_or_none(value, maximum)
    if text is None:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'cursor'}")
    return text
