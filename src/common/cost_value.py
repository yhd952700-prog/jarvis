"""Cost-record shape judgement (cost check 2026-12-26).

Single authority for the sole in-memory CostManager
(``src/cost/cost_manager.py``; the sre twin was merged
into it in dedup-check-b).  The former twins disagreed on
the failure mode that matters most: an unknown (typo)
budget policy read "within budget" in one and refused in
the other.  Bool/float/string token counts were summed,
truncated or crashed; a list model crashed the by-model
breakdown; an unknown provider read ``cost_usd 0.0``
(free) in one breakdown; huge tokens OverflowError'd; a
record mutated to negative tokens after construction
subtracted from the bill; garbage policy fields were
accepted and crashed status reads; a NaN total crashed
the budget verdict instead of failing closed.

Numeric verdicts (tokens/timestamp/total) live in the
TS core ``cost.value``
(sidecar/src/cost-value-judgement.ts, dual342 A); this
module keeps probes only (kind plus int/float repr).
Money amounts reuse ``money_amount.finite_nonnegative``,
labels reuse the usage-ledger label judgement -- this
module only names the cost faces' caps and vocabularies.
Core unavailable reads None, fail closed. Former Python
numeric verdicts deleted.
Invalid shapes read None / raise ValueError at the
dataclass boundary; read faces fail closed, never crash
and never read garbage as within budget or free.
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

import re
import unicodedata
from typing import Any, Optional

from .usage_value import usage_label_or_none
from src.common.policy_value import TREND_WORDS as COST_TRENDS
from src.common.policy_value import WINDOWS_ADS_SUFFIXES
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import NULL_WORDS

MAX_COST_MODEL_CHARS = 200
MAX_COST_NAME_CHARS = 128
MAX_COST_PROVIDER_CHARS = 64
MAX_COST_SPACE_CHARS = 128
#: Epoch ceiling 2100-01-01; beyond is garbage, not a stamp.
MAX_COST_TIMESTAMP = 4102444800.0
COST_PERIODS = ("daily", "weekly", "monthly")


def _unsafe_text(value: str) -> bool:
    from .session_value import secret_shaped_text

    return secret_shaped_text(value) or any(
        unicodedata.category(ch)
        in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES
        or 0x20D0 <= ord(ch) <= 0x20F0
        or ord(ch) == 0x034F
        or 0xFE00 <= ord(ch) <= 0xFE0F
        or 0xE0100 <= ord(ch) <= 0xE01EF
        for ch in value)


def _bare_email(value: Any) -> bool:
    # Bare-email judgement sole authority is
    # distill_value.bare_email_text (ci-other-cluster-b11):
    # the backup copy used a looser pattern, so
    # password=<v>@x.yz / bank_account=<d>@x.yz / pin=<d>@x.yz
    # read as a bare email and rode backup text past the
    # secret/PII judgement every other face applies.
    from .distill_value import bare_email_text
    return type(value) is str and bare_email_text(value)


def _labelled_bad(value: str) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive text;
    judgement delegates to the profile authority."""
    from .profile_value import _labelled_bad_text

    return _labelled_bad_text(value)


def _vocab_or_none(value: Any, vocab: tuple) -> Optional[str]:
    """Vocabulary word, wrapped/leet stock spelling reads
    the true word (cost-check-k: ``[monthly]`` / ``m0nthly``
    read unknown and the budget window silently reset;
    shadow judgement delegates to retention, ``1`` respells
    both ``l`` and ``i``).  Garbage still reads None."""
    if type(value) is not str or len(value) > 64:
        return None
    word = unicodedata.normalize(
        "NFKC", value.strip()).lower()
    if word in vocab:
        return word
    # Homoglyph letters are a second spelling, not a
    # wrapped/leet stock word (cost-check-g: dаily refused).
    if any(not ch.isascii() and ch.isalpha() for ch in value):
        return None
    from .retention_value import shadow_word

    squashed = {w.replace("_", ""): w for w in vocab}
    for candidate in (shadow_word(value),
                      shadow_word(value.replace("1", "i"))):
        if candidate in squashed:
            return squashed[candidate]
    return None


