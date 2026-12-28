"""Kernel shape judgement sole authority (kernel-check 20261226).

Kernel lifecycle/registry surfaces read mutated or caller shapes: a
stored ``"paused"`` string must close the same gate the enum closes,
garbage lifecycle must never read servable, a container kernel name
must read missing (never crash, never repr), and a junk registry row
must not take the whole snapshot/drive down.  Judgement of *whether*
a transition is legal stays with each surface's existing authority
(TS cores); this module only judges shapes.
"""
from __future__ import annotations
from .enum_value import canonical_enum_folded_or_none

import types
import unicodedata as _unicodedata
from typing import Any, Optional

#: Lifecycle state values (mirrors KernelLifecycle values; kept as
#: plain strings so this module never imports the kernel layer).

# --- kernel-check-c 20261228 ----------------------------------------------
# Residual identity/echo shapes: namespace/reserved/Windows/shadow
# kernel names rode beside the bare name, evil str subclasses ran
# hooks, fullwidth lifecycle read garbage instead of the same gate,
# secret/split-secret text echoed through safe_text/reason, and
# fullwidth/homoglyph action names judged armed while risk lookup
# missed them (silent disarm).  Judgement stays here; reserved
# identity delegates to principal_names, Windows stems to
# path_value, secret shape to session_value.


def _unsafe_glyph(text: str) -> bool:
    import unicodedata

    for ch in text:
        category = unicodedata.category(ch)
        if category[0] == "C" or category in ("Zl", "Zp", "Me"):
            return True
    return bool(text) and unicodedata.category(text[0]).startswith("M")


def _secret_text(text: str) -> bool:
    from .session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # Separator-split markers (s.k- / s_k- / sk/-) are the same
    # secret with punctuation threaded through it.
    squashed = "".join(
        ch for ch in text if ch not in "._/@#+=~%\u00b7")
    squashed = squashed.replace("--", "-")
    return squashed != text and secret_shaped_text(squashed)


def _reason_ok(value: Any) -> bool:
    return (type(value) is str and len(value) <= 4096
            and not _unsafe_glyph(value)
            and not _secret_text(value))


LIFECYCLE_VALUES = (
    "uninitialized", "initializing", "ready",
    "paused", "stopped", "error",
)

#: States that close the servable gate.
NON_SERVABLE_VALUES = ("paused", "stopped")


def lifecycle_state(value: Any) -> Optional[str]:
    """Judged lifecycle state value, ``None`` absent, ``""`` garbage.

    Enum members are judged by the caller (identity) before delegating
    here; strings normalize strip/lower so ``" PAUSED "`` is paused.
    Enum-shaped objects (exact ``str`` ``value`` in the instance or
    class dict, no descriptor hook run) judge by that value.
    Anything else -- container, number, unknown word -- is garbage.
    """
    if value is None:
        return None
    if type(value) is str:
        import unicodedata

        value = unicodedata.normalize("NFKC", value)
    judged = canonical_enum_folded_or_none(value, LIFECYCLE_VALUES)
    if judged:
        return judged
    raw = None
    try:
        raw = vars(value).get("value")
    except TypeError:
        raw = None
    if raw is None:
        for klass in type(value).__mro__:
            if "value" in klass.__dict__:
                raw = klass.__dict__["value"]
                break
    if type(raw) is str:
        import unicodedata

        raw = unicodedata.normalize("NFKC", raw)
        return canonical_enum_folded_or_none(
            raw, LIFECYCLE_VALUES) or ""
    return ""


def kernel_name_or_none(value: Any) -> Optional[str]:
    """Exact kernel name or None; containers never hash/repr.

    Namespace/reserved/Windows-alias/shadow spellings are a second
    identity beside the bare kernel name, never a kernel name:
    ``agent:audit`` / ``CON`` / fullwidth / case / invisible /
    encoded / secret shapes refuse.  Cafe/Chinese names keep.
    """
    if type(value) is not str or not value or len(value) > 128 \
            or value != value.strip():
        return None
    import unicodedata

    from .path_value import _windows_alias_stem, mixed_homoglyph
    from .principal_names import reserved_principal_identity

    if unicodedata.normalize("NFKC", value) != value \
            or value.casefold() != value \
            or _unsafe_glyph(value) or mixed_homoglyph(value) \
            or reserved_principal_identity(value) \
            or _windows_alias_stem(value) \
            or value.endswith(".") or ":" in value \
            or "/" in value or "\\" in value \
            or "%" in value or _secret_text(value):
        return None
    return value


