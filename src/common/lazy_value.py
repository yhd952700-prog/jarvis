"""Least-code ladder judgement: sole authority.

Design learned from DietrichGebert/ponytail (MIT, Copyright (c) 2026
DietrichGebert; design only, no code copied): before writing new code,
take the first rung that fully works -- skip / reuse / stdlib /
installed dependency / one clear line / minimum code. Never cut
validation, security, data-loss handling, accessibility, or anything
the user asked for. Garbage input reads None, never defaults to
writing new code.
"""

_RUNGS = ("skip", "reuse", "stdlib", "dependency", "one_line", "minimum")


def _exact_bool(value):
    return value if type(value) is bool else None


def judged_ladder_rung(needed=None, in_codebase=False, stdlib=False,
                       dependency=False, one_line=False, never_cut=False):
    """Return the first working rung, or None on garbage input."""
    flags = [_exact_bool(v) for v in
             (needed, in_codebase, stdlib, dependency, one_line, never_cut)]
    if any(v is None for v in flags):
        return None
    needed, in_codebase, stdlib, dependency, one_line, never_cut = flags
    if never_cut:
        return "minimum"
    if not needed:
        return "skip"
    if in_codebase:
        return "reuse"
    if stdlib:
        return "stdlib"
    if dependency:
        return "dependency"
    if one_line:
        return "one_line"
    return "minimum"


def new_code_may_write(rung):
    """New code is written only at the minimum rung."""
    return rung == "minimum" and rung in _RUNGS