def cost_label_or_none(value: Any, cap: int,
                       *, required: bool = True,
                       identity: bool = True) -> Optional[str]:
    """Single-line label; required labels refuse blank.

    Exact str only (evil strip/lower hooks never run), raw
    length judged before trimming, secret-shaped labels
    refuse instead of riding into records/reports.
    Identity labels (policy/provider/model/space/record)
    also refuse namespace-prefix second identities
    (``agent:alice`` beside bare ``alice``; approval
    authority) and Windows device/trailing-dot aliases
    (``CON``/``con.txt``/``alice.``; path authority stems).
    Free-text titles pass ``identity=False``."""
    if type(cap) is not int or not 1 <= cap <= 4096:
        return None
    if value is not None and (
            type(value) is not str or len(value) > cap + 64):
        return None
    if _bare_email(value) and len(value) <= cap:
        return value
    # Exact ISO stamp is a timestamp label, not a split
    # secret (cost-check-k: optimizer timestamp refused).
    if type(value) is str and len(value) <= cap and re.fullmatch(
            r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?"
            r"(\.\d+)?(Z|[+-]\d{2}:?\d{2})?)?", value):
        return value
    label = usage_label_or_none(value, cap)
    if label is None or (required is not False and not label) \
            or _unsafe_text(label) or _labelled_bad(label):
        return None
    if label:
        from .principal_names import shadow_fold_text
        squashed = "".join(shadow_fold_text(label).split())
        if squashed in NULL_WORDS:
            return None
        if identity is not False:
            from .approval_value import _reserved_identity
            from .grant_value import (
                _colon_shadow, _encoded_shadow,
                _named_entity_shadow)
            from .path_value import _RESERVED_STEMS
            if _reserved_identity(label):
                return None
            # Entity/injection spellings are second identities
            # beside the bare name (cost-check-j: alice&ampbob,
            # alice&copybob, alice;bob, alice|bob rode policy/
            # provider/model faces; grant authority already
            # refused entities).  AT&T / spaced prose keep.
            if _named_entity_shadow(label) or any(
                    ch in label for ch in ";|,?#"):
                return None
            # Variant-separator spellings are second
            # identities (cost-check-k: alice•bob / alice⁄bob
            # rode policy/provider/model faces; catalog
            # authority already refused them).
            from .catalog_value import _encoded_variant_refused
            if _encoded_variant_refused(label):
                return None
            stem = label.split(".", 1)[0]
            if " " not in label and "/" not in label \
                    and stem.upper() in _RESERVED_STEMS:
                return None
            if label.endswith("."):
                return None
            # Encoded/ADS/edge spellings are second identities
            # beside the bare name (cost-check-i: alice%3aads,
            # alice:ads, alice::$DATA, ::alice, .alice, a..b
            # rode policy/provider/model/space faces; grant
            # authority already refused them).  Model colons
            # (llama3:8b), version dots and spaced names keep.
            if _colon_shadow(label) or _encoded_shadow(label) \
                    or squashed.endswith(WINDOWS_ADS_SUFFIXES):
                return None
            if " " not in label and "/" not in label and (
                    not (label[0].isalnum()
                         and label[-1].isalnum())
                    or ".." in label):
                return None
    return label


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr; verdict in TS.

    Only true int/float shapes carry facts (bool, str,
    Decimal and containers are invalid, as before)."""
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if isinstance(value, bool):
        return {"kind": "bool", "int": None, "float": None}
    if type(value) is int:
        if value.bit_length() > 63:
            return {"kind": "int",
                    "int": "overflow_neg" if value < 0
                    else "overflow_pos",
                    "float": "overflow"}
        return {"kind": "int", "int": str(value),
                "float": repr(float(value))}
    if type(value) is float:
        return {"kind": "float", "int": None,
                "float": repr(value)}
    return {"kind": "invalid", "int": None, "float": None}


def _judge(method: str, value: Any):
    from src.dual_engine.cost_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy",
                        {"value": _fact(value)})
    except Exception:
        return None
    if not isinstance(verdict, dict) \
            or verdict.get("ok") is not True:
        return None
    raw = verdict.get("value")
    return raw if isinstance(raw, str) else None


def cost_tokens_or_none(value: Any) -> Optional[int]:
    """Strict token count: true int within the token bound.

    Bool is not one token, 1.9 is not one token, "100" is
    not a count the caller measured, and 10**400 must not
    OverflowError the pricing arithmetic.
    """
    raw = _judge("tokens", value)
    return None if raw is None else int(raw)


def cost_timestamp_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds in [0, 2100], else None."""
    raw = _judge("timestamp", value)
    return None if raw is None else float(raw)


