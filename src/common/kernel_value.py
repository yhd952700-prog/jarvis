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
from src.common.policy_value import exact_bool_or_none as _exact_bool_or_none
from src.common.policy_value import RISK_LEVEL_NAMES as RISK_TIER_VALUES
from src.common.policy_value import SEPARATOR_ENCLOSING_MARK_CATEGORIES
exact_bool_or_none = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)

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

    from .path_value import filler_or_noncharacter

    if filler_or_noncharacter(text):
        return True

    for ch in text:
        category = unicodedata.category(ch)
        if category[0] == "C" or category in SEPARATOR_ENCLOSING_MARK_CATEGORIES:
            return True
    return bool(text) and unicodedata.category(text[0]).startswith("M")


def _secret_text(text: str) -> bool:
    from .session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # Spaced-token second identity (kernel-check-f): ``teacher
    # account:alice`` / ``team nu11`` rode safe_text/reason/echo
    # beside the bare identity while mascot detail text refused
    # it; judgement delegates to the mascot authority, prose
    # (``Alice Smith`` / ``read:docs guide``) keeps.
    from .mascot_value import _space_token_identity_refused

    if _space_token_identity_refused(text):
        return True
    # Separator-split markers (s.k- / s_k- / sk/-) are the same
    # secret with punctuation threaded through it.
    squashed = "".join(
        ch for ch in text if ch not in "._/@#+=~%\u00b7")
    squashed = squashed.replace("--", "-")
    if squashed != text and secret_shaped_text(squashed):
        return True
    # Encoded / Unicode-hyphen secret is the same secret
    # (kernel-check-e): %73k- / sk&#45; / sk<U+2010> rode
    # safe_text/reason echoes.  Decoding delegates to the
    # protocol authority, no second decoder.
    from .protocol_value import decoded_identity_text

    decoded = decoded_identity_text(text)
    for ch in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d":
        decoded = decoded.replace(ch, "-")
    return decoded != text and secret_shaped_text(decoded)


def _reason_ok(value: Any) -> bool:
    return (type(value) is str and len(value) <= 4096
            and not _unsafe_glyph(value)
            and not _secret_text(value))


def _shadow_vocab(raw: Any, allowed: tuple) -> Optional[str]:
    """Wrapped/leet/dot-slash vocabulary word or None.

    ``【paused】`` / ``pau5ed`` / ``H1GH`` read garbage/None
    while lifecycle/role faces read the true word, so a stored
    shadow ``paused`` lost its state and a shadow ``HIGH``
    silently disarmed enforcement (kernel-check-f).  Shadow
    spelling delegates to retention ``shadow_word`` (1 folds
    l/i); spaced text and encoded residue stay garbage.
    """
    if type(raw) is not str or len(raw) > 64:
        return None
    stripped = raw.strip()
    if not stripped or any(ch.isspace() for ch in stripped) \
            or any(ch in "%&" for ch in stripped) \
            or _unsafe_glyph(stripped) \
            or any(ch.isalpha() and not ch.isascii()
                   for ch in stripped):
        return None
    from .retention_value import shadow_word

    for shadow in (shadow_word(stripped),
                   shadow_word(stripped.replace("1", "i"))):
        if shadow in allowed:
            return shadow
    return None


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
    if type(value) is str:
        return _shadow_vocab(value, LIFECYCLE_VALUES) or ""
    raw = None
    try:
        raw = vars(value).get("value")
    except Exception:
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
            raw, LIFECYCLE_VALUES) \
            or _shadow_vocab(raw, LIFECYCLE_VALUES) or ""
    return ""


