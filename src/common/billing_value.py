"""Billing (cost metering) judgement shapes; sole authority.

billing-check 2026-12-27: the cost metering dual-engine
adapter stringified a container space (secret fields
included) into the IPC envelope and let a huge space ride,
crashed on an unhashable method, echoed an unknown method,
crashed on bare-string params, let secret params ride,
crashed or echoed container repr on a non-mapping
response/error, kept secret keys in refusal params, echoed
transport/sidecar exceptions raw, let a garbage envelope
reach sidecar param handling, crashed on a non-mapping
outcome, and judge() bare-dict()ed params. Garbage now
fails closed; judgement delegates to failure_value (params
cleaning drops secret-named keys; true typed facts --
booleans, counts, status labels -- survive) and model/bot
identity delegates to usage_value. Price table/economy
(usage-check), CostOptimizer (cost-check) and budget
surfaces are not redone.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import WINDOWS_ADS_SUFFIXES
from src.common.policy_value import TRAILING_DOT_OR_SPACE

# billing-check-c 2026-12-27: evil-eq gate/pricing shapes
# rode raw, evil str strip forged identity, secret-shaped
# space/identity/params/error text rode, an evil method
# container admitted unknown methods. Exact shapes only;
# secret shape delegates to session_value (bounded scan).
# billing-check-f 2026-12-28: entity/injection/edge/unicode-
# dot Space and model identities, unicode-whitespace wrap
# reading the true identity, GLOBAL_LEGACY case shadow,
# params unsafe ints/numbered secret keys/garbage-prefix
# hiding, negative amounts reading uncapped/priced.
# billing-check-e 2026-12-28: namespace/Windows/ADS/encoded
# Space second identities, PUA/unassigned/leading-mark text,
# case-shadow param/model duplicates, NaN/inf savings priced
# and NaN cap uncapped. Judgement delegates to grant/org/
# principal authorities; no second tables here.
# billing-check-d 2026-12-27: shadow/invisible/consistency
# residuals -- a fullwidth Space was a second identity, a
# shadow gate ``failure`` field hid "disabled" behind
# ok=True, separator-split secrets and filler/noncharacter
# text rode refusal/params, shadow vocab hid true values,
# -0.0/1e308 params rode, garbage model prefixes hid real
# unknown models. Shadow folding delegates to
# principal_names, split-secret to audit_value, Space/label
# identity to usage_value; no second tables here.


def _unsafe_text(value) -> bool:
    # metering-check-b: surrogate/bidi/control text rode
    # identity, space, refusal, error and params faces.
    # billing-check-d: filler/noncharacter bytes likewise.
    if type(value) is not str:
        return False
    if value:
        from src.common.org_value import _shadow_text
        if _shadow_text(value):
            return True
    import unicodedata
    from src.common.principal_names import _INVISIBLE_FILLERS
    return any(
        ch in _INVISIBLE_FILLERS
        or 0xFDD0 <= ord(ch) <= 0xFDEF
        or (ord(ch) & 0xFFFE) == 0xFFFE
        or (unicodedata.category(ch)
            in UNSAFE_TEXT_CATEGORIES
            and ch not in "\n\r\t") for ch in value)


def _secret_shaped(value) -> bool:
    # Separator-split spellings judge the same as exact
    # (audit_value is the split-secret authority).
    if type(value) is not str:
        return False
    from src.common.audit_value import _split_secret
    return _split_secret(value)


def _identity_refused(name) -> bool:
    """Entity/injection/edge spelling beside the bare identity.

    Named entities delegate to grant, edge shape to
    principal; injection separators and the unicode dot are
    never part of a Space/model identity (AT&T, llama3:8b
    and meta-llama/Llama-3 keep).
    """
    if type(name) is not str:
        return True
    from src.common.grant_value import _named_entity_shadow
    from src.common.principal_names import identity_edge_refused
    return _named_entity_shadow(name) \
        or identity_edge_refused(name) \
        or any(ch in name for ch in ";|<>?#,\u3002\uff0e")


def _unicode_wrapped(value) -> bool:
    """Unicode-whitespace wrap; only OWS may be stripped."""
    if type(value) is not str:
        return False
    stripped = value.strip(" \t\r\n")
    return stripped != stripped.strip()


def _shadow_word(value, vocab):
    """Vocabulary word by exact or shadow spelling, else None."""
    if type(value) is not str or len(value) > 128 or type(vocab) not in (
            tuple, list, set, frozenset, dict):
        return None
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(value).strip()
    for word in vocab:
        if type(word) is str and shadow_fold_text(word) == folded:
            return word
    return None


def _drop_secret_values(value):
    """Copy with secret-shaped strings/keys dropped.

    Floats are consistency-judged: -0.0 normalises to 0.0
    and magnitudes past 1e15 drop (typed-fact bound used
    across check batches), never ride raw.
    """
    if type(value) is float:
        return 0.0 if value == 0 else value
    if type(value) is dict:
        from src.common.principal_names import shadow_fold_text
        out, seen = {}, set()
        for key, item in value.items():
            if len(out) >= 1000:
                break
            if _secret_shaped(key) or _unsafe_text(key) \
                    or _secret_shaped(item) or _unsafe_text(item) \
                    or (type(item) is int
                        and abs(item) > 9007199254740991) \
                    or (type(item) is float
                        and not abs(item) <= 1e15):
                continue
            fold = shadow_fold_text(key).casefold() \
                if type(key) is str else None
            if fold is not None:
                if fold in seen:
                    continue
                seen.add(fold)
            out[key] = _drop_secret_values(item)
        return out
    if type(value) is list:
        # Bounded wide scan, collect judged to the cap:
        # garbage prefixes never hide the real entries.
        out = []
        for item in value[:10000]:
            if len(out) >= 1000:
                break
            if _secret_shaped(item) or _unsafe_text(item) \
                    or (type(item) is int
                        and abs(item) > 9007199254740991) \
                    or (type(item) is float
                        and not abs(item) <= 1e15):
                continue
            out.append(_drop_secret_values(item))
        return out
    return value


def billing_exception_name(exc) -> str:
    """Judged exception class name; secret/garbage neutral."""
    import unicodedata
    name = type(exc).__name__
    if type(name) is str and 1 <= len(name) <= 128:
        name = unicodedata.normalize("NFKC", name)
        from src.common.audit_value import _shadow_spelling
        if name.isidentifier() and not _secret_shaped(name) \
                and not _shadow_spelling(name):
            return name
    return "Error"


def billing_refusal_text(value, limit=2000):
    """Exact bounded non-secret refusal text or empty."""
    if type(value) is not str or type(limit) is not int \
            or not 0 <= limit <= 100000 or len(value) > limit \
            or _secret_shaped(value) or _unsafe_text(value):
        return ""
    return value


def judged_billing_space(value):
    """Bounded single-token envelope Space; garbage reads None.

    Identity delegates to usage_value: fullwidth is the same
    Space, never a second bucket; reserved, punctuation-only
    and filler read None. The global_legacy envelope bucket
    itself is one canonical identity (shadow spellings fold
    to it, never a second invisible bucket).
    """
    if _unicode_wrapped(value):
        return None
    if type(value) is str and len(value) <= 512:
        import unicodedata
        if unicodedata.normalize("NFKC", value).strip(
                " \t\r\n").casefold() == "global_legacy":
            return "global_legacy"
    from src.common.usage_value import usage_label_or_none
    space = usage_label_or_none(value, 128)
    if not space or " " in space or _secret_shaped(space) \
            or _unsafe_text(space) or _identity_refused(space):
        return None
    # Namespace/Windows/ADS/encoded spellings are a second
    # Space beside the bare one (identity face already
    # refused them); judgement delegates, never a copy.
    from src.common.grant_value import _colon_shadow, _encoded_shadow
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity
    if reserved_principal_identity(space) or _colon_shadow(space) \
            or _encoded_shadow(space) or "/" in space \
            or "\\" in space or space.endswith(TRAILING_DOT_OR_SPACE) \
            or _windows_alias_stem(space.split(":", 1)[0]) \
            or space.casefold().endswith(WINDOWS_ADS_SUFFIXES):
        return None
    return space


def judged_billing_method(value, methods):
    """Method from an exact method table; shadow reads true."""
    if type(value) is not str or len(value) > 128 \
            or type(methods) not in (tuple, frozenset, set) \
            or len(methods) > 1000:
        return None
    return _shadow_word(
        value, [m for m in methods if type(m) is str])


def judged_billing_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    # Wide scan: garbage prefixes must not hide real params;
    # _drop_secret_values collects judged entries to 1000.
    params = failure_params_or_none(value, max_items=10000)
    return None if params is None \
        else _drop_secret_values(params)


def billing_error_parts(error, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    for field, neutral in (("name", "Error"),
                           ("message",
                            "model failure core refused"),
                           ("reason", None)):
        if _secret_shaped(parts.get(field)) \
                or _unsafe_text(parts.get(field)):
            parts[field] = neutral
    if type(parts.get("params")) is dict:
        parts["params"] = _drop_secret_values(parts["params"])
    if parts["message"] == "model failure core refused":
        judged = billing_refusal_text(label, 128).strip()
        parts["message"] = \
            f"{judged or 'billing'} core refused"
    return parts


def judged_billing_identity(value):
    """Bot/model identity for a metering write; garbage None."""
    if type(value) is not str or len(value) > 512 \
            or _unicode_wrapped(value) \
            or _unsafe_text(value) \
            or _secret_shaped(value.strip()):
        return None
    from src.common.usage_value import usage_model_or_none
    name = usage_model_or_none(value)
    return None if name is None or _secret_shaped(name) \
        or _unsafe_text(name) or _identity_refused(name) \
        else name


# --- metering-check 2026-12-27: write/read faces ---
# Bool/float/huge tokens wrote mock usage, a tampered gate
# failure/tokens verdict wrote anyway, cap-fuse status rode
# raw (secret container, NaN cost, "false" capped), a
# container bot_id stringified into the reply, and a
# tampered error_source echoed. All judged here, delegating
# token counts to cost_value and amounts to money_amount.

METERING_ERROR_SOURCES = frozenset({
    "tin_cmp", "tout_cmp", "model", "tin_int", "tout_int",
    "actual_model", "baseline_model", "actual_float",
    "baseline_float", "bot_id_get", "capped_get",
    "capped_truthy", "warning_get", "warning_truthy",
    "cap_usd_get", "cost_get", "cost_complete_get",
    "unknown_models_get", "unknown_models_truthy",
    "usage_ratio_get", "cost_complete_again_get",
    "cost_complete_again_truthy",
})


def judged_metering_tokens(value):
    """Write-face token count; garbage None, never bool/float."""
    if type(value) is not int:
        return None
    from src.common.cost_value import cost_tokens_or_none
    return cost_tokens_or_none(value)


def judged_metering_verdict_tokens(value):
    """TS verdict token count (canonical decimal string/int)."""
    if type(value) is str:
        import re
        import unicodedata

        value = unicodedata.normalize("NFKC", value)
        if not re.fullmatch(r"\d{1,19}", value):
            return None
        value = int(value)
    return judged_metering_tokens(value)


def metering_gate_failure(outcome):
    """Known gate failure or None; tampered verdict raises.

    Only the TS core's real shapes pass: failure in
    (None, "disabled", "negative"), ok true when no
    failure. Anything else fails closed, zero write.
    """
    if type(outcome) is not dict:
        raise RuntimeError("cost metering verdict malformed")
    # Shadow fields are the field: a fullwidth ``failure``
    # hid "disabled" behind ok=True; evil keys never run.
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(outcome, ("failure", "ok"))
    if fields is None:
        raise RuntimeError("cost metering verdict malformed")
    failure = fields.get("failure")
    if failure is not None:
        failure = _shadow_word(failure, ("disabled", "negative"))
        if failure is None:
            raise RuntimeError("cost metering verdict malformed")
    if failure is None and fields.get("ok") is not True:
        raise RuntimeError("cost metering verdict malformed")
    return failure


def judged_metering_amount(value):
    """Finite nonnegative cap/cost amount; garbage None."""
    if type(value) not in (int, float, str) \
            or (type(value) is str and len(value) > 64):
        return None
    if type(value) is float and value == 0:
        return 0.0
    if type(value) is str:
        # metering-check-c: fullwidth amount was a second
        # spelling reading garbage beside the true value.
        import unicodedata
        value = unicodedata.normalize("NFKC", value).strip()
    from src.common.money_amount import finite_nonnegative
    amount = finite_nonnegative(value)
    return 0.0 if amount == 0 else amount


def judged_metering_ratio(value):
    amount = judged_metering_amount(value)
    if amount is None or amount > 1e12:
        return None
    return amount


def judged_metering_models(value):
    """Unknown-model list: plain list of judged identities."""
    if type(value) not in (list, tuple):
        return []
    out = []
    # Garbage prefixes must not hide real models: bounded
    # scan past cheap garbage, output cap unchanged.
    for item in value[:10000]:
        if len(out) >= 100:
            break
        judged = judged_billing_identity(item)
        if judged is not None and judged.casefold() not in \
                {m.casefold() for m in out}:
            out.append(judged)
    return out


def judged_pricing_status(value):
    """Only the core's two statuses; tampered reads unknown."""
    return _shadow_word(value, ("priced", "unknown_price")) \
        or "unknown_price"