def cost_period_or_none(value: Any) -> Optional[str]:
    """daily/weekly/monthly, case/space normalised."""
    return _vocab_or_none(value, COST_PERIODS)


def cost_provider_or_none(value: Any, provider_enum: Any) -> Any:
    """Known provider enum, unknown provider label, else None.

    A plain "openai" string normalises to the enum (the
    twins crashed on ``.value`` for it); an unknown
    provider keeps its label so pricing reads unknown
    price, never free and never a fabricated cloud rate.
    """
    raw = enum_raw_or_none(value)
    try:
        members = list(provider_enum)
    except Exception:
        return None
    if len(members) > 1000:
        return None
    # Wrapped/leet stock spelling of a known provider reads
    # the true provider (cost-check-k: [openai] refused,
    # 0penai rode as a second unknown provider).
    names = tuple(
        enum_raw_or_none(m) for m in members
        if type(enum_raw_or_none(m)) is str)
    known = _vocab_or_none(raw, names) if names else None
    if known is not None:
        for member in members:
            if enum_raw_or_none(member) == known:
                return member
    label = cost_label_or_none(raw, MAX_COST_PROVIDER_CHARS)
    if label is None:
        return None
    return label.lower()


def cost_provider_label(value: Any) -> str:
    """Display label for a normalised provider (enum or str).

    Canonical one identity: a fullwidth spelling displays as
    the provider, homoglyph/punctuation/reserved spellings
    display empty, never a shadow second provider."""
    raw = enum_raw_or_none(value)
    return cost_label_or_none(
        raw, MAX_COST_PROVIDER_CHARS) or ""


def cost_policy_name_or_none(value: Any) -> Optional[str]:
    """Lookup key: same canonical identity as stored names.

    Stored policy names are label-canonicalised (NFKC), so a
    raw fullwidth/NBSP/padded lookup missed the policy and
    read unknown instead of the budget verdict; homoglyph,
    enclosing-mark, pure-punctuation and reserved spellings
    were second policy identities."""
    return cost_label_or_none(value, MAX_COST_NAME_CHARS)


def validate_usage_record(record: Any, provider_enum: Any,
                          *, with_timestamp: bool) -> None:
    """Normalise a usage record in place or raise ValueError.

    Called at construction and again at track/estimate
    time: a record mutated after construction (negative
    tokens subtracting from the bill) must not bypass the
    shape judgement.
    """
    provider = cost_provider_or_none(
        getattr(record, "provider", None), provider_enum)
    if provider is None:
        raise ValueError("provider must be a provider name")
    model = cost_label_or_none(
        getattr(record, "model", None), MAX_COST_MODEL_CHARS)
    if model is None:
        raise ValueError("model must be a single-line name")
    for field in ("input_tokens", "output_tokens"):
        tokens = cost_tokens_or_none(getattr(record, field, None))
        if tokens is None:
            raise ValueError(
                f"{field} must be a non-negative int within bound")
        setattr(record, field, tokens)
    record.provider = provider
    record.model = model
    if with_timestamp:
        stamp = cost_timestamp_or_none(
            getattr(record, "timestamp", None))
        if stamp is None:
            raise ValueError("timestamp must be finite epoch seconds")
        record.timestamp = stamp


def validate_budget_policy(policy: Any, provider_enum: Any,
                           *, with_tokens: bool,
                           with_space: bool) -> None:
    """Normalise a budget policy in place or raise ValueError."""
    from .money_amount import finite_nonnegative

    name = cost_label_or_none(
        getattr(policy, "name", None), MAX_COST_NAME_CHARS)
    if name is None:
        raise ValueError("name must be a single-line name")
    cap = finite_nonnegative(getattr(policy, "max_cost", None))
    if cap is None:
        raise ValueError("max_cost must be finite and >= 0")
    provider = cost_provider_or_none(
        getattr(policy, "provider", None), provider_enum)
    if provider is None:
        raise ValueError("provider must be a provider name")
    period = cost_period_or_none(getattr(policy, "period", None))
    if period is None:
        raise ValueError("period must be daily/weekly/monthly")
    policy.name = name
    policy.max_cost = cap
    policy.provider = provider
    policy.period = period
    if with_tokens:
        tokens = cost_tokens_or_none(
            getattr(policy, "max_tokens", None))
        if tokens is None:
            raise ValueError(
                "max_tokens must be a non-negative int within bound")
        policy.max_tokens = tokens
    if with_space:
        space = cost_label_or_none(
            getattr(policy, "space_id", None), MAX_COST_SPACE_CHARS,
            required=False)
        if space is None:
            raise ValueError("space_id must be a single-line id")
        policy.space_id = space