def kernel_name_or_none(value: Any) -> Optional[str]:
    """Exact kernel name or None; containers never hash/repr.

    Namespace/reserved/Windows-alias/shadow spellings are a second
    identity beside the bare kernel name, never a kernel name:
    ``agent:audit`` / ``CON`` / fullwidth / case / invisible /
    encoded / secret shapes refuse.  Edge punctuation and
    injection characters (``.audit`` / ``(audit)`` / ``audit;rm``
    / ``audit x``) pose beside the bare name the same way
    (kernel-check-d); identity shape/edge judgement delegates to
    principal_names, the charset is letters/digits with internal
    ``-``/``_`` only.  Cafe/Chinese names keep.
    """
    if type(value) is not str or not value or len(value) > 128 \
            or value != value.strip():
        return None
    import unicodedata

    from .path_value import _windows_alias_stem, mixed_homoglyph
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity,
    )

    if unicodedata.normalize("NFKC", value) != value \
            or value.casefold() != value \
            or _unsafe_glyph(value) or mixed_homoglyph(value) \
            or reserved_principal_identity(value) \
            or _windows_alias_stem(value) \
            or identity_shape_refused(value) \
            or identity_edge_refused(value) \
            or not all(ch.isalnum() or ch in "-_" for ch in value) \
            or not value[0].isalnum() or not value[-1].isalnum() \
            or _secret_text(value):
        return None
    return value


def target_class_name_or_none(target_class: Any) -> Optional[str]:
    """Judged target class name or None; evil metaclass hooks and
    secret-shaped class names never echo (kernel-check-d)."""
    if not isinstance(target_class, type):
        return None
    try:
        name = target_class.__name__
    except Exception:
        return None
    if type(name) is not str or not name or len(name) > 128 \
            or _unsafe_glyph(name) or _secret_text(name):
        return None
    return name


def _var_name_ok(value: Any) -> bool:
    """Private-var name shape: bounded identifier, never a keyword
    or dunder (resetting ``__dict__`` would corrupt the module),
    never secret-shaped (kernel-check-d)."""
    import keyword

    return (
        type(value) is str and 0 < len(value) <= 128
        and value.isidentifier() and not keyword.iskeyword(value)
        and not (value.startswith("__") and value.endswith("__"))
        and not _unsafe_glyph(value)
        and not _secret_text(value)
    )