def entry_fields_ok(name: Any, target_class: Any, module: Any,
                    var_name: Any, accessor: Any,
                    reason: Any) -> bool:
    """Direct-construction shape for a registry entry."""
    return (
        kernel_name_or_none(name) is not None
        and isinstance(target_class, type)
        and (module is None or isinstance(module, types.ModuleType))
        and (var_name is None
             or (type(var_name) is str and var_name.isidentifier()))
        and callable(accessor)
        and _reason_ok(reason)
    )


def entry_shape_ok(entry: Any, *, need_target: bool = False) -> bool:
    """Duck-typed registry row shape (fake rows in tests included).

    A junk row (string, container name, non-callable accessor,
    non-string reason) is skipped by snapshot/gap/drive instead of
    crashing the whole observability surface.  Attribute access that
    raises reads as junk.
    """
    try:
        if kernel_name_or_none(entry.name) is None:
            return False
        if not callable(entry.accessor):
            return False
        if not _reason_ok(entry.reason):
            return False
        if need_target:
            target_name = entry.target_class.__name__
            if type(target_name) is not str or not target_name \
                    or _unsafe_glyph(target_name) \
                    or _secret_text(target_name):
                return False
    except Exception:
        return False
    return True


def safe_text(value: Any, cap: int = 200) -> str:
    """Bounded single-line text; ``str()`` explosions read invalid.

    Secret/split-secret text never echoes (accessor errors and
    operation names ride dashboards/logs); str subclasses read
    invalid so hooks never run.
    """
    if type(cap) is not int or not 1 <= cap <= 4096:
        cap = 200
    if isinstance(value, str) and type(value) is not str:
        return "invalid"
    try:
        text = value if type(value) is str else str(value)
    except Exception:
        return "invalid"
    if type(text) is not str or _secret_text(text[:8192]):
        return "invalid"
    cleaned = "".join(ch if ch.isprintable() else " " for ch in text)
    return cleaned.strip()[:cap]


#: Risk tier values (mirrors RiskTier values; plain strings so this
#: module never imports the kernel layer).
RISK_TIER_VALUES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


def action_name_or_none(value: Any) -> Optional[str]:
    """Exact kernel action name or None; subclasses never hash/eq."""
    if type(value) is not str or not value or len(value) > 128:
        return None
    if value != value.strip():
        return None
    if not value.isascii() or value.casefold() != value:
        return None
    if not all(ch.isalnum() or ch in "._-" for ch in value):
        return None
    from .path_value import _windows_alias_stem
    from .principal_names import reserved_principal_identity

    if _secret_text(value) or reserved_principal_identity(value):
        return None
    if any(_windows_alias_stem(seg) for seg in value.split(".")):
        return None
    return value


def risk_tier_or_none(value: Any) -> Optional[str]:
    """Judged risk tier value or None.

    Exact strings normalize strip/upper (a stored ``"critical"``
    closes the same gate the enum closes); enum members are judged
    by their exact-string ``.value``.  Containers, numbers, unknown
    words and str subclasses with hooks are garbage.
    """
    if type(value) is str:
        import unicodedata

        value = unicodedata.normalize("NFKC", value)
    return canonical_enum_folded_or_none(
        value, RISK_TIER_VALUES, upper=True)


def judged_risk_row(row: Any) -> Optional[tuple]:
    """``(tier, authority_changing, destructive, rationale)`` or None.

    A tampered classification row (dict row, garbage tier, string
    flags, container rationale) reads garbage so callers fail
    closed instead of silently disarming enforcement.
    """
    try:
        tier = risk_tier_or_none(row.tier)
        authority = row.authority_changing
        destructive = row.destructive
        rationale = row.rationale
    except Exception:
        return None
    if tier is None or type(authority) is not bool \
            or type(destructive) is not bool \
            or not _reason_ok(rationale):
        return None
    return (tier, authority, destructive, rationale)