def cost_total_or_none(value: Any) -> Optional[float]:
    """Accumulated total if finite and >= 0, else None.

    A mutated NaN/Inf/negative total must fail the budget
    verdict closed, not crash it or read within budget.
    Numeric strings are not an accumulated total.
    """
    raw = _judge("total", value)
    return None if raw is None else float(raw)


#: Optimizer faces (cost-check 2026-12-27): the model-gateway
#: CostOptimizer accepted container ids (unhashable crash / repr
#: with secrets stored as entity), negative/NaN record cost
#: (spent pulled down / verdict poisoned to within-budget),
#: NaN limit/request cost (read allowed), "false" cache hits.
MAX_COST_ENTITY_CHARS = 128
MAX_COST_COUNT = 1_000_000_000
COST_OPTIMIZER_PERIODS = (
    "daily", "weekly", "monthly", "quarterly", "yearly")


def cost_money_or_none(value: Any) -> Optional[float]:
    """Finite non-negative money; bool/container/NaN refuse.

    Delegates the amount verdict to ``money_amount`` (numeric
    strings keep that module's setter contract)."""
    from .money_amount import finite_nonnegative

    if type(value) not in (int, float, str) or (
            type(value) is str and len(value) > 64):
        return None
    amount = finite_nonnegative(value)
    return 0.0 if amount == 0 else amount


def cost_count_or_none(value: Any, *, minimum: int = 0,
                       cap: int = MAX_COST_COUNT) -> Optional[int]:
    """True-int count in [minimum, cap]; bool/float/str refuse."""
    if type(value) is not int or type(minimum) is not int \
            or type(cap) is not int or minimum > cap \
            or abs(minimum) > 10**15 or abs(cap) > 10**15:
        return None
    return value if minimum <= value <= cap else None


def cost_threshold_or_none(value: Any) -> Optional[float]:
    """Unit-ratio alert threshold via ``ratio_value``."""
    from .ratio_value import unit_ratio

    if type(value) not in (int, float):
        return None
    return unit_ratio(value)


def cost_optimizer_period_or_none(value: Any) -> Optional[str]:
    """Optimizer budget period word (enum value or plain str)."""
    return _vocab_or_none(
        enum_raw_or_none(value), COST_OPTIMIZER_PERIODS)


def _clean_cost_metadata(value: Any) -> Any:
    """Drop sensitive keys / split-secret values recursively.

    Separator-split secrets and csrf/jwt/session/cookie/
    signature keys rode tracker metadata into JSON export
    under innocent keys (cost-check-i; auth/grant
    authorities already judged them).  Case-shadow duplicate
    keys are one key, first wins; ``author`` keeps."""
    from .auth_value import _sensitive_key
    from .grant_value import _split_secret
    from .path_value import filler_or_noncharacter
    from .principal_names import shadow_fold_text
    from .retention_value import shadow_word

    if type(value) is int and abs(value) > 9007199254740991:
        # Beyond JS safe integer the sidecar reads back a
        # different number (cost-check-j).
        return _DROP
    if type(value) is dict:
        out: dict = {}
        seen = set()
        for key, item in value.items():
            if type(key) is not str:
                continue
            # Leet/wrapped shadow keys are one key beside
            # the bare key (cost-check-k: 4uthor/[author]
            # beside author presented a second author).
            folded = shadow_word(key) or shadow_fold_text(key)
            if folded in seen or _sensitive_key(key):
                continue
            cleaned = _clean_cost_metadata(item)
            if cleaned is _DROP:
                continue
            seen.add(folded)
            out[key] = cleaned
        return out
    if type(value) is list:
        return [cleaned for item in value
                if (cleaned := _clean_cost_metadata(item))
                is not _DROP]
    if type(value) is str and not _bare_email(value) and (
            _split_secret(value) or _unsafe_text(value)
            or _labelled_bad(value)
            or filler_or_noncharacter(value)):
        return _DROP
    return value


_DROP = object()