def judged_metering_flag(value):
    """Status flag via bool_value: 1/True on, "false"/2 off."""
    if type(value) is str and len(value) <= 128:
        from src.common.principal_names import shadow_fold_text
        value = shadow_fold_text(value).strip()
    from src.common.bool_value import parse_bool
    return parse_bool(value, False)


# --- metering-check-c 2026-12-27: shadow/consistency ---
# Shadow status/outcome fields hid capped/cost/savings/
# enabled/tokens behind exact-name reads (cap read
# uncapped), a shadow error_source swallowed probe
# errors, cost>=cap read uncapped with a lying ratio,
# and savings rode inconsistent with its own costs /
# unknown models. Shadow reading delegates to
# audit_value; reconciliation lives here, one authority.


def metering_shadow_fields(value, known):
    """Known fields by exact/shadow spelling; conflict None."""
    if type(value) is not dict:
        return {}
    from src.common.audit_value import _shadow_fields
    return _shadow_fields(value, known)


def metering_outcome_word(value, vocab):
    """Outcome vocabulary word by exact/shadow spelling."""
    return _shadow_word(value, vocab)


def reconcile_metering_cap(capped, warning, cap, cost,
                           complete, unknown):
    """Consistent cap view; never uncapped past the cap.

    Known cost at/past a known cap is capped whatever the
    flags claim, ratio derives from cost/cap, warning is
    the 80% band below the cap, and unknown models mean
    the cost is never complete. A capped flag with no
    known amounts stays capped (stored bad cap fails
    closed upstream). Returns a dict of judged values.
    """
    ratio = None
    import math
    # unknown is the judged unknown-model list (bool also
    # accepted); treating it as a bool flag failed every
    # real call closed with ratio None (395 metering reds).
    if any(type(flag) is not bool
           for flag in (capped, warning, complete)) \
            or type(unknown) not in (bool, list, tuple):
        return {"capped": True, "warning": False,
                "usage_ratio": None, "cost_complete": False}
    # Evil-subclass flags never touch hooks: exact shapes keep
    # their truth, garbage capped/unknown fails closed.
    _exact = (bool, int, float, str, list, tuple, set,
              frozenset, dict)
    capped = bool(capped) if type(capped) in _exact \
        else capped is not None
    warning = bool(warning) if type(warning) in _exact else False
    complete = bool(complete) if type(complete) in _exact \
        else False
    unknown = bool(unknown) if type(unknown) in _exact \
        else unknown is not None
    if (cap is not None and (type(cap) not in (int, float)
                             or not math.isfinite(cap)
                             or cap < 0)) \
            or (cost is not None
                and (type(cost) not in (int, float)
                     or not math.isfinite(cost)
                     or cost < 0)):
        # Garbage amounts never read uncapped/complete.
        return {"capped": True, "warning": False,
                "usage_ratio": None, "cost_complete": False}
    if cap is not None and cost is not None:
        if cap > 0:
            ratio = cost / cap
            if ratio == 0:
                ratio = 0.0
        if cost >= cap:
            capped = True
    if capped:
        warning = False
    elif ratio is not None and ratio >= 0.8:
        warning = True
    if unknown:
        complete = False
    return {"capped": bool(capped), "warning": bool(warning),
            "usage_ratio": ratio, "cost_complete": bool(complete)}


def reconcile_metering_savings(unknown, actual, baseline,
                               status="priced"):
    """Consistent savings: unknown never prices, diff derives.

    Returns (savings, pricing_status). Any unknown model
    or missing cost reads unknown_price with no savings;
    two known costs derive baseline-actual (round6, -0.0
    normalised), never a tampered savings figure.
    """
    import math
    # unknown is the judged unknown-model list; []/False
    # price, anything else (non-empty, garbage) never does.
    if not (unknown is False or type(unknown) in (list, tuple)
            and not unknown) or actual is None or baseline is None \
            or type(status) is not str or status != "priced" \
            or type(actual) not in (int, float) \
            or type(baseline) not in (int, float) \
            or not math.isfinite(actual) \
            or not math.isfinite(baseline) \
            or actual < 0 or baseline < 0:
        return None, "unknown_price"
    savings = round(baseline - actual, 6)
    return (0.0 if savings == 0 else savings), "priced"
