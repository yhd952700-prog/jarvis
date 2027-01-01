"""Plugin shape judgement sole authority (plugin-check 20261226).

Plugin registries (kernel index, ``src.plugins`` registry/manager)
read stored/caller shapes at the exact point where a wrong reading
crashes startup, splits a bare capability string into single
characters, or lets a stored ``"false"`` auto-start a plugin. This
module only judges shapes, fail-closed: text is never str()-ified
from containers, a bare string is never a capability list, safety
flags are on only for the real ``True``, and bad stored rows are
skipped/cleaned instead of poisoning the whole registry. Whether a
plugin may activate stays with the kernel/gateway gates.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES

import itertools
import keyword
import math
import re
import unicodedata
from typing import Any, Optional
from src.common.policy_value import has_substance
from src.common.policy_value import WINDOWS_RESERVED_STEMS
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
from src.common.policy_value import NEWLINE_TAB_CHARS
from src.common.policy_value import BINARY_FLAG_VALUES
judged_plugin_space = _failure_space_or_none
judged_plugin_method = _failure_method_or_none
judged_plugin_params = _failure_params_judged
plugin_error_parts = _fallback_error_parts

MAX_LABEL = 128
MAX_ID = 200
MAX_TEXT = 2000
MAX_CAPABILITIES = 128

_SCOPES = {f"L{i}" for i in range(8)}


def _secret_shaped(text: str) -> bool:
    from src.common.redaction import contains_secret
    if contains_secret(text):
        return True
    # plugin-check-g: whitespace/combining-split secrets
    # (``sk- <token>``) bypassed the exact scan.
    compact = "".join(
        ch for ch in text if not ch.isspace()
        and unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES)
    return compact != text and contains_secret(compact)


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _cap(high: Any, default: int, ceiling: int = 2000) -> int:
    # plugin-check-f: a garbage cap crashed the judgement and an
    # astronomical cap widened it; caps are exact bounded ints.
    if type(high) is not int or type(ceiling) is not int:
        return default
    return min(max(high, 1), ceiling)


def _invisible(ch: str, *, body: bool = False) -> bool:
    # plugin-check-f: Zl/Zp line/paragraph separators, CGJ and
    # variation selectors split one visual name into shadow
    # identities (Mn/Z categories the old C-only check missed);
    # ZWNJ/ZWJ keep legitimate name/emoji use, body text keeps
    # variation selectors and newline/tab.
    if ch in JOINER_CHARS:
        return False
    if body is True and ch in NEWLINE_TAB_CHARS:
        return False
    if ch == "\u034f":
        return True
    # plugin-check-g: noncharacters rode body text.
    if "\ufdd0" <= ch <= "\ufdef" or ord(ch) & 0xFFFE == 0xFFFE:
        return True
    if body is not True and ("\ufe00" <= ch <= "\ufe0f"
                             or "\U000e0100" <= ch <= "\U000e01ef"):
        return True
    if body is True:
        return unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
    return unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES


def _clean(value: Any, high: int) -> Optional[str]:
    # plugin-check-e: exact str only -- an evil subclass strip()
    # forged a secret-shaped label/id; secret-shaped text itself
    # never rides as a name/id/capability.  Length is judged
    # before any copy so a giant string is refused cheaply.
    high = _cap(high, MAX_LABEL)
    if type(value) is not str or len(value) > high + 100000:
        return None
    # plugin-check-g: NBSP/ideographic/multi-space spellings
    # were shadow identities; canonical whitespace, and a pure
    # combining/ZWJ/punctuation name has no substance.  Heavy
    # padding around a legal name is not a refusal.
    if any(_invisible(ch) for ch in value):
        return None
    text = " ".join(unicodedata.normalize("NFC", value).split())
    if not text or len(text) > high or not _has_substance(text):
        return None
    if any(_invisible(ch) for ch in text):
        return None
    if _secret_shaped(text):
        return None
    return text


def label_or_none(value: Any, high: int = MAX_LABEL) -> Optional[str]:
    """Single-line bounded label (name/version/kernel type)."""
    return _clean(value, high)


def plugin_id_or_none(value: Any) -> Optional[str]:
    """Plugin id: bounded, no whitespace/control, no path traversal."""
    text = _clean(value, MAX_ID)
    if text is None or any(ch.isspace() for ch in text):
        return None
    # plugin-check-f: percent-encoded traversal, Windows
    # reserved names and trailing dots ride as ids (a colon
    # stays: namespaced ids like ``memory:p:1.0.0`` are real).
    if text.startswith((".", "/", "\\", ":")) or ".." in text \
            or any(ch in text for ch in '/\\%<>"|?*') \
            or text.endswith((".", ":")) or "::" in text:
        return None
    # plugin-check-g: ``CON:foo`` ADS, COM0 and superscript
    # ``con¹.txt`` reserved spellings rode as ids.
    stem = re.split(r"[.:]", text, maxsplit=1)[0].strip().upper()
    stem = stem.translate(str.maketrans("¹²³", "123"))
    if stem in WINDOWS_RESERVED_STEMS:
        return None
    return text


def module_path_or_none(value: Any) -> Optional[str]:
    """Dotted import path; garbage never reaches importlib."""
    text = _clean(value, MAX_ID)
    if text is None or text.startswith(".") or ".." in text:
        return None
    parts = text.split(".")
    # plugin-check-f: digit/hyphen-start and keyword parts are
    # not importable module names; internal hyphens keep working.
    if any(not part or keyword.iskeyword(part)
           or not (part[0].isalpha() or part[0] == "_")
           or not (part[-1].isalnum() or part[-1] == "_")
           or not all(ch.isalnum() or ch in "_-" for ch in part)
           for part in parts):
        return None
    return text


def scope_or_none(value: Any) -> Optional[str]:
    """L0-L7 scope, case/whitespace-normalised; garbage reads None."""
    if type(value) is not str or len(value) > 16:
        return None
    # plugin-check-g: a shadow spelling (``L1``+ZWSP) reads
    # its true scope, never a different one.
    scope = "".join(ch for ch in value.strip()
                    if unicodedata.category(ch) != "Cf").upper()
    return scope if scope in _SCOPES else None


def capabilities_or_none(value: Any) -> Optional[list]:
    """Write surface: a real list/tuple/set of labels, deduped.

    A bare string is rejected whole -- ``"readwrite"`` must never
    become single-character capabilities.
    """
    if type(value) not in (list, tuple, set, frozenset):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    out: list = []
    for item in value:
        label = label_or_none(item, 64)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def capabilities_or_empty(value: Any) -> list:
    """Read surface: valid entries only; bare string reads empty."""
    if type(value) not in (list, tuple, set, frozenset):
        return []
    out: list = []
    # plugin-check-f: islice, never materialise a giant set/list.
    for item in itertools.islice(value, MAX_CAPABILITIES):
        label = label_or_none(item, 64)
        if label is not None and label not in out:
            out.append(label)
    return out


def _judged_dict(value: Any) -> Optional[dict]:
    # plugin-check-e: exact dict only (evil get() forged rows),
    # bounded judged copy -- secret keys/values dropped, cycles
    # and garbage neutral, so metadata can never persist a
    # secret or crash the registry index save.
    if type(value) is not dict:
        return None
    from src.common.log_value import judged_jsonable
    cleaned = judged_jsonable(
        value, redact=lambda t: "" if _secret_shaped(t) else t)
    return cleaned if type(cleaned) is dict else None


def dict_or_none(value: Any) -> Optional[dict]:
    """None means unset ({}); a non-dict container is garbage."""
    if value is None:
        return {}
    return _judged_dict(value)


def dict_or_empty(value: Any) -> dict:
    return _judged_dict(value) or {}


def text_or_empty(value: Any, high: int = MAX_TEXT) -> str:
    """Stored text: strings only, bounded; containers read empty."""
    if type(value) is not str:
        return ""
    high = _cap(high, MAX_TEXT, ceiling=20000)
    # plugin-check-f: slice before normalising so a giant stored
    # string is never whole-scanned; ESC/Zl control text refuses.
    text = unicodedata.normalize("NFC", value[:high])[:high]
    if any(_invisible(ch, body=True) for ch in text):
        return ""
    if text.strip() and not _has_substance(text) and any(
            unicodedata.category(ch) in NONSPACING_ENCLOSING_MARK_CATEGORIES
            or ch in JOINER_CHARS for ch in text):
        return ""
    if _secret_shaped(text):
        return ""
    return text


def label_or_empty(value: Any, high: int = MAX_LABEL) -> str:
    return label_or_none(value, high) or ""


def _exact_row(value: Any) -> Optional[dict]:
    # plugin-check-g: an evil str-subclass key ran its eq hook
    # on dict lookup; only exact str keys, bounded scan.
    if type(value) is not dict or len(value) > 10000:
        return None
    if any(type(key) is not str for key in value):
        return None
    return value


def tools_or_empty(value: Any) -> list:
    """Declared tools read surface: dict rows with a real name only.

    A bare string is never split into single-character tools and
    container name/description never rides to the frontend.
    """
    if type(value) not in (list, tuple):
        return []
    out: list = []
    for item in itertools.islice(value, MAX_CAPABILITIES):
        item = _exact_row(item)
        if item is None:
            continue
        name = label_or_none(item.get("name"), 64)
        if name is None or any(t["name"] == name for t in out):
            continue
        out.append({"name": name,
                    "description": text_or_empty(item.get("description"))})
    return out


def tool_names_or_empty(value: Any) -> set:
    return {tool["name"] for tool in tools_or_empty(value)}


def permissions_or_empty(value: Any, allowed: Any) -> list:
    """Declared permissions: allowed labels only, bare string empty."""
    allowed_set = {label for a in itertools.islice(allowed, 10000)
                   if (label := label_or_none(a, 64)) is not None} \
        if type(allowed) in (list, tuple, set, frozenset) else set()
    return [p for p in capabilities_or_empty(value) if p in allowed_set]


def vault_ref_or_none(value: Any) -> Optional[Any]:
    """Public vault_ref: only the declared reference fields ride.

    Extra/container fields (a stored secret included) never reach
    the frontend; garbage reads None.
    """

    def _one(item: Any) -> Optional[dict]:
        item = _exact_row(item)
        if item is None:
            return None
        # plugin-check-f: entry/field delegate the vault sole
        # authority (traversal entry and garbage field rode);
        # inject_as is a plain parameter identifier, never
        # ``PATH=/tmp`` or a spaced name.
        from src.common.vault_value import vault_field_name, vault_id
        entry = vault_id(item.get("entry_id"))
        field = vault_field_name(item.get("field"))
        raw_inject = item.get("inject_as")
        inject = raw_inject.strip() if type(raw_inject) is str else ""
        if not entry or "/" in entry or "\\" in entry \
                or ".." in entry or not field \
                or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",
                                    inject) \
                or inject == "vault_ref" or inject.startswith("__"):
            return None
        return {"entry_id": entry, "field": field, "inject_as": inject}

    if type(value) is dict:
        return _one(value)
    if type(value) in (list, tuple) and value:
        refs = [_one(item) for item in itertools.islice(value, 8)]
        if not all(ref is not None for ref in refs):
            return None
        # plugin-check-g: inject names land in env names, so
        # case variants collide (gateway checked separately).
        injects = [ref["inject_as"].lower() for ref in refs]
        if len(set(injects)) != len(injects):
            return None
        return refs
    return None


# --- plugin list dual-engine adapter judgement (plugin-check-d) ---
# Envelope/build/unwrap/client/sidecar/judge shapes for the
# plugin-list visibility core; delegates failure_value, no copy.


true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def plugin_list_plan_or_none(value: Any, count: Any) -> Optional[dict]:
    """TS plugin-list verdict refill judgement; garbage reads None.

    Only the shape the TS core really emits crosses: visible
    indices are true ints in range, unique, total is their count,
    hidden is the remainder, active is a true count within total.
    A negative index must never wrap, counts must never lie.
    """
    value = _exact_row(value)
    if value is None or set(value) != {
            "visible_indices", "total", "active", "hidden"}:
        return None
    if type(count) is not int or count < 0:
        return None
    indices = value.get("visible_indices")
    if type(indices) is not list or len(indices) > count:
        return None
    seen = set()
    for index in indices:
        if type(index) is not int \
                or index < 0 or index >= count or index in seen:
            return None
        seen.add(index)
    total = value.get("total")
    active = value.get("active")
    hidden = value.get("hidden")
    for number in (total, active, hidden):
        if type(number) is not int:
            return None
    if total != len(indices) or hidden != count - len(indices) \
            or active < 0 or active > total:
        return None
    return {"visible_indices": list(indices), "total": total,
            "active": active, "hidden": hidden}


def _instance_field(value: Any, name: str) -> Any:
    """Stored field only: instance __dict__, else a plain class
    attribute.  Property/descriptor hooks never run, so a fake
    result cannot forge ACTIVE or secret text (plugin-check-e);
    real dataclass/SimpleNamespace/class-attr results still read.
    """
    fields = getattr(value, "__dict__", None)
    if type(fields) is dict and name in fields:
        return fields[name]
    for klass in type(value).__mro__:
        raw = vars(klass).get(name, None)
        if raw is not None:
            if hasattr(raw, "__get__"):
                return None
            return raw
    return None


def activation_result_ok(value: Any, plugin_id: Any) -> bool:
    """activation-check-b: a plugin activation result is success
    only when it is the same plugin, really ACTIVE.

    The gateway returned HTTP 200 success-shaped bodies for a
    FAILED result (raw error riding), a garbage dict (empty
    fields), another plugin's result and an evil-eq status.
    Exact plugin_id match and an exact enum/str ``active``
    status only; anything else is a neutral failure.
    """
    from enum import Enum

    judged_id = plugin_id_or_none(plugin_id)
    if judged_id is None or value is None:
        return False
    # plugin-check-e: instance __dict__ only -- a property hook
    # faked ACTIVE, and an evil-eq enum value faked "active".
    raw_id = _instance_field(value, "plugin_id")
    if plugin_id_or_none(raw_id) != judged_id:
        return False
    status = _instance_field(value, "status")
    if type(status) is str:
        # plugin-check-g: shadow spelling reads its true status.
        cleaned = "".join(
            ch for ch in status.strip()
            if unicodedata.category(ch) != "Cf").lower()
        return cleaned == "active"
    return (isinstance(status, Enum)
            and type(status.value) is str
            and status.value == "active")


def translate_result_or_none(value: Any) -> Optional[dict]:
    """activation-check: translate plugin result shape.

    The gateway activation endpoint returned result fields raw:
    container source text rode its repr (secret included), a
    100k translated text and NaN confidence crossed, and
    from_cache="false" read as a cache hit.  Only the exact
    emitted shape crosses; garbage reads None (neutral 503).
    """

    def _text(field: str, high: int) -> Optional[str]:
        raw = _instance_field(value, field)
        if type(raw) is not str or not raw.strip() or len(raw) > high:
            return None
        if any(_invisible(ch, body=True) for ch in raw):
            return None
        if not _has_substance(raw):
            return None
        if _secret_shaped(raw):
            return None
        return raw

    def _language(field: str, *, source: bool) -> Optional[str]:
        # Delegate translate authority (language-check
        # 2026-12-28): local regex returned ZH_cn verbatim,
        # read fullwidth garbage, let target "auto" ride.
        from src.common.translate_value import (
            translate_source_or_none, translate_target_or_none)

        raw = _instance_field(value, field)
        judge = (translate_source_or_none if source
                 else translate_target_or_none)
        return judge(raw)

    source_text = _text("source_text", 5000)
    translated_text = _text("translated_text", 20000)
    source_language = _language("source_language", source=True)
    target_language = _language("target_language", source=False)
    confidence = _instance_field(value, "confidence")
    from_cache = _instance_field(value, "from_cache")
    # plugin-check-f: a giant-int confidence crashed isfinite;
    # empty/bidi text and garbage languages rode as success.
    if type(confidence) is int:
        confidence_ok = confidence in BINARY_FLAG_VALUES
    elif type(confidence) is float:
        confidence_ok = math.isfinite(confidence) \
            and 0.0 <= confidence <= 1.0
    else:
        confidence_ok = False
    if (source_text is None or translated_text is None
            or not source_language or not target_language
            or not confidence_ok
            or type(from_cache) is not bool):
        return None
    return {
        "source_text": source_text,
        "translated_text": translated_text,
        "source_language": source_language,
        "target_language": target_language,
        "confidence": float(confidence) + 0.0,
        "from_cache": from_cache,
    }


# --- DeepSeek Harness audit (queue 135, MIT design learned) ---
# dsh: everything-is-a-plugin on Cordis; a profile is a named
# composition of ordered bundles, patch layers replace whole
# rows by id (later wins), sandbox and approval are independent
# knobs, external plugins execute trusted host code, developer
# preview with breaking changes. Jarvis stricter: composition
# bound to a named Space, registered bundles with base first,
# patches can never remove the approval/sandbox/spend core
# rows, external install is code deployment (owner approval,
# exact pin, licence checked), full access never pairs with
# approval-never, garbage reads None and never boots.

CORE_ROWS = frozenset({"approval", "sandbox", "spend-cap"})
SANDBOX_MODES = frozenset({
    "read-only", "workspace-write", "danger-full-access",
})
APPROVAL_POLICIES = frozenset({"ask", "never"})
_PINNED_VERSION = re.compile(r"^\d+\.\d+\.\d+$")


def judged_plugin_composition(
        profile, space_id, bundles, patch_targets,
        patch_removes, external_plugins,
        owner_approved_external, sandbox_mode,
        approval_policy):
    """Plugin composition admission; garbage reads None."""
    if type(owner_approved_external) is not bool:
        return None
    if type(profile) is not str or type(space_id) is not str \
            or type(sandbox_mode) is not str \
            or type(approval_policy) is not str:
        return None
    for rows in (bundles, patch_targets, patch_removes,
                 external_plugins):
        if type(rows) not in (list, tuple):
            return None
    if any(type(b) is not str for b in bundles):
        return None
    if any(type(t) is not str
           for t in list(patch_targets) + list(patch_removes)):
        return None
    if any(type(e) is not dict for e in external_plugins):
        return None
    if not profile.strip() or not space_id.strip():
        return None
    if space_id == "*":
        return "refuse_wildcard_space"
    if not bundles:
        return "refuse_no_bundles"
    if len(bundles) > 32:
        return "refuse_too_many_bundles"
    if bundles[0] != "base":
        return "refuse_base_not_first"
    if len(set(bundles)) != len(bundles):
        return "refuse_duplicate_bundle"
    if any(not b.strip() or b == "*" for b in bundles):
        return "refuse_unregistered_bundle"
    touched = set(patch_targets) | set(patch_removes)
    if touched & CORE_ROWS:
        return "refuse_patch_removes_core"
    if external_plugins and not owner_approved_external:
        return "refuse_external_not_approved"
    for ext in external_plugins:
        name = ext.get("name")
        version = ext.get("version")
        licence = ext.get("licence_checked")
        if type(name) is not str or not name.strip() \
                or type(version) is not str \
                or type(licence) is not bool:
            return None
        if not _PINNED_VERSION.match(version):
            return "refuse_unpinned_external"
        if not licence:
            return "refuse_licence_unchecked"
    if sandbox_mode not in SANDBOX_MODES:
        return "refuse_unknown_sandbox"
    if approval_policy not in APPROVAL_POLICIES:
        return "refuse_unknown_approval"
    if sandbox_mode == "danger-full-access" \
            and approval_policy == "never":
        return "refuse_full_access_no_approval"
    return "boot"


def plugin_composition_may_boot(**kwargs) -> bool:
    return judged_plugin_composition(**kwargs) == "boot"