def entry_fields_ok(name: Any, target_class: Any, module: Any,
                    var_name: Any, accessor: Any,
                    reason: Any) -> bool:
    """Direct-construction shape for a registry entry."""
    return (
        kernel_name_or_none(name) is not None
        and target_class_name_or_none(target_class) is not None
        and (module is None or isinstance(module, types.ModuleType))
        and (var_name is None or _var_name_ok(var_name))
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
        if need_target and target_class_name_or_none(
                entry.target_class) is None:
            return False
    except Exception:
        return False
    return True


def judged_entries(rows: Any, *, need_target: bool = False) -> list:
    """Bounded judged registry rows, first name wins.

    A tampered registry (duplicate ``audit`` row overwriting the
    real snapshot row, garbage container, unbounded row list)
    must not shadow the real kernel or burn the observability
    surface (kernel-check-d): exact list/tuple only, bounded
    scan collecting judged rows to a cap, later duplicates of a
    judged name ignored.
    """
    if type(rows) not in (list, tuple):
        return []
    judged: list = []
    seen: set = set()
    for entry in rows[:10000]:
        if len(judged) >= 256:
            break
        if not entry_shape_ok(entry, need_target=need_target):
            continue
        if entry.name in seen:
            continue
        seen.add(entry.name)
        judged.append(entry)
    return judged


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
    if type(text) is not str or len(text) > 1_000_000:
        return "invalid"
    cleaned = "".join(ch if ch.isprintable() else " " for ch in text)
    # Judge the stripped text that can actually echo: a secret
    # hiding behind 9000 spaces of prefix rode past the old
    # head-only check once strip pulled it into the cap window
    # (kernel-check-d).
    stripped = cleaned.strip()
    if _unsafe_glyph(stripped[:8192]):
        return "invalid"
    if _secret_text(stripped[:8192]):
        return "invalid"
    return stripped[:cap]


#: Risk tier values (mirrors RiskTier values; plain strings so this
#: module never imports the kernel layer).


def action_name_or_none(value: Any) -> Optional[str]:
    """Exact kernel action name or None; subclasses never hash/eq.

    Edge/empty segments (``.capability.retire`` /
    ``capability..retire`` / ``capability.-retire``) are a second
    identity beside the canonical dotted name (kernel-check-d);
    identity shape/edge judgement delegates to principal_names.
    """
    if type(value) is not str or not value or len(value) > 128:
        return None
    if value != value.strip():
        return None
    if not value.isascii() or value.casefold() != value:
        return None
    if not all(ch.isalnum() or ch in "._-" for ch in value):
        return None
    segments = value.split(".")
    if any(not seg or not seg[0].isalnum() or not seg[-1].isalnum()
           for seg in segments):
        return None
    from .path_value import _windows_alias_stem
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity,
    )

    # Exact action identifiers are not labelled text: the broad
    # secret-text judgement refused the registered
    # ``policy.register_rule`` / ``policy.unregister_rule``
    # actions and crashed kernel import (kernel-check-f
    # baseline); secret judgement still runs when a secret /
    # labelled fragment is present.
    _fragments = ("sk-", "ghp_", "github", "akia", "xox",
                  "bearer", "password", "passwd", "secret",
                  "credential", "private", "api_key", "apikey",
                  "bank", "pin_code", "magic", "credit")
    if (any(fragment in value for fragment in _fragments)
            and _secret_text(value)) \
            or reserved_principal_identity(value) \
            or identity_shape_refused(value) \
            or identity_edge_refused(value):
        return None
    if any(_windows_alias_stem(seg) for seg in segments):
        return None
    # Shadow vocabulary / leet-reserved segment (kernel-check-f):
    # ``h.igh`` / ``p.aused`` counted as an armed action beside
    # the tier/lifecycle word, ``nu11.retire`` beside the bare
    # reserved refusal; judgement delegates to retention/mascot.
    from .mascot_value import _leet_reserved
    from .retention_value import shadow_word

    vocab = LIFECYCLE_VALUES + tuple(
        tier.lower() for tier in RISK_TIER_VALUES) \
        + ("full", "standard")
    if shadow_word(value) in vocab \
            or shadow_word(value.replace("1", "i")) in vocab:
        return None
    if any(any(ch.isdigit() for ch in seg) and _leet_reserved(seg)
           for seg in segments):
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
    judged = canonical_enum_folded_or_none(
        value, RISK_TIER_VALUES, upper=True)
    if judged:
        return judged
    # Enum-shaped raw already judged above; shadow spelling of
    # an exact string reads the true tier (kernel-check-f).
    from .enum_value import enum_raw_or_none

    raw = enum_raw_or_none(value)
    if type(raw) is str:
        import unicodedata

        shadow = _shadow_vocab(
            unicodedata.normalize("NFKC", raw),
            tuple(tier.lower() for tier in RISK_TIER_VALUES))
        return shadow.upper() if shadow else None
    return None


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
    if _unsafe_glyph(text) or _secret_text(text):
        return True
    lowered = text.lower()
    if any(marker in lowered for marker in _SECRET_MARKERS):
        return True
    for ch in text:
        category = _unicodedata.category(ch)
        if category[0] == "C" or category in SEPARATOR_ENCLOSING_MARK_CATEGORIES:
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
    for entry in value[:10000]:
        if len(judged) >= 256:
            break
        name = action_name_or_none(entry)
        if name is None or "." not in name:
            continue
        if _unsafe_echo_text(name):
            continue
        if name not in seen:
            seen.add(name)
            judged.append(name)
    return tuple(judged)


def enforcement_text_echo(value: Any, cap: int, fallback: str) -> str:
    """Bounded safe echo of snapshot text; unsafe reads ``fallback``."""
    if type(cap) is not int:
        return fallback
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
        return "<invalid>" if spec is not None and not (type(spec) is str and not spec) else ""
    echoed: list = []
    for token in tokens[:32]:
        folded = spec_token_normalized(token)
        if folded is None or _unsafe_echo_text(folded):
            return "<invalid>"
        tier = risk_tier_or_none(folded)
        if tier is not None:
            token_echo = tier
        elif judged_enforced_actions([folded.lower()]):
            token_echo = folded.lower()
        else:
            return "<invalid>"
        # Shadow duplicates (HIGH / fullwidth high) echo once,
        # matching the deduped enforced set (kernel-check-d).
        if token_echo not in echoed:
            echoed.append(token_echo)
    return ",".join(echoed)[:512]


def judged_authority_mode(value: Any) -> Optional[str]:
    """``full``/``standard`` judged folded, else None (display axis)."""
    folded = spec_token_normalized(value)
    if folded is None:
        return None
    lowered = folded.lower()
    if lowered in ("full", "standard"):
        return lowered
    return _shadow_vocab(folded, ("full", "standard"))
