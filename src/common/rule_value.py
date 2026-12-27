"""规则面形状判定唯一权威（rule-check 20261226）。

只判形状：文本必须是真字符串、有界、单行/多行控制字符门。
规则是否命中/生效仍归各 TS 判定核心，本模块不建第二判定。
"""

from __future__ import annotations
import math
import unicodedata


def _bad_char(ch: str, multiline: bool) -> bool:
    if ch in "\n\t" and multiline:
        return False
    if unicodedata.category(ch) in ("Cc", "Cs", "Cf"):
        return ch not in ("\u200c", "\u200d")
    return False


def rule_text_or_none(value, *, max_len: int, multiline: bool = False):
    if not isinstance(value, str) or len(value) > max_len:
        return None
    if any(_bad_char(ch, multiline) for ch in value):
        return None
    return value


def rule_label_or_none(value, *, max_len: int = 200):
    text = rule_text_or_none(value, max_len=max_len)
    return text.strip() if text is not None else None


def stored_text_or_empty(value, *, max_len: int, multiline: bool = False) -> str:
    text = rule_text_or_none(value, max_len=max_len, multiline=multiline)
    return text if text is not None else ""


def finite_epoch_or_none(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def single_line_for_block(value: str) -> str:
    return " ".join(str(value).split())


# --- dual-engine rule adapter shapes (rule-check 20261227) ---
# Residual alert.rule / email.rules adapters took tampered
# shapes straight through: a container space stringified
# (secret fields included) into the IPC envelope, a huge
# space rode, an unhashable method crashed build_request,
# an unknown method echoed, bare-string params crashed,
# secret-named params rode into the request, non-mapping
# responses/errors crashed unwrap_response while container
# error name/message rode repr into the raised error and
# refusal params kept secret keys, transport/sidecar
# exceptions echoed raw text, a garbage envelope touched
# the sidecar, a non-mapping outcome crashed, and judge()
# bare-dict()ed params. Garbage now fails closed; judgement
# delegates to failure_value (params cleaning drops
# secret-named keys; true typed facts -- booleans, counts,
# thresholds, operator/phase labels -- survive). Correction
# rules adapter (correction-check) and the correction/email
# rule stores (rule-check 20261226) are not redone; the TS
# cores stay the verdict authority.

def judged_rule_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_rule_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_rule_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def rule_error_parts(error, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