def spec_tokens_or_none(spec: Any) -> Optional[list]:
    """Bounded enforcement-spec tokens or None (garbage/oversize).

    Exact strings only: a str subclass hook must never run, and a
    giant spec must not be parsed token by token without bound.
    """
    if spec is None:
        return []
    if type(spec) is not str or len(spec) > 4096:
        return None
    tokens = [t.strip() for t in spec.split(",")]
    tokens = [t for t in tokens if t]
    if len(tokens) > 256 or any(len(t) > 128 for t in tokens):
        return None
    return tokens


def exact_bool_or_none(value: Any) -> Optional[bool]:
    """Exact bool or None; ``"false"``/``1`` never arm or disarm."""
    return value if type(value) is bool else None


# --- enforcement-check 20261228 -------------------------------------------
# C-2 arming verdict / enforcement spec residual shapes: garbage action
# rows read ARMED healthy, evil containers crashed the pure verdict,
# secret/giant snapshot text echoed, fullwidth spec tokens failed loud
# while tier judgement folds them, and a lower/fullwidth tier silently
# disarmed is_enforced.  Judgement stays here (sole authority).


_SECRET_MARKERS = (
    "sk-", "ghp_", "github_pat_", "akia", "xoxb-", "xoxp-",
    "-----begin", "bearer ", "password=", "passwd=", "api_key=",
    "apikey=", "secret=", "token=",
)


def _unsafe_echo_text(text: str) -> bool:
    lowered = text.lower()
    if any(marker in lowered for marker in _SECRET_MARKERS):
        return True
    for ch in text:
        category = _unicodedata.category(ch)
        if category[0] == "C" or category in ("Zl", "Zp", "Me"):
            return True
    return False


def judged_enforced_actions(value: Any) -> tuple:
    """Exact bounded deduped kernel action names, else ``()``.

    Only exact list/tuple rows count; each entry must be an exact
    dotted action name (``capability.retire`` shape).  Garbage,
    secret-shaped, bidi, non-string or evil-iterable rows never read
    as armed, and duplicates never inflate the count.
    """
    if type(value) not in (list, tuple):
        return ()
    judged: list = []
    seen: set = set()
    for entry in value[:256]:
        name = action_name_or_none(entry)
        if name is None or "." not in name:
            continue
        segments = name.split(".")
        if any(not seg or seg[0] in "-_" or seg[-1] in "-_"
               for seg in segments):
            continue
        if _unsafe_echo_text(name):
            continue
        if name not in seen:
            seen.add(name)
            judged.append(name)
    return tuple(judged)


def enforcement_text_echo(value: Any, cap: int, fallback: str) -> str:
    """Bounded safe echo of snapshot text; unsafe reads ``fallback``."""
    if type(value) is not str or not value.strip():
        return fallback
    if _unsafe_echo_text(value):
        return fallback
    cleaned = " ".join(value.split())
    return cleaned[:cap] if cleaned else fallback


def spec_token_normalized(token: Any) -> Optional[str]:
    """NFKC-folded exact spec token or None (fullwidth folds, hooks no)."""
    if type(token) is not str:
        return None
    folded = _unicodedata.normalize("NFKC", token).strip()
    return folded or None


def spec_echo(spec: Any) -> str:
    """Known-shape spec echo for dashboards; raw env text never rides.

    Tokens that fold to a tier name or dotted action name echo in
    folded form; anything else (secret-shaped, bidi, garbage) reads
    ``<invalid>`` so the misconfiguration stays visible without
    leaking the raw value.
    """
    tokens = spec_tokens_or_none(spec)
    if tokens is None:
        return "<invalid>" if spec else ""
    echoed: list = []
    for token in tokens[:32]:
        folded = spec_token_normalized(token)
        if folded is None or _unsafe_echo_text(folded):
            return "<invalid>"
        upper = folded.upper()
        if upper in RISK_TIER_VALUES:
            echoed.append(upper)
        elif judged_enforced_actions([folded.lower()]):
            echoed.append(folded.lower())
        else:
            return "<invalid>"
    return ",".join(echoed)[:512]


def judged_authority_mode(value: Any) -> Optional[str]:
    """``full``/``standard`` judged folded, else None (display axis)."""
    folded = spec_token_normalized(value)
    if folded is None:
        return None
    lowered = folded.lower()
    return lowered if lowered in ("full", "standard") else None