def _prefilter_cost_metadata(value: Any, depth: int = 0) -> Any:
    """Drop sensitive/shadow keys before the item cap.

    judged_jsonable caps raw items first, so 1000 sensitive
    keys hid the real entry behind them (cost-check-j).
    Bounded scan collects judged entries; garbage does not
    eat the cap."""
    if depth > 8:
        return value
    if type(value) is dict:
        from .auth_value import _sensitive_key
        from .principal_names import shadow_fold_text
        from .retention_value import shadow_word

        out: dict = {}
        seen = set()
        for key, item in list(value.items())[:10000]:
            if len(out) >= 1000:
                break
            if type(key) is not str or _sensitive_key(key):
                continue
            folded = shadow_word(key) or shadow_fold_text(key)
            if folded in seen:
                continue
            seen.add(folded)
            out[key] = _prefilter_cost_metadata(item, depth + 1)
        return out
    if type(value) is list:
        return [_prefilter_cost_metadata(item, depth + 1)
                for item in value[:1000]]
    return value


def cost_metadata_or_empty(value: Any) -> dict:
    """Bounded JSON-safe metadata; secret-named keys drop."""
    from .log_value import judged_jsonable, prune_judged_none

    prefiltered = _prefilter_cost_metadata(value)
    cleaned = judged_jsonable(prefiltered)
    if not isinstance(cleaned, dict):
        return {}
    cleaned = _clean_cost_metadata(cleaned)
    if not isinstance(cleaned, dict):
        return {}
    # ci-cluster-shard21: split-secret values were nulled
    # by judged_jsonable before _clean_cost_metadata could
    # drop their keys (cost-check-i {"note": None}).
    return prune_judged_none(prefiltered, cleaned)


#: Anomaly adapter faces (cost-check-b 2026-12-27): the
#: cost-anomaly adapter trusted caller/verdict shapes --
#: huge-int ledger cost OverflowError'd the scan, bare-string
#: rows iterated garbage, container threshold echoed in the
#: error, "false" truncated/paused flags read True (fake
#: pause), 100k actor rode to the report, verdict container
#: tier/median rode out or KeyError'd.
COST_ANOMALY_TIERS = ("ready", "degraded", "not_configured")
COST_ANOMALY_BOT_TIERS = ("anomaly", "normal", "insufficient_data")
COST_ANOMALY_BASES = ("full_series", "leave_one_out_baseline_outlier")
MAX_COST_ANOMALY_DAYS = 366
MAX_COST_ANOMALY_THRESHOLD = 1000.0


def cost_anomaly_min_days_or_none(value: Any) -> Optional[int]:
    """True-int sample floor in [1, 366]; bool/str refuse."""
    return cost_count_or_none(
        value, minimum=1, cap=MAX_COST_ANOMALY_DAYS)


def cost_anomaly_threshold_or_none(value: Any) -> Optional[float]:
    """Finite positive z threshold; container/NaN refuse."""
    amount = cost_money_or_none(value)
    if amount is None or amount <= 0 or (
            amount > MAX_COST_ANOMALY_THRESHOLD):
        return None
    return amount


def cost_anomaly_actor_or_empty(value: Any) -> str:
    """Bounded single-line bot label, else empty (unattributed)."""
    return cost_label_or_none(
        value, MAX_COST_ENTITY_CHARS) or ""


def cost_anomaly_verdict_or_none(value: Any) -> Optional[dict]:
    """Cleaned core verdict, else None (fail closed).

    Overall tier must be in vocabulary and bots a list; each
    bot row keeps only a vocabulary tier, finite non-negative
    median/mean pair and vocabulary basis. An anomaly row
    without a judged median downgrades to insufficient_data
    (never a pause on unjudged numbers)."""
    if type(value) is not dict:
        return None
    from .principal_names import shadow_fold_text
    folded_keys = [shadow_fold_text(k) if type(k) is str else None
                   for k in value]
    if len(set(folded_keys)) != len(folded_keys) or any(
            type(k) is str and k not in ("tier", "bots")
            and shadow_fold_text(k) in ("tier", "bots")
            for k in value):
        return None
    tier = _vocab_or_none(value.get("tier"), COST_ANOMALY_TIERS)
    bots = value.get("bots")
    if tier is None or type(bots) is not list:
        return None
    # Garbage rows must not hide a real anomaly behind the
    # raw cap (cost-check-j): bounded scan, collect judged.
    cleaned = {}
    for item in bots[:30000]:
        if len(cleaned) > 10000:
            return None
        if type(item) is not dict:
            continue
        bot_keys = [shadow_fold_text(k) if type(k) is str else None
                    for k in item]
        if len(set(bot_keys)) != len(bot_keys):
            continue
        index = cost_count_or_none(item.get("index"), cap=10_000_000)
        if index is None or index in cleaned:
            continue
        bot_tier = _vocab_or_none(
            item.get("tier"), COST_ANOMALY_BOT_TIERS) \
            or "insufficient_data"
        entry: dict = {"tier": bot_tier}
        median = cost_money_or_none(item.get("median_daily_cost"))
        mean = cost_money_or_none(item.get("mean_daily_cost"))
        if median is not None and mean is not None:
            entry["median_daily_cost"] = median
            entry["mean_daily_cost"] = mean
        elif bot_tier == "anomaly":
            entry["tier"] = "insufficient_data"
        basis = _vocab_or_none(
            item.get("judgement_basis"), COST_ANOMALY_BASES)
        if basis is not None:
            entry["judgement_basis"] = basis
        cleaned[index] = entry
    if len(cleaned) > 10000:
        return None
    return {"tier": tier, "bots": cleaned}


