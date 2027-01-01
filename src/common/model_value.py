"""Model registry shape judgement (model-check 20261227).

Sole authority; text delegates catalog_value, money delegates
money_amount.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_PREFIXES

import math
import unicodedata
from datetime import datetime, timedelta, timezone
from itertools import islice
from typing import Any, Optional

from src.common.catalog_value import label_or_none
from src.common.money_amount import finite_nonnegative
from src.common.session_value import secret_shaped_text
from src.common.principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDENTITIES  # sole authority (ci-guard-value-cluster31)
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import KIND_VALUE_KEYS
from src.common.policy_value import SPACE_JOINER_CHARS
from src.common.policy_value import FLOAT_CLASS_NAMES
from src.common.policy_value import CORNER_BRACKET_PAIR
from src.common.policy_value import CURLY_BRACKET_PAIR
from src.common.policy_value import GUILLEMET_PAIR
from src.common.policy_value import PARENTHESIS_PAIR
from src.common.policy_value import SQUARE_BRACKET_PAIR
judged_model_method = _failure_method_or_none

REGISTRY_STATUSES = ("active", "deprecated", "disabled")


def _label(v: Any, cap: int, *, allow_reserved: bool = False) -> Optional[str]:
    """Exact bounded label (model-check-e): an evil str subclass
    strip() fabricated an identity, secret-shaped and Zl/Zp text
    rode into the registry, and megabyte padding was scanned
    whole before the length check. Raw length first, secret and
    unsafe categories refused; catalog_value stays the shape
    delegate for the cleaned text."""
    if type(v) is not str or type(cap) is not int \
            or len(v) > cap + 1024:
        return None
    # Bare email identity (model-check-k): alice@example.com
    # read no identity (secret shape), contradicting the
    # principal-check-o / model-check-j keep list; a bare
    # email is PII, not a credential. Labelled email still
    # refuses below.
    import re
    bare = unicodedata.normalize("NFKC", v).strip()
    if len(bare) <= cap and re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            bare):
        return bare
    x = label_or_none(v, cap, allow_reserved=allow_reserved)
    if x is None:
        return None
    # model-check-f: Zs variants (NBSP / ideographic space) are
    # one identity, not shadow models; noncharacters and
    # base-less marks/ZWJ never ride as a label, and a secret
    # split by a space still reads secret-shaped compacted.
    x = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in x).split())
    if not x or secret_shaped_text(x) \
            or secret_shaped_text(x.replace(" ", "")):
        return None
    # Entity/percent split secret (model-check-i):
    # &#115;k-... / %73k-... rode text/params while the
    # discovery face already judged decoded copies; delegate
    # that one secret judgement, never a local copy.
    from src.common.discovery_value import _secret_shaped
    if _secret_shaped(x):
        return None
    if any(unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
           or 0xFDD0 <= ord(ch) <= 0xFDEF
           or ord(ch) & 0xFFFE == 0xFFFE for ch in x):
        return None
    if all(unicodedata.category(ch).startswith("M")
           or ch in SPACE_JOINER_CHARS for ch in x):
        return None
    # Overlay identity (model-check-k): a combining-overlay
    # spelling rode id/owner/provider/label beside the bare
    # name; judgement delegates the principal authority.
    # Combining accents (cafe\u0301) keep.
    from src.common.principal_names import overlay_mark_refused
    if overlay_mark_refused(x):
        return None
    # Labelled PII / synonym-secret value (model-check-l):
    # 身份证号-<number> / magic_link-<value> rode label/id/
    # tags while the tag face already refused; separator-
    # folded copies delegate to the redaction / joined-secret
    # authorities. Bare topic words (magic_link) keep; bare
    # email returned above.
    from src.common.redaction import pii_violations
    from src.common.retention_value import _joined_secret
    for copy in {x, x.replace("-", " "), x.replace("-", "：")}:
        if pii_violations(copy) or _joined_secret(copy):
            return None
    return x


def _identity(v: Any) -> Optional[str]:
    """Identity label (model-check-g): reserved sentinel /
    role spellings posed as a model or owner identity beside
    the real one; free text and tags keep ordinary words."""
    x = _label(v, 500)
    if x is None:
        return None
    squashed = x.casefold().replace(" ", "")
    if squashed in _RESERVED_IDENTITIES or squashed.startswith(
            RESERVED_SPACE_PREFIXES):
        return None
    # Injection separators (model-check-j): alice;bob /
    # alice|bob / comma / ? / # posed beside the bare
    # identity (principal-check-n); email, llama3:8b and
    # openai/gpt-4 keep.
    if any(ch in x for ch in ";|,?#"):
        return None
    # Traversal identity (model-check-h): ../alice, a\\b and
    # a//b posed beside the bare id while provider/model
    # slash ids (openai/gpt-4) are legitimate single segments.
    if "\\" in x or any(seg in EMPTY_DOT_SEGMENTS
                        for seg in x.split("/")):
        return None
    # Edge punctuation (model-check-i): .alice / -alice /
    # (alice) / _alice / a..b posed beside the bare identity
    # (discovery/binding faces already refuse); segments
    # start/end alphanumeric, llama3:8b / café / email keep.
    from src.common.discovery_value import _edge_punctuation
    if _edge_punctuation(x):
        return None
    return x


def model_id_or_none(v: Any) -> Optional[str]:
    return _identity(v)


def model_label_or_none(v: Any) -> Optional[str]:
    return _label(v, 500)


def _folded_status(v: Any) -> Optional[str]:
    x = _label(v, 50)
    if x in REGISTRY_STATUSES:
        return x
    if type(v) is str and len(v) <= 200:
        # Homoglyph shadow (model-check-i): disаbled with a
        # Cyrillic а read None/active; judgement delegates to
        # the one principal shadow fold.
        from src.common.principal_names import (
            shadow_fold_text, strip_shadow_glyphs)
        folded = "".join(shadow_fold_text(
            strip_shadow_glyphs(_decoded(v))).split())
        if folded in REGISTRY_STATUSES:
            return folded
        # Wrapped/leet status (model-check-k): [disabled] /
        # disabled。 / dis4bled / d1sabled read unknown and
        # resurrected ACTIVE; shadow-word judgement delegates
        # the retention authority (1 reads l there, i here).
        from src.common.retention_value import shadow_word
        for cand in (v, v.replace("1", "i")):
            word = shadow_word(_decoded(cand))
            if word in REGISTRY_STATUSES:
                return word
    return None


def model_enum_or_none(value: Any, values: Any) -> Optional[str]:
    """Canonical enum spelling or None (model-check-i).

    Extended-registry tier/status/capability faces compared
    exact text, so ARCHIVED / fullwidth archived resurrected
    ACTIVE and VISION / text-generation read no capability.
    Judgement is the catalog squashed-key fold (shadow fold,
    separator/camel/fullwidth one spelling); garbage None.
    """
    from src.common.catalog_value import squashed_key
    if type(value) is not str or len(value) > 200 or type(values) not in (
            tuple, list, set, frozenset, dict):
        return None
    folded = squashed_key(_decoded(value))
    if not folded:
        return None
    # Leet enum (model-check-k): 4rchived / pr3mium / v1sion
    # read unknown (archived resurrected ACTIVE); shadow-word
    # judgement delegates the retention authority.
    from src.common.retention_value import shadow_word
    shadows = {shadow_word(_decoded(value)),
               shadow_word(_decoded(value.replace("1", "i")))}
    for canonical in values:
        if type(canonical) is str and (
                squashed_key(canonical) == folded
                or shadow_word(canonical) in shadows):
            return canonical
    return None


def model_status_or_active(v: Any) -> str:
    # Legacy garbage defaults active (judged contract), but a
    # recognizable shadow spelling ("disabled" + ZWSP,
    # "DISABLED", NBSP-padded) must never resurrect a disabled
    # model into routing (model-check-f).
    return _folded_status(v) or "active"


def model_status_or_none(v: Any) -> Optional[str]:
    # Same folding as or_active (model-check-g): a shadow
    # "disabled" read None here while routing read disabled,
    # so get_by_status/update_status disagreed with routing.
    return _folded_status(v)


def model_owner_or_none(v: Any) -> Optional[str]:
    return _identity(v)


def model_provider_or_none(v: Any) -> Optional[str]:
    # Provider is an identity, not free text (model-check-j):
    # alice;bob / null rode both registries under label/text
    # judgement; Azure OpenAI / AT&T keep.
    return _identity(v)


def _decoded(text: str) -> str:
    """Entity/percent/escape + QP decoding, one spelling.

    Decoding delegates to the protocol authority; QP is the
    one encoding it does not cover (model-check-j encoded
    vocabulary reads the true word, never resurrects active).
    """
    from src.common.protocol_value import decoded_identity_text
    if type(text) is not str or len(text) > 512:
        return text
    decoded = decoded_identity_text(text)
    if "=" in decoded:
        import re
        decoded = re.sub(
            r"=([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), decoded)
    return decoded


def model_version_or_default(v: Any) -> str:
    # Version is an identity (model-check-j): 1.0;evil / null
    # rode as a version; 1.0.0-beta+build keeps.
    if type(v) is not str or len(v) > 100:
        return "1.0.0"
    return _identity(v) or "1.0.0"


def model_datetime_or_none(v: Any) -> Optional[datetime]:
    """Exact bounded timestamp; aware values convert to UTC
    (never relabelled), future created/last-seen reads None."""
    if type(v) is not str or len(v) > 100:
        return None
    # Fullwidth digits fold like every other model field
    # (model-check-g); a shadow stamp read None beside it.
    text = unicodedata.normalize("NFKC", v).strip()
    if "T" not in text and " " not in text:
        return None  # a bare date is not a registry timestamp
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.year < 2000:
        return None  # ancient stamp pins stale/prune logic
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    else:
        try:
            parsed = parsed.astimezone(timezone.utc)
        except OverflowError:
            return None  # 9999 stamp, UTC out of range (a26)
    if parsed > datetime.now(timezone.utc) + timedelta(seconds=300):
        return None
    return parsed


def model_cost_or_default(v: Any, default: float) -> float:
    x = finite_nonnegative(v)
    if x is not None:
        return x
    # A garbage default (nan/negative/secret) must not ride back
    # as the cost when the stored value is unusable.
    judged = finite_nonnegative(default)
    return 0.0 if judged is None else judged


def _wrapped_key(text: str) -> bool:
    """Whole-string wrapped/tail-variant key (model-check-k):
    [vision] / «mmlu» / vision• posed beside the bare tag or
    benchmark and won first-wins; display text keeps brackets."""
    if len(text) >= 2 and (text[0], text[-1]) in (
            SQUARE_BRACKET_PAIR, PARENTHESIS_PAIR, CURLY_BRACKET_PAIR,
            GUILLEMET_PAIR, CORNER_BRACKET_PAIR):
        return True
    return text[-1:] in ("\u2022", "\u3002", "\u00b7")


def model_tags_or_empty(v: Any) -> list:
    if type(v) is str:
        x = _label(v, 200)
        return [x] if x and not _wrapped_key(x) else []
    if type(v) not in (list, tuple, set):
        return []
    out, seen = [], set()
    # Garbage prefix (model-check-i/j): junk rows hid the
    # real tag; wide bounded scan, capped collection.
    from src.common.catalog_value import squashed_key
    for item in islice(iter(v), 100000):
        if len(out) >= 100:
            break
        x = _label(item, 200)
        if x and _wrapped_key(x):
            continue
        # Shadow duplicate (model-check-h/j): Vision/VISION
        # and vis-ion each carried a copy; first wins.
        key = squashed_key(x) if x else ""
        if x and key not in seen:
            seen.add(key)
            out.append(x)
    return out


def model_benchmarks_or_empty(v: Any) -> dict:
    if type(v) is not dict:
        return {}
    out, seen = {}, set()
    from src.common.catalog_value import squashed_key
    for k, i in islice(iter(v.items()), 100000):
        if len(out) >= 100:
            break
        x = _label(k, 200)
        if not x or _wrapped_key(x) \
                or type(i) not in (int, float):
            continue
        if type(i) is int and i.bit_length() > 1024:
            continue
        # First normalized key wins (shadow spelling must not
        # overwrite a score); benchmark scores are nonnegative
        # and bounded (model-check-g: -0.0 normalized, an
        # astronomical score must not win best-model forever).
        if math.isfinite(i) and 0 <= i <= 10 ** 12 \
                and squashed_key(x) not in seen:
            seen.add(squashed_key(x))
            out[x] = float(i) + 0.0
    return out


def model_text_or_empty(v: Any) -> str:
    # Free text, not an identity (model-check-g): "null" is an
    # ordinary description word; identity faces refuse it.
    return _label(v, 2000, allow_reserved=True) or ""


def judged_model_space(value: Any) -> Optional[str]:
    """双引擎 model-pick 信封 Space：有界单 token，垃圾读 None。

    Wrapped/variant/namespace/leet-sentinel spellings
    ([alice] / alice•bob / subject:alice / gl0bal_legacy)
    rode beside the bare Space (model-check-l); judgement
    delegates the space authority. The global_legacy
    sentinel and a bare-email Space keep (space-check-f)."""
    if type(value) is str and value == "global_legacy":
        return "global_legacy"
    from src.common.space_value import space_id_or_none
    judged = space_id_or_none(value)
    if judged is not None:
        return judged
    if type(value) is str and len(value) <= 500:
        import re
        bare = unicodedata.normalize("NFKC", value).strip()
        if re.fullmatch(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                bare):
            return bare
    return None


def judged_model_params(value: Any) -> Optional[dict]:
    """真映射 params，secret 键丢弃；裸串/容器读 None。

    Secret-shaped values under innocent keys (nested too) fail
    the whole params closed instead of riding into IPC."""
    from src.common.failure_value import failure_params_or_none

    # Shadow duplicate keys on the raw row (model-check-i):
    # failure_params normalizes top-level keys first, so
    # a/ａ silently merged last-wins and alpha/аlpha both
    # rode; squashed-key duplicates refuse at every depth.
    from src.common.catalog_value import squashed_key
    # check-a47: cyclic raw params burned the 10k scan
    # budget squashing the same key; path cycle refuses
    # at once, shared DAG subtrees scan normally.
    stack, scanned = [(value, False)], 0
    path: set = set()
    while stack:
        node, exiting = stack.pop()
        if exiting:
            path.discard(id(node))
            continue
        scanned += 1
        if scanned > 10000:
            return None
        if type(node) is dict or type(node) is list:
            if id(node) in path:
                return None
            path.add(id(node))
            stack.append((node, True))
        if type(node) is dict:
            # Leet shadow duplicate (model-check-k): 4uthor /
            # auth0r beside author both rode; both leet
            # readings (1 as l and as i) judge.
            seen_keys = set()
            for k in node:
                if type(k) is not str or not squashed_key(k):
                    continue
                base = squashed_key(k)
                variants = {
                    base.translate(str.maketrans(
                        {"0": "o", "1": "l", "3": "e", "4": "a",
                         "5": "s", "7": "t", "@": "a", "$": "s"})),
                    base.translate(str.maketrans(
                        {"0": "o", "1": "i", "3": "e", "4": "a",
                         "5": "s", "7": "t", "@": "a", "$": "s"}))}
                if variants & seen_keys:
                    return None
                seen_keys |= variants
            stack.extend((sub, False) for sub in node.values())
        elif type(node) is list:
            stack.extend((sub, False) for sub in node)
    # Secret value under an innocent key (model-check-k):
    # failure_params now drops the row, so the whole params
    # read {} instead of failing closed (model-check-e/f/h/i
    # guards red on the baseline). Scan the raw shape first;
    # sensitive-key subtrees are dropped below, not judged.
    from src.common.privacy_value import _is_plaintext_field
    raw_stack = [value]
    while raw_stack:
        node = raw_stack.pop()
        if type(node) is dict:
            raw_stack.extend(
                val for k, val in node.items()
                if not (type(k) is str
                        and _is_plaintext_field(k)))
        elif type(node) is list:
            raw_stack.extend(node)
        elif type(node) is str:
            separators = " |./:\\u00b7\u2022\u30fb@#_+=~\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
            compact = "".join(
                ch for ch in node if ch not in separators
                and unicodedata.category(ch) != "Zs")

            def _folded(mark: str) -> str:
                out = []
                for ch in node:
                    if ch in separators:
                        if not out or out[-1] != mark:
                            out.append(mark)
                    else:
                        out.append(ch)
                return "".join(out)

            # Bare email value (model-check-l): author=
            # alice@example.com read None (secret shape),
            # contradicting the identity keep list; labelled
            # PII / synonym-secret values (身份证号-<number>,
            # magic_link-<value>) rode params. Delegate the
            # redaction / joined-secret authorities.
            import re as _re
            if _re.fullmatch(
                    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                    node.strip()):
                continue
            from src.common.redaction import pii_violations
            from src.common.retention_value import _joined_secret
            if any(pii_violations(copy) or _joined_secret(copy)
                   for copy in {node, node.replace("-", " "),
                                node.replace("-", "：")}):
                return None
            from src.common.discovery_value import _secret_shaped
            if _secret_shaped(node) \
                    or secret_shaped_text(node) \
                    or secret_shaped_text(compact) \
                    or secret_shaped_text(_folded("-")) \
                    or secret_shaped_text(_folded("_")):
                return None
    cleaned = failure_params_or_none(value)
    if cleaned is None:
        return None
    # Leet sensitive keys (passw0rd) survive failure_params and
    # then read secret-shaped in the scan below; drop sensitive
    # subtrees before scanning (same authority as the tail).

    def _drop_early(node: Any) -> Any:
        if type(node) is dict:
            return {k: _drop_early(val)
                    for k, val in node.items()
                    if not (type(k) is str
                            and _is_plaintext_field(k)
                            and not (k.casefold() == "value"
                                     and type(val) in (int, float)
                                     and type(val) is not bool))}
        if type(node) is list:
            return [_drop_early(val) for val in node]
        return node

    cleaned = _drop_early(cleaned)
    stack = [cleaned]
    while stack:
        node = stack.pop()
        if type(node) is str:
            # Separator-split secret (model-check-h): s.k- /
            # s@k- / ghp/. rode into IPC when only spaces were
            # compacted; same separator set as catalog labels.
            separators = " |./:\\·•・@#_+=~\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
            compact = "".join(ch for ch in node
                              if ch not in separators
                              and unicodedata.category(ch) != "Zs")

            def _folded(mark: str) -> str:
                out = []
                for ch in node:
                    if ch in separators:
                        if not out or out[-1] != mark:
                            out.append(mark)
                    else:
                        out.append(ch)
                return "".join(out)

            if node and unicodedata.category(node[0]).startswith("M"):
                return None
            import re as _re2
            if _re2.fullmatch(
                    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                    node.strip()):
                continue
            from src.common.discovery_value import _secret_shaped
            if _secret_shaped(node) \
                    or secret_shaped_text(node) \
                    or secret_shaped_text(compact) \
                    or secret_shaped_text(_folded("-")) \
                    or secret_shaped_text(_folded("_")) or any(
                    unicodedata.category(ch).startswith("C")
                    or unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
                    for ch in node):
                return None
        elif type(node) is dict:
            # Shadow duplicate keys (model-check-h): a/A both
            # rode, one silently winning downstream.
            folded = [k.casefold() if type(k) is str else None
                      for k in node]
            if len(set(folded)) != len(folded):
                return None
            stack.extend(node.keys())
            stack.extend(node.values())
        elif type(node) is list:
            stack.extend(node)

    # Synonym/leet sensitive keys (model-check-k): magic_link /
    # invite_code / passw0rd rode judged params at depth;
    # judgement delegates the privacy plaintext-field
    # authority, author/token_count/country_code keep.

    def _drop_sensitive(node: Any) -> Any:
        if type(node) is dict:
            # A numeric fact under the generic "value" key
            # (timeout/price facts, ci45) is not a credential;
            # a string value still drops.
            return {k: _drop_sensitive(val)
                    for k, val in node.items()
                    if not (type(k) is str
                            and _is_plaintext_field(k)
                            and not (k.casefold() == "value"
                                     and type(val) in (int, float)
                                     and type(val) is not bool))}
        if type(node) is list:
            return [_drop_sensitive(val) for val in node]
        return node

    cleaned = _drop_sensitive(cleaned)

    def _norm(node: Any) -> Any:
        # -0.0 is a second zero on the wire (model-check-g).
        if type(node) is float:
            return node + 0.0
        if type(node) is dict:
            return {k: _norm(val) for k, val in node.items()}
        if type(node) is list:
            return [_norm(val) for val in node]
        return node

    return _norm(cleaned)


def model_error_parts(error: Any, label: str) -> dict:
    """判定错误部件；中性标签，容器不 repr 骑行。"""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = _label(label, 200) or "model failure"
    return parts


# ─── model-pick verdict 回填判定（续批 c） ────────────────────
# TS 核心是选型唯一判定权威；这里只认 TS 真发精确形状且与
# staged price facts 精确对账的 verdict，垃圾中性拒绝
# （调用方 fail-closed，绝不编造选型）。

_PICK_KEYS = frozenset({
    "difficulty", "empty", "picked_index", "picked_is_reference",
    "reference_index", "reason_kind", "savings", "price_known",
    "note_kind", "error", "error_stage",
})
_FACT_KEYS = frozenset({"present", "error", "kind", "value", "get_error"})
_MAX_CANDIDATES = 10000


def _price_fact_or_none(fact: Any) -> Optional[dict]:
    if type(fact) is not dict or set(fact) != _FACT_KEYS:
        return None
    if type(fact["present"]) is not bool \
            or type(fact["get_error"]) is not bool:
        return None
    error = fact["error"]
    if error is not None and _label(error, 100) != error:
        return None
    kind = fact["kind"]
    if type(kind) is not str or kind not in FLOAT_CLASS_NAMES:
        return None
    value = fact["value"]
    if kind == "finite" and fact["present"] and not error:
        if type(value) not in (int, float) or (
                type(value) is int and value.bit_length() > 1024) \
                or not math.isfinite(value):
            return None
    elif value is not None:
        return None
    return fact


def _fact_value(fact: dict) -> float:
    kind = fact["kind"]
    if kind == "nan":
        return math.nan
    if kind == "inf":
        return math.inf
    if kind == "-inf":
        return -math.inf
    return float(fact["value"])


def _facts_or_none(candidates: Any) -> Optional[list]:
    if type(candidates) is not list or len(candidates) > _MAX_CANDIDATES:
        return None
    facts = [_price_fact_or_none(c) for c in candidates]
    return facts if all(f is not None for f in facts) else None


def _expected_reference(facts: list) -> dict:
    for fact in facts:
        if fact["get_error"]:
            return {"reference_index": None, "error": "AttributeError"}
    best, best_value = -1, 0.0
    for i, fact in enumerate(facts):
        if not fact["present"]:
            continue
        if fact["error"]:
            return {"reference_index": None, "error": fact["error"]}
        value = _fact_value(fact)
        if best == -1 or value > best_value:
            best, best_value = i, value
    if best != -1:
        return {"reference_index": best, "error": None}
    return {"reference_index": 0 if facts else None, "error": None}


def reference_verdict_or_none(verdict: Any, candidates: Any) -> Optional[dict]:
    """reference verdict 精确对账；垃圾读 None。"""
    facts = _facts_or_none(candidates)
    if facts is None or type(verdict) is not dict \
            or set(verdict) != {"reference_index", "error"}:
        return None
    expected = _expected_reference(facts)
    index = verdict["reference_index"]
    if index is not None and type(index) is not int:
        return None
    error = verdict["error"]
    if error is not None and type(error) is not str:
        return None
    if index != expected["reference_index"] \
            or error != expected["error"]:
        return None
    return expected


def _num_fact(value: float) -> dict:
    if math.isnan(value):
        return {"kind": "nan", "value": None, "neg_zero": False}
    if math.isinf(value):
        return {"kind": "inf" if value > 0 else "-inf",
                "value": None, "neg_zero": False}
    return {"kind": "finite", "value": 0 if value == 0 else value,
            "neg_zero": math.copysign(1.0, value) < 0}


def _expected_pick(difficulty: str, tokens: int, facts: list,
                   reference: Optional[dict]) -> dict:
    diff = "hard" if difficulty == "pinned" else difficulty
    base = {
        "difficulty": diff, "empty": False, "picked_index": None,
        "picked_is_reference": False, "reference_index": None,
        "reason_kind": "empty", "savings": None, "price_known": False,
        "note_kind": "empty", "error": None, "error_stage": None,
    }
    if not facts:
        return {**base, "empty": True}
    if reference is None:
        reference = facts[0]
        base["reference_index"] = 0
    if diff == "light":
        for fact in facts:
            if fact["get_error"]:
                return {**base, "error": "AttributeError",
                        "error_stage": "selection"}
        best, best_value = -1, 0.0
        for i, fact in enumerate(facts):
            if not fact["present"]:
                continue
            if fact["error"]:
                return {**base, "error": fact["error"],
                        "error_stage": "selection"}
            value = _fact_value(fact)
            if best == -1 or value < best_value:
                best, best_value = i, value
        if best != -1:
            base["picked_index"] = best
            base["reason_kind"] = "light_cheapest"
            picked = facts[best]
        else:
            base["picked_index"] = 0
            base["reason_kind"] = "light_unpriced"
            picked = facts[0]
    else:
        base["picked_is_reference"] = True
        base["reason_kind"] = "hard_reference"
        picked = reference
    if not reference["present"] or not picked["present"]:
        base["note_kind"] = ("missing_reference"
                             if not reference["present"]
                             else "missing_picked")
        return base
    if reference["error"]:
        return {**base, "error": reference["error"],
                "error_stage": "savings"}
    if picked["error"]:
        return {**base, "error": picked["error"], "error_stage": "savings"}
    savings = round(
        (_fact_value(reference) - _fact_value(picked)) * tokens / 1000.0, 6)
    base["savings"] = _num_fact(savings)
    base["price_known"] = True
    base["note_kind"] = "none"
    return base


def pick_verdict_or_none(verdict: Any, *, difficulty: Any,
                         estimated_tokens: Any, candidates: Any,
                         reference: Any) -> Optional[dict]:
    """pick verdict 精确对账；垃圾读 None。"""
    facts = _facts_or_none(candidates)
    if facts is None or type(difficulty) is not str \
            or difficulty not in ("light", "hard", "pinned"):
        return None
    if type(estimated_tokens) is not int \
            or not 0 <= estimated_tokens <= 10 ** 12:
        return None
    if reference is not None:
        reference = _price_fact_or_none(reference)
        if reference is None:
            return None
    if type(verdict) is not dict or set(verdict) != _PICK_KEYS:
        return None
    expected = _expected_pick(difficulty, estimated_tokens, facts, reference)
    for key, want in expected.items():
        got = verdict[key]
        if key == "savings":
            if want is None:
                if got is not None:
                    return None
                continue
            if type(got) is not dict \
                    or set(got) != {"kind", "value", "neg_zero"}:
                return None
            if type(got["kind"]) is not str \
                    or got["kind"] != want["kind"] \
                    or got["neg_zero"] is not want["neg_zero"]:
                return None
            value = got["value"]
            if want["value"] is None:
                if value is not None:
                    return None
            elif type(value) not in (int, float) or value != want["value"]:
                return None
        elif type(want) is bool:
            if got is not want:
                return None
        elif got != want or (want is not None
                             and type(got) is not type(want)):
            return None
    return expected


# ─── model-discovery verdict 回填判定（续批 d） ───────────────
# TS 核心是发现判定唯一权威；这里只认 TS 真发精确形状且与
# staged facts 对账的 verdict，垃圾读 None（调用方 fail-closed
# 手填，绝不发请求/不编造模型列表）。

_DISCOVERY_PATHS = frozenset({
    "/api/tags", "/models", "/v1" + "/models", "/v1beta/models"})  # upstream discovery paths
_DISCOVERY_AUTH = frozenset({
    "none", "x-api-key", "x-goog-api-key", "Authorization"})
_DISCOVERY_REASONS = frozenset({
    "invalid_key", "key_revoked", "quota_exhausted",
    "local_model_missing", "rate_limited", "unreachable",
    "timeout", "unsupported", "redirect", "rejected_target",
    "upstream_error"})
_DISCOVERY_DETAIL_CODES = frozenset({
    "explicit", "rejected_b", "empty_models", "message", "upstream"})


def discovery_plan_or_none(verdict: Any, *, provider: Any,
                           key_present: Any, base_given: Any,
                           default_present: Any) -> Optional[dict]:
    if type(verdict) is not dict or set(verdict) != {
            "path", "is_ollama", "anthropic_version", "auth_header",
            "auth_bearer", "base_source"}:
        return None
    if _label(provider, 100) != provider:
        return None
    if type(key_present) is not bool or type(base_given) is not bool \
            or type(default_present) is not bool:
        return None
    if type(verdict["path"]) is not str \
            or verdict["path"] not in _DISCOVERY_PATHS \
            or type(verdict["auth_header"]) is not str \
            or verdict["auth_header"] not in _DISCOVERY_AUTH:
        return None
    for key in ("is_ollama", "anthropic_version", "auth_bearer"):
        if type(verdict[key]) is not bool:
            return None
    if verdict["is_ollama"] is not (provider == "ollama") \
            or verdict["anthropic_version"] is not (
                provider == "anthropic"):
        return None
    if provider == "ollama" and verdict["path"] != "/api/tags":
        return None
    if provider != "ollama" and verdict["path"] == "/api/tags":
        return None
    if provider == "google" and verdict["path"] not in (
            "/models", "/v1beta/models"):
        return None
    if provider != "google" and verdict["path"] == "/v1beta/models":
        return None
    want_auth = "none" if not key_present else (
        "x-api-key" if provider == "anthropic" else
        "x-goog-api-key" if provider == "google" else "Authorization")
    if verdict["auth_header"] != want_auth:
        return None
    if verdict["auth_bearer"] is not (want_auth == "Authorization"):
        return None
    want_source = "given" if base_given else (
        "default" if default_present else "none")
    if type(verdict["base_source"]) is not str \
            or verdict["base_source"] != want_source:
        return None
    return dict(verdict)


def discovery_timeout_or_none(fact: Any, staged: Any) -> Optional[float]:
    """timeout_clamped 只认 min(staged, 20) 精确值。"""
    if type(staged) not in (int, float) or (
            type(staged) is int and staged.bit_length() > 1024) \
            or not math.isfinite(staged):
        return None
    if float(staged) <= 0:
        return None  # negative/zero timeout is no timeout
    want = min(float(staged), 20.0)
    if type(fact) is not dict or set(fact) != KIND_VALUE_KEYS \
            or type(fact["kind"]) is not str \
            or fact["kind"] != "number":
        return None
    value = fact["value"]
    if type(value) not in (int, float) or (
            type(value) is int and value.bit_length() > 1024) \
            or not math.isfinite(value) or float(value) != want:
        return None
    return want


def discovery_event_or_none(verdict: Any) -> Optional[dict]:
    if type(verdict) is not dict or set(verdict) != {
            "reason", "detail_code"}:
        return None
    if type(verdict["reason"]) is not str \
            or verdict["reason"] not in _DISCOVERY_REASONS \
            or type(verdict["detail_code"]) is not str \
            or verdict["detail_code"] not in _DISCOVERY_DETAIL_CODES \
            or verdict["detail_code"] == "explicit":
        return None
    return dict(verdict)


def discovery_failure_or_none(verdict: Any) -> Optional[dict]:
    if type(verdict) is not dict or set(verdict) != {"detail_code"} \
            or type(verdict["detail_code"]) is not str \
            or verdict["detail_code"] not in _DISCOVERY_DETAIL_CODES:
        return None
    return dict(verdict)


def discovery_status_or_none(verdict: Any, status: Any) -> Optional[dict]:
    if type(status) is not int or not 0 <= status <= 999:
        return None
    if type(verdict) is not dict or set(verdict) != {
            "action", "reason", "detail_code"}:
        return None
    if 300 <= status < 400:
        want = ("failure", "redirect", "message")
    elif status in (401, 403, 402, 429) or status >= 500:
        want = ("classify", None, None)
    elif status in (404, 405, 501):
        want = ("failure", "unsupported", "message")
    elif status != 200:
        want = ("failure", "upstream_error", "message")
    else:
        want = ("parse", None, None)
    if any(v is not None and type(v) is not str
           for v in verdict.values()):
        return None
    got = (verdict["action"], verdict["reason"], verdict["detail_code"])
    return dict(verdict) if got == want else None


def discovery_shape_or_none(verdict: Any, *, provider: Any,
                            is_dict: Any, models_is_list: Any,
                            data_is_list: Any) -> Optional[dict]:
    if _label(provider, 100) != provider:
        return None
    if any(type(v) is not bool
           for v in (is_dict, models_is_list, data_is_list)):
        return None
    if type(verdict) is not dict or set(verdict) != {"shape", "raw_key"}:
        return None
    if not is_dict:
        want = ("none", None)
    elif provider in ("google", "ollama"):
        want = (provider, "models") if models_is_list else ("none", None)
    else:
        want = ("generic", "data") if data_is_list else ("none", None)
    if any(v is not None and type(v) is not str
           for v in verdict.values()):
        return None
    got = (verdict["shape"], verdict["raw_key"])
    return dict(verdict) if got == want else None


def discovery_items_or_none(verdict: Any, *, shape: Any,
                            item_count: Any) -> Optional[dict]:
    if type(shape) is not str \
            or shape not in ("google", "ollama", "generic") \
            or type(item_count) is not int \
            or not 0 <= item_count <= 1000:
        return None
    if type(verdict) is not dict or set(verdict) != {
            "kept", "unique_indices", "verdict"}:
        return None
    kept = verdict["kept"]
    if type(kept) is not list or len(kept) > item_count:
        return None
    kept_indices = []
    for entry in kept:
        if type(entry) is not dict or set(entry) != {
                "index", "strip_prefix"}:
            return None
        index = entry["index"]
        if type(index) is not int or not 0 <= index < item_count \
                or type(entry["strip_prefix"]) is not bool:
            return None
        if shape != "google" and entry["strip_prefix"]:
            return None
        kept_indices.append(index)
    if kept_indices != sorted(set(kept_indices)):
        return None
    unique = verdict["unique_indices"]
    if type(unique) is not list or len(unique) > len(kept):
        return None
    if any(type(i) is not int or i not in kept_indices for i in unique):
        return None
    if unique != sorted(set(unique)):
        return None
    want = "ok" if unique else (
        "local_model_missing" if shape == "ollama"
        else "unsupported_empty")
    if type(verdict["verdict"]) is not str \
            or verdict["verdict"] != want:
        return None
    return {"kept": [dict(entry) for entry in kept],
            "unique_indices": list(unique),
            "verdict": verdict["verdict"]}


# --- OmniRoute audit (2026-12-29) -------------------------------------
# Design learned from cheaper-inference/OmniRoute (MIT, Copyright (c)
# 2026 Cheaper Inference - Created by Diego Souza): a 4-tier fallback
# cascade Subscription -> API -> Cheap -> Free, subscription-only
# routing that never silently falls to a billed tier, and terminal
# connection states that are not cooldowns.  Judgement only; no code
# copied.  Jarvis previously had no tier-cascade authority, so a
# subscription route could in principle degrade into billed spend
# without a single judged gate.

_ROUTE_TIERS = ("subscription", "api", "cheap", "free")
_TERMINAL_CONNECTION_STATES = ("banned", "expired", "credits_exhausted")
_TRANSIENT_CONNECTION_STATES = ("rate_limited", "cooldown", "healthy")


def judged_fallback_tier(current: Any, candidate: Any, *,
                         subscription_only: Any = False
                         ) -> Optional[str]:
    """Exact tier spelling only; cascade moves strictly down.

    ``subscription_only`` must be an exact bool: True refuses every
    non-subscription candidate (the caller answers unavailable rather
    than billing), garbage refuses outright instead of guessing.
    """
    if type(subscription_only) is not bool:
        return None
    if type(current) is not str or current not in _ROUTE_TIERS:
        return None
    if type(candidate) is not str or candidate not in _ROUTE_TIERS:
        return None
    if subscription_only and candidate != "subscription":
        return None
    if _ROUTE_TIERS.index(candidate) <= _ROUTE_TIERS.index(current):
        return None
    return candidate


def judged_connection_state(value: Any) -> Optional[str]:
    """Terminal states wait for the operator; never read as cooldown."""
    if type(value) is not str:
        return None
    if value in _TERMINAL_CONNECTION_STATES:
        return "terminal"
    if value in _TRANSIENT_CONNECTION_STATES:
        return "transient"
    return None


# --- LiteLLM audit (2026-12-29) -------------------------------------
# Design learned from BerriAI/litellm (MIT outside the commercial
# litellm/enterprise/ directory, which is not touched): a virtual
# key carries its own model allowlist, max_budget, expiry and
# blocked flag, all checked before any provider call, and issuance
# above an upperbound budget is refused rather than clamped.
# Judgement only; no code copied.  Jarvis had spend caps but no
# virtual-key grant authority, so a scoped Bot/task credential
# could in principle outlive, outspend or out-model its grant
# without a single judged gate.

_VIRTUAL_KEY_FIELDS = frozenset(
    ("models", "max_budget", "spent", "expires_at", "blocked"))


_exact_money = _finite_number_or_none  # sole authority (ci-other-cluster-b13)


def judged_virtual_key_issue(requested: Any,
                             upperbound: Any) -> Optional[float]:
    """Issue only at or under the upperbound; never clamp down."""
    want = _exact_money(requested)
    cap = _exact_money(upperbound)
    if want is None or cap is None or want <= 0 or cap <= 0:
        return None
    return want if want <= cap else None


def judged_virtual_key_use(grant: Any, model: Any, *,
                           now_epoch: Any) -> Optional[str]:
    """Allow/deny a call under a virtual-key grant, before spending.

    Exact grant shape only: garbage reads None (refuse), never
    allow.  Blocked, expired, off-allowlist and budget-exhausted
    each deny by name so the caller can report why.
    """
    if type(grant) is not dict or set(grant) != _VIRTUAL_KEY_FIELDS:
        return None
    if type(now_epoch) is not int or now_epoch < 0:
        return None
    if type(model) is not str or not model or model != model.strip() \
            or len(model) > 128:
        return None
    models = grant["models"]
    if type(models) is not list or not 1 <= len(models) <= 64:
        return None
    if any(type(m) is not str or not m or m != m.strip()
           or len(m) > 128 for m in models):
        return None
    if len(set(models)) != len(models):
        return None
    max_budget = _exact_money(grant["max_budget"])
    spent = _exact_money(grant["spent"])
    if max_budget is None or max_budget <= 0 \
            or spent is None or spent < 0:
        return None
    expires_at = grant["expires_at"]
    if type(expires_at) is not int or expires_at <= 0:
        return None
    if type(grant["blocked"]) is not bool:
        return None
    if grant["blocked"]:
        return "deny_blocked"
    if now_epoch >= expires_at:
        return "deny_expired"
    if model not in models:
        return "deny_model"
    if spent >= max_budget:
        return "deny_budget"
    return "allow"


def virtual_key_may_call(grant: Any, model: Any, *,
                         now_epoch: Any) -> bool:
    return judged_virtual_key_use(
        grant, model, now_epoch=now_epoch) == "allow"


# --- Cherry Studio audit (2026-12-29) -------------------------------
# Design learned from CherryHQ/cherry-studio (Community Edition
# AGPL-3.0: learn only, no code taken, Enterprise not touched):
# one question asked of several models side by side in one
# session.  Judgement only.  Jarvis had no authority naming when
# a compare may fan out, so a default preselection, an unbounded
# fan-out, a missing per-model cap or a silent substitute for a
# failed model could each slip through unjudged.

_COMPARE_FIELDS = frozenset(
    ("model", "provider", "spend_cap", "owner_selected"))
_COMPARE_MAX_MODELS = 4


def _compare_name(value: Any) -> bool:
    return type(value) is str and bool(value) \
        and value == value.strip() and len(value) <= 128


def judged_model_compare(entries: Any) -> Optional[str]:
    """Allow/refuse a multi-model compare fan-out, before spending.

    Every model is explicitly owner-selected (no default
    preselection), the fan-out is bounded, and each model carries
    its own provider and spend cap.  Exact entry shape only:
    garbage reads None (refuse), never allow.
    """
    if type(entries) is not list:
        return None
    if not entries:
        return "refuse_empty"
    if len(entries) == 1:
        return "refuse_single"
    if len(entries) > _COMPARE_MAX_MODELS:
        return "refuse_too_many"
    for entry in entries:
        if type(entry) is not dict or set(entry) != _COMPARE_FIELDS:
            return None
        if type(entry["owner_selected"]) is not bool:
            return None
        if not _compare_name(entry["model"]):
            return None
        if type(entry["provider"]) is not str:
            return None
        cap = entry["spend_cap"]
        if type(cap) not in (int, float) \
                or not math.isfinite(float(cap)):
            return None
    models = [entry["model"] for entry in entries]
    if len(set(models)) != len(models):
        return "refuse_duplicate_model"
    if any(not entry["owner_selected"] for entry in entries):
        return "refuse_not_owner_selected"
    if any(not _compare_name(entry["provider"])
           for entry in entries):
        return "refuse_missing_provider"
    if any(float(entry["spend_cap"]) <= 0 for entry in entries):
        return "refuse_missing_cap"
    return "allow_compare"


def model_compare_may_run(entries: Any) -> bool:
    return judged_model_compare(entries) == "allow_compare"


def judged_model_compare_results(entries: Any,
                                 results: Any) -> Optional[str]:
    """Results stay labelled per model; failure is never swapped.

    Each result names one of the compared models exactly once,
    in entry order, with status ok/failed.  A model outside the
    compare set is a silent substitute and is refused by name;
    garbage reads None.
    """
    if judged_model_compare(entries) != "allow_compare":
        return None
    if type(results) is not list:
        return None
    for result in results:
        if type(result) is not dict \
                or set(result) != {"model", "status"}:
            return None
        if not _compare_name(result["model"]):
            return None
        if result["status"] not in ("ok", "failed"):
            return None
    if len(results) != len(entries):
        return "refuse_unlabelled_results"
    models = [entry["model"] for entry in entries]
    if any(result["model"] not in models for result in results):
        return "refuse_substitute_model"
    if [result["model"] for result in results] != models:
        return "refuse_unlabelled_results"
    return "allow_labelled_results"
