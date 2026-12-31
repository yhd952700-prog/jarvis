"""Cron expression human description single exit, backed by
cron-descriptor.

cron-descriptor (MIT, Adam Schubert) is the sole authority for
turning a cron expression into a human-readable description
(Chinese/English and 30 more locales); callers must not
hand-roll cron wording or import cron_descriptor elsewhere.
Validity/matching/next-fire stay with croniter (see
``src/tasks/routines.py``) and stored-shape judgement with
``src/common/cron_value.py`` -- different jobs, no dual
authority. Description alone does not validate ranges
(cron-descriptor would happily describe minute 61), so every
expression first passes the existing cron shape authority and
anything it refuses reads None here too. Unknown locales read
None instead of silently falling back to English.
Fail-closed: non-str/oversized/invalid input returns None,
never raises. Daily entry (workbench) is still owed -- this
exit alone is not a user-facing completion.
"""
from __future__ import annotations

from cron_descriptor import Options, get_description

from src.common.cron_value import cron_expr_or_none

__all__ = ["describe_cron", "supported_locales"]

# Exactly the locale catalogues shipped in the cron-descriptor
# wheel (locale/*.mo); anything else would silently describe
# in English, so it is refused instead.
_LOCALES = (
    "cs_CZ", "da_DK", "de_DE", "el_GR", "en_US", "es_ES",
    "es_MX", "fa_IR", "fi_FI", "fr_FR", "he_IL", "hu_HU",
    "it_IT", "ja_JP", "kk_KZ", "ko_KR", "nb_NO", "nl_NL",
    "pl_PL", "pt_PT", "ro_RO", "ru_RU", "sk_SK", "sl_SI",
    "sv_SE", "ta_IN", "th_TH", "tr_TR", "uk_UA", "vi_VN",
    "zh_CN", "zh_TW",
)


def supported_locales() -> tuple[str, ...]:
    return _LOCALES


def describe_cron(value: object, locale: object = "zh_CN") -> str | None:
    if locale not in _LOCALES:
        return None
    expr = cron_expr_or_none(value)
    if expr is None:
        return None
    options = Options()
    options.locale_code = locale
    # Standard cron: 0 and 7 are both Sunday.
    options.day_of_week_start_index_zero = True
    options.use_24hour_time_format = True
    try:
        return get_description(expr, options)
    except Exception:
        return None