#: CostTracker faces (cost-check-c 2026-12-27): tracker
#: metadata kept secret-named keys and unbounded/object
#: values (exported to JSON); tampered records poisoned
#: totals (NaN/negative) or crashed CSV/aggregate/export
#: (junk category, inf timestamp, container provider with
#: secret repr); suggestion/forecast shapes were unjudged;
#: tampered budget spend crashed verdict properties.
MAX_COST_TRACKER_AMOUNT = 1_000_000_000_000.0
COST_TRACKER_CATEGORIES = (
    "api_calls", "compute", "storage", "network",
    "third_party")
COST_PRIORITIES = ("low", "medium", "high")
MAX_COST_DESCRIPTION_CHARS = 2000
MAX_COST_ACTION_ITEMS = 50


def cost_tracker_amount_or_none(value: Any) -> Optional[float]:
    """Bounded finite non-negative tracker amount."""
    amount = cost_money_or_none(value)
    if amount is None or amount > MAX_COST_TRACKER_AMOUNT:
        return None
    return amount


def _cost_text_or_none(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or type(cap) is not int \
            or not 1 <= cap <= 100000 or len(value) > cap:
        return None
    if not _bare_email(value) and (
            _unsafe_text(value.replace("\n", "").replace("\t", ""))
            or _labelled_bad(value)):
        return None
    if any(unicodedata.category(ch) == "Me"
           or ord(ch) == 0x034F
           or 0xFE00 <= ord(ch) <= 0xFE0F
           or 0xE0100 <= ord(ch) <= 0xE01EF for ch in value):
        return None
    return value


def cost_record_view_or_none(record: Any) -> Optional[dict]:
    """Cleaned tracker record view, else None (skip row).

    Read faces use only judged rows: a record mutated after
    construction (NaN/negative amount, junk category, inf
    timestamp, container provider) must not poison totals
    or crash/ride into CSV/JSON export."""
    from .usage_value import (
        MAX_USAGE_ID_CHARS, MAX_USAGE_MODEL_CHARS)

    category = _vocab_or_none(
        enum_raw_or_none(getattr(record, "category", None)),
        COST_TRACKER_CATEGORIES)
    if category is None:
        return None
    amount = cost_tracker_amount_or_none(
        getattr(record, "amount", None))
    provider = cost_label_or_none(
        getattr(record, "provider", None),
        MAX_USAGE_MODEL_CHARS)
    if provider is None:
        # Stock formula-shaped provider ("=2+5") is a record to
        # export escaped (csv_guard), not a row to drop
        # (usage-ledger-check); other identity garbage stays out.
        raw_provider = getattr(record, "provider", None)
        if type(raw_provider) is str and raw_provider[:1] in (
                "=", "+", "-", "@"):
            provider = _cost_text_or_none(
                raw_provider, MAX_USAGE_MODEL_CHARS) or None
    stamp = cost_timestamp_or_none(
        getattr(record, "timestamp", None))
    resource = cost_label_or_none(
        getattr(record, "resource_id", None),
        MAX_USAGE_ID_CHARS, required=False)
    description = _cost_text_or_none(
        getattr(record, "description", None),
        MAX_COST_DESCRIPTION_CHARS)
    record_id = cost_label_or_none(
        getattr(record, "record_id", None), MAX_USAGE_ID_CHARS)
    metadata = getattr(record, "metadata", None)
    if (amount is None or provider is None or stamp is None
            or resource is None or description is None
            or record_id is None
            or type(metadata) is not dict):
        return None
    return {
        "record_id": record_id, "timestamp": stamp,
        "category": category, "amount": amount,
        "provider": provider,
        "resource_id": resource or None,
        "description": description,
        "metadata": cost_metadata_or_empty(metadata)}


def cost_suggestion_view_or_none(item: Any) -> Optional[dict]:
    """Cleaned optimization-suggestion view, else None."""
    title = cost_label_or_none(
        getattr(item, "title", None), MAX_COST_MODEL_CHARS,
        identity=False)
    description = _cost_text_or_none(
        getattr(item, "description", None),
        MAX_COST_DESCRIPTION_CHARS)
    savings = cost_tracker_amount_or_none(
        getattr(item, "estimated_savings", None))
    category = _vocab_or_none(
        enum_raw_or_none(getattr(item, "category", None)),
        COST_TRACKER_CATEGORIES)
    priority = _vocab_or_none(
        getattr(item, "priority", None), COST_PRIORITIES)
    actions = getattr(item, "action_items", None)
    if (title is None or description is None
            or savings is None
            or category is None or priority is None
            or type(actions) not in (list, tuple)
            or len(actions) > MAX_COST_ACTION_ITEMS):
        return None
    cleaned = []
    for action in actions:
        label = _cost_text_or_none(
            action, MAX_COST_DESCRIPTION_CHARS)
        if label is None:
            return None
        cleaned.append(label)
    return {
        "title": title, "description": description,
        "estimated_savings": savings, "category": category,
        "priority": priority, "action_items": cleaned}


def cost_forecast_view_or_none(item: Any) -> Optional[dict]:
    """Cleaned cost-forecast view, else None."""
    period = cost_period_or_none(
        enum_raw_or_none(getattr(item, "period", None)))
    projected = cost_tracker_amount_or_none(
        getattr(item, "projected_cost", None))
    historical = cost_tracker_amount_or_none(
        getattr(item, "historical_avg", None))
    trend = _vocab_or_none(
        getattr(item, "trend", None), COST_TRENDS)
    confidence = cost_threshold_or_none(
        getattr(item, "confidence", None))
    basis = cost_count_or_none(
        getattr(item, "basis_points", None))
    if (period is None or projected is None
            or historical is None or trend is None
            or confidence is None or basis is None):
        return None
    return {
        "period": period, "projected_cost": projected,
        "historical_avg": historical, "trend": trend,
        "confidence": confidence, "basis_points": basis}


def cost_budget_view_or_none(budget: Any) -> Optional[dict]:
    """Cleaned tracker budget view, else None (fail closed).

    Tampered spend/limit/alerts must read over-budget with
    zero remaining, never crash the verdict properties or
    record_cost after the record was appended."""
    from .ratio_value import bounded_ratio
    from .usage_value import MAX_USAGE_MODEL_CHARS

    name = cost_label_or_none(
        getattr(budget, "name", None), MAX_USAGE_MODEL_CHARS)
    limit = cost_tracker_amount_or_none(
        getattr(budget, "limit", None))
    spend = cost_money_or_none(
        getattr(budget, "current_spend", None))
    period = cost_period_or_none(
        enum_raw_or_none(getattr(budget, "period", None)))
    category_raw = enum_raw_or_none(
        getattr(budget, "category", None))
    category = None if category_raw is None else _vocab_or_none(
        category_raw, COST_TRACKER_CATEGORIES)
    space = cost_label_or_none(
        getattr(budget, "space_id", None),
        MAX_COST_SPACE_CHARS, required=False)
    fired_raw = getattr(budget, "alerts_fired", None)
    if (name is None or limit is None or spend is None
            or period is None or space is None
            or (category_raw is not None and category is None)
            or type(fired_raw) not in (set, list, tuple)
            or len(fired_raw) > 1000):
        return None
    fired = set()
    for raw in fired_raw:
        if type(raw) not in (int, float):
            return None
        ratio = bounded_ratio(raw, low=0.0, high=1.0)
        if ratio is None or ratio == 0:
            return None
        fired.add(ratio)
    return {
        "name": name, "limit": limit, "current_spend": spend,
        "period": period, "category": category,
        "space_id": space, "alerts_fired": fired}


#: Body residual faces (cost-check-e 2026-12-27): evil
#: str/int/float/dict hooks impersonated period/count/money/
#: verdict shapes, secret-shaped labels/text rode into
#: records, policy-name lookup was unbounded, anomaly bots
#: unbounded (a sidecar call per row).
#:
#: CLI budget/alert faces (cost-check-d 2026-12-27): the
#: in-memory CLI manager accepted negative amount/spent
#: (spent below zero reads as headroom), junk period words,
#: negative/huge alert thresholds and junk stamps, and
#: tampered budget/alert rows crashed the list reads.
MAX_COST_CLI_ALERTS = 1000
MAX_COST_CLI_THRESHOLD_PCT = 1000.0


def _cost_cli_money_or_none(value: Any) -> Optional[float]:
    """Strict CLI money: true number, finite, >= 0, capped.

    Unlike ``cost_money_or_none`` numeric strings refuse:
    the CLI dataclass contract never accepted them."""
    if type(value) not in (int, float):
        return None
    try:
        amount = float(value)
    except (OverflowError, ValueError):
        return None
    if amount != amount or amount in (
            float("inf"), float("-inf")) or amount < 0 \
            or amount > MAX_COST_TRACKER_AMOUNT:
        return None
    return 0.0 if amount == 0 else amount


def _cost_cli_stamp_or_none(value: Any) -> Optional[str]:
    """ISO datetime stamp text, else None (junk refuses).

    Far-future (9999) and ancient (0001) stamps rode CLI
    budget/alert rows as created/triggered times
    (cost-check-i); a stamp outside [2000, now+7d skew]
    is garbage, never a fresh budget."""
    from datetime import datetime, timedelta, timezone

    if type(value) is not str or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        try:
            parsed = parsed.astimezone(timezone.utc).replace(
                tzinfo=None)
        except OverflowError:
            return None  # extreme stamp, UTC out of range (a26)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if parsed < datetime(2000, 1, 1) \
            or parsed > now + timedelta(days=7):
        return None
    return value


def cost_cli_alert_view_or_none(alert: Any) -> Optional[dict]:
    """Cleaned CLI budget-alert view, else None."""
    name = cost_label_or_none(
        getattr(alert, "name", None), MAX_COST_NAME_CHARS)
    threshold = _cost_cli_money_or_none(
        getattr(alert, "threshold_pct", None))
    triggered = getattr(alert, "triggered", None)
    triggered_at = getattr(alert, "triggered_at", None)
    if name is None or threshold is None \
            or threshold > MAX_COST_CLI_THRESHOLD_PCT \
            or not isinstance(triggered, bool) \
            or (triggered_at is not None
                and _cost_cli_stamp_or_none(triggered_at) is None):
        return None
    return {"name": name, "threshold_pct": threshold,
            "triggered": triggered,
            "triggered_at": triggered_at}


def cost_cli_budget_view_or_none(budget: Any) -> Optional[dict]:
    """Cleaned CLI budget view, else None (fail closed).

    Tampered rows read None so list faces skip them; junk
    alert rows inside a sound budget drop, never crash."""
    name = cost_label_or_none(
        getattr(budget, "name", None), MAX_COST_NAME_CHARS)
    amount = _cost_cli_money_or_none(
        getattr(budget, "amount", None))
    spent = _cost_cli_money_or_none(
        getattr(budget, "spent", None))
    period = cost_period_or_none(getattr(budget, "period", None))
    category_raw = getattr(budget, "category", None)
    category = None if category_raw is None else cost_label_or_none(
        category_raw, MAX_COST_NAME_CHARS, required=False)
    created_at = _cost_cli_stamp_or_none(
        getattr(budget, "created_at", None))
    alerts_raw = getattr(budget, "alerts", None)
    if name is None or amount is None or spent is None \
            or period is None \
            or (category_raw is not None and not category) \
            or created_at is None \
            or type(alerts_raw) is not list:
        return None
    # Junk alerts must not hide a real triggered alert
    # behind the raw cap (cost-check-j).
    alerts = []
    for raw in alerts_raw[:10000]:
        if len(alerts) >= MAX_COST_CLI_ALERTS:
            break
        view = cost_cli_alert_view_or_none(raw)
        if view is not None:
            alerts.append(view)
    return {"name": name, "amount": amount, "period": period,
            "category": category or None, "spent": spent,
            "alerts": alerts, "created_at": created_at}
