"""Report shape judgement sole authority (report-check 20261227).

Reports are built from live/stored state that may be tampered:
garbage counts must never crash a KPI report or fake a success
rate, container names/types must never ride into a report, a
garbage agent/task registry must never crash reporting, and a
stored SEO report row must be whitelist-cleaned before it is
listed. Report contract envelopes (data/intel/artifact/usage/
eval TS cores) are judged here too (report-check-b): garbage
space/method/params never ride IPC, error/transport text never
echoes secrets. Boot/death, compliance, backup and digest
reports are judged elsewhere and are not re-judged here.
"""
from __future__ import annotations

import math
import unicodedata
from itertools import islice
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import shadow_spelling as _shadow_spelling
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_report_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_report_method = _failure_method_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import RAISE_VERDICT_KEYS

__all__ = [
    "report_count", "report_text", "report_text_list",
    "report_rate", "report_avg_latency", "report_mapping",
    "clean_seo_report_row", "judged_report_space",
    "judged_report_method", "judged_report_params",
    "report_error_parts", "judged_report_title",
    "judged_report_columns", "judged_report_fmt",
    "judged_report_verdict", "judged_csv_prefixes",
    "judged_summary_agg", "judged_report_indices",
    "judged_eval_report", "judged_report_cell",
    "clean_kpi_report_row", "clean_employee_stats_row",
    "judged_report_vocab",
    "judged_report_identity", "report_markdown_text",
    "judged_fleet_timestamp", "clean_fleet_routine_row",
    "clean_fleet_circuit_row", "clean_fleet_status_map",
    "clean_fleet_queue_view", "clean_fleet_ledger_view",
    "clean_fleet_pumps_view",
]

_MAX_COUNT = 10 ** 12
_MAX_TEXT = 200
_MAX_ITEMS = 100
_MAX_RAW = 8192


def _unsafe(text: str) -> bool:
    # report-check-f: noncharacters/invisible fillers too
    # (audit authority per char); ZWNJ/ZWJ keep for real text.
    # report-check-g: private-use/unassigned/enclosing marks
    # are invisible shadow padding on a visible name, and a
    # leading combining mark has no base to belong to.
    from src.common.audit_value import _unsafe as _audit_unsafe
    if text and unicodedata.category(text[0]).startswith("M"):
        return True
    return any(_audit_unsafe(ch) or unicodedata.category(ch) in
               ("Zl", "Zp", "Co", "Cn", "Me")
               or "\u20d0" <= ch <= "\u20f0"
               or "\ufe20" <= ch <= "\ufe2f" for ch in text)


def _secret(text: str) -> bool:
    # report-check-f: separator-split spellings
    # (``sk-|<token>`` / ``s.k.-<token>``) judge as the secret.
    # report-check-g: every separator spelling judges the
    # same (``sk@-``/``sk#-``/``sk+-``/``ghp@_`` rode past
    # the ``.|:_/`` compact scan; owner-check-l shape).
    import re
    from src.common.audit_value import _split_secret
    from src.common.distill_value import secret_shaped
    # report-check-i: entity/percent-encoded spellings
    # (``&#115;k-`` / ``%73k-``) rode report text/cell/title
    # while distill/trello already refused them; decoded
    # copies judge by that authority, prose keeps.
    if secret_shaped(text) or _split_secret(text):
        return True
    compact = re.sub(r"[^A-Za-z0-9_-]", "", text)
    # report-check-l: joining spaced prose with _/- minted a
    # field name (token count 5 -> token_count_5) that the
    # session authority now reads secret; spaced text judges
    # by the compact spelling only, prose keeps.
    variants = (compact,) if " " in text else (
        compact, compact.replace("_", "-"),
        compact.replace("-", "_"),
        re.sub(r"[^A-Za-z0-9]+", "_", text),
        re.sub(r"[^A-Za-z0-9]+", "-", text),
        re.sub(r"[^A-Za-z0-9-]", "", text),
        re.sub(r"[^A-Za-z0-9_]", "", text))
    return any(variant != text and _split_secret(variant)
               for variant in variants)


def _encoded_shadow(text: str) -> bool:
    """Percent-encoded structural spelling of an identity.

    ``alice%3aads`` / ``%2e%2e%2falice`` / double-encoded
    forms are the colon/slash identity they decode to, never
    a second row beside it (consent-check-i shape).  A bare
    percent (``100% coverage``) is not an encoding.
    """
    import re
    current = text
    for _ in range(3):
        decoded = re.sub(
            r"%([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), current)
        if decoded == current:
            return False
        introduced = [chr(int(m.group(1), 16)) for m in
                      re.finditer(r"%([0-9a-fA-F]{2})", current)]
        if any(ch in ":/\\.\x00" for ch in introduced):
            return True
        current = decoded
    return current != text


def _identity_text(value: Any, *, strict_colon: bool = False) -> str:
    """Identity-bearing report text; second identities blank.

    Namespace/reserved/Windows-alias/trailing-dot/encoded
    spellings (``agent:alice`` beside ``alice``, ``CON``,
    ``alice.``, ``alice%3aads``) rode as employee/agent/seo
    identities while approval/principal already refused
    them (report-check-g).  Judgement delegates to the
    principal/path authorities; generic report text (model
    ``llama3:8b``, scope ``read:docs``) is not judged here.
    """
    text = report_text(value)
    if not text:
        return ""
    from src.common.catalog_value import _label_shape_refused
    from src.common.grant_value import (
        _identity_shape_refused as _grant_shape_refused)
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        reserved_principal_identity)
    # report-check-h: edge-punctuation / traversal / entity /
    # $-device / wrapped-reserved spellings (.alice, (alice),
    # alice//bob, &#97;lice, conin$, (null)) rode beside the
    # bare identity while binding/catalog already refused
    # them; shape judgement delegates to the catalog label
    # authority, edge judgement mirrors binding.
    # report-check-k: synonym/non-ASCII namespace, leet-
    # reserved and variant-separator spellings (account:alice,
    # human\u5bc6alice, nu11, alice\u2022bob) rode beside the bare
    # identity while grant already refused them; shape
    # judgement delegates to that authority.
    # report-check-l: space synonym-namespace identity
    # (teacher account:alice) rode beside the bare identity
    # while the joined spelling already refused; each
    # whitespace token judges by the grant authority.
    if any(any(ch.isalnum() for ch in token)
           and _grant_shape_refused(token)
           for token in text.split()) \
            or _grant_shape_refused(text) \
            or reserved_principal_identity(text) \
            or _windows_alias_stem(text) \
            or text.endswith(".") or _encoded_shadow(text) \
            or _label_shape_refused(text) \
            or ".." in text or "\\" in text \
            or unicodedata.category(text[0]).startswith(("P", "S")) \
            or unicodedata.category(text[-1]).startswith("P") \
            or any(ch in text for ch in ";|<>?#,") \
            or any(ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f"
                   or "\U000e0100" <= ch <= "\U000e01ef"
                   for ch in text):
        # report-check-i: separator/angle/query/fragment
        # spellings (alice;bob, alice?x=1) and invisible
        # variation-selector/CGJ padding rode beside the
        # bare identity; email/dotted/colon names keep.
        return ""
    if strict_colon and ":" in text:
        return ""
    return text


def judged_report_identity(value: Any, *,
                           strict_colon: bool = False) -> str:
    """Identity-bearing report field; second identities blank.

    The producer faces (employee/agent_type) judge by the
    same authority as the stored-row cleaner, never generic
    text beside it (report-check-h).
    """
    return _identity_text(value, strict_colon=strict_colon)


_MARKDOWN_ESCAPE = "\\`*_[]()#|~<>&"


def report_markdown_text(value: Any) -> str:
    """Text escaped for a markdown report face.

    A title/cell ``[click](javascript:...)`` or
    ``![x](tracker)`` rendered as a live link/image in the
    markdown report while HTML escaped and CSV neutralised
    formulas (report-check-h); autolinks
    ``<https://...>``, raw HTML and entities rendered live
    too (report-check-i).  Only the markdown face escapes,
    CSV/HTML keep the plain text.
    """
    if type(value) is not str:
        return ""
    return "".join(
        "\\" + ch if ch in _MARKDOWN_ESCAPE
        else " " if ch in "\r\n" else ch
        for ch in value)


def _canonical_text(value: Any, cap: int) -> str:
    """NFKC + Zs folding + whitespace collapse: one identity.

    Fullwidth/NBSP/multi-space spellings are not second rows;
    homoglyph/filler/noncharacter, pure-punctuation and
    split-secret text read blank.  Pure non-Latin and
    café/★ keep (report-check-f).
    """
    if type(value) is not str or len(value) > _MAX_RAW:
        return ""
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", value))
    text = " ".join(text.split())
    if not text or _unsafe(text) or _shadow_spelling(text):
        return ""
    from src.common.approval_value import _bare_email
    if not _bare_email(text):
        # report-check-k: labelled PII/bank-pin/leet-sensitive
        # text rode report text/title while mascot/grant
        # already refused it; judgement delegates to the
        # mascot labelled authority.  A bare email is a
        # legitimate identity (principal定版), never a secret.
        from src.common.mascot_value import _labelled_bad_text
        if _secret(text) or _labelled_bad_text(text):
            return ""
    if not any(ch.isalnum()
               or unicodedata.category(ch).startswith("S")
               for ch in text):
        return ""
    return text[:cap]


def _squashed(text: str) -> str:
    from src.common.principal_names import shadow_fold_text
    return "".join(shadow_fold_text(text).split())


def _vocab(value: Any, vocab) -> Optional[str]:
    """Vocabulary word by exact or shadow spelling, else None."""
    if type(value) is not str or len(value) > 64 or type(vocab) not in (
            tuple, list, set, frozenset, dict) \
            or len(vocab) > 10000:
        # ci-other-cluster-b12: unbounded vocab ran shadow
        # judgement per word; oversized vocab reads unknown.
        return None
    folded = _squashed(value)
    # report-check-k: wrapped/leet spellings ([pending],
    # appr0ved) read unknown and hid the status; shadow
    # judgement delegates to the retention authority.
    from src.common.retention_value import shadow_word
    shadow = shadow_word(value)
    for word in vocab:
        if type(word) is str and (folded == _squashed(word)
                                  or (shadow and shadow == shadow_word(word))):
            return word
    return None


def _fields(value: Any, known) -> Optional[dict]:
    """Known fields by exact/shadow spelling; conflict None.

    Unknown keys are dropped here; callers that refuse unknown
    keys check the raw exact key set themselves.
    """
    if type(value) is not dict:
        return None
    from src.common.audit_value import _shadow_fields
    return _shadow_fields(value, known)


def _exact_keys(value: dict) -> Optional[set]:
    if any(type(key) is not str for key in value):
        return None
    return set(value)


def _bounded_float(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        return None
    result = float(value)
    if not math.isfinite(result):
        return None
    return 0.0 if result == 0 else result


def report_count(value: Any) -> int:
    """True non-negative int count only; garbage reads 0."""
    if type(value) is not int:
        return 0
    if value < 0:
        return 0
    return min(value, _MAX_COUNT)


def report_text(value: Any, fallback: str = "") -> str:
    """Bounded real text only; containers/numbers read fallback."""
    text = _canonical_text(value, _MAX_TEXT)
    if text:
        return text
    return _canonical_text(fallback, _MAX_TEXT)


def report_text_list(value: Any) -> list:
    """Bounded list of bounded real text items only.

    Garbage prefix rows must not mask real items past the
    output cap; the scan itself stays bounded and canonical
    duplicates collapse (report-check-f).
    """
    if type(value) not in (list, tuple):
        return []
    out, seen = [], set()
    plain_seen, shadow_seen = set(), set()
    from src.common.grant_value import _shadow_dup
    for item in value[:10000]:
        text = _identity_text(item)
        # kpi-check-d: case/shadow spellings (Coder beside
        # coder) are one type, never three beside one agent.
        fold = _squashed(text) if text else ""
        if text and fold not in seen \
                and not _shadow_dup(text, plain_seen,
                                    shadow_seen):
            seen.add(fold)
            out.append(text)
            if len(out) >= _MAX_ITEMS:
                break
    return out


def report_rate(completed: Any, failed: Any) -> float:
    """Success percent from judged counts; no work reads 0.

    kpi-check-d: the display cap must not distort the rate
    (1e13 done beside 1e12 failed read 50%%); the ratio uses
    the raw exact counts, scaled so giant ints stay cheap.
    """
    done = completed if type(completed) is int \
        and completed > 0 else 0
    bad = failed if type(failed) is int and failed > 0 else 0
    total = done + bad
    if total == 0:
        return 0
    shift = max(0, total.bit_length() - 128)
    return (done >> shift) / (total >> shift) * 100


def report_avg_latency(total_ms: Any, completed: Any,
                       failed: Any) -> float:
    """Finite non-negative average latency; garbage reads 0."""
    total = _bounded_float(total_ms)
    count = report_count(completed) + report_count(failed)
    if total is None or total < 0 or count == 0:
        return 0
    # kpi-check: a tampered 1e308 total never rides as the
    # average; cap like aggregate_latency, -0.0 reads 0.0.
    return min(total / count, 1e12) + 0.0


def report_mapping(value: Any) -> dict:
    """Real dict registry with bounded text keys only.

    Canonical duplicate keys keep the first row, never
    overwrite it; garbage prefix rows must not mask real
    keys (report-check-f).
    """
    if type(value) is not dict:
        return {}
    out, seen = {}, set()
    plain_seen, shadow_seen = set(), set()
    from src.common.grant_value import _shadow_dup
    for key, item in islice(value.items(), 100000):
        text = _identity_text(key)
        # kpi-check-c: case/shadow spellings (a beside A) are
        # one registry identity, never a second agent/employee
        # double-counting its work; first row wins.
        fold = _squashed(text) if text else ""
        if text and fold not in seen \
                and not _shadow_dup(text, plain_seen,
                                    shadow_seen):
            seen.add(fold)
            out[text] = item
            if len(out) >= 10000:
                break
    return out


def _score(value: Any) -> float:
    score = _bounded_float(value)
    if score is None or score < 0 or score > 100:
        return 0
    return int(score) if score == int(score) else score


def _issues(value: Any) -> list:
    if type(value) is not list:
        return []
    out, seen = [], set()
    for item in value[:10000]:
        fields = _fields(item, ("code", "detail"))
        if fields is None:
            continue
        code = report_text(fields.get("code"))
        detail = report_text(fields.get("detail"))
        if (code or detail) and (code, detail) not in seen:
            seen.add((code, detail))
            out.append({"code": code, "detail": detail})
            if len(out) >= _MAX_ITEMS:
                break
    return out


def clean_seo_report_row(row: Any, space: str) -> Optional[dict]:
    """Whitelist-clean one stored SEO report row for ``space``.

    Non-dict rows and other spaces read None; unknown fields
    (which may carry secrets) never ride into the listing.
    Shadow field/space spellings are that field/space, never
    an absent one beside it; exact+shadow conflicts refuse
    (report-check-f).
    """
    fields = _fields(row, ("id", "space_id", "engine", "title",
                           "word_count", "score", "issues"))
    if fields is None or type(space) is not str:
        return None
    canonical_space = unicodedata.normalize("NFKC", space).strip()
    row_space = fields.get("space_id")
    if type(row_space) is not str or \
            unicodedata.normalize("NFKC", row_space).strip() \
            != canonical_space:
        return None
    return {
        "id": _identity_text(fields.get("id")),
        "space_id": canonical_space,
        "engine": _identity_text(fields.get("engine")),
        "title": report_text(fields.get("title")),
        "word_count": report_count(fields.get("word_count")),
        "score": _score(fields.get("score")),
        "issues": _issues(fields.get("issues")),
    }


def judged_report_vocab(value: Any, vocab) -> str:
    """Vocabulary word by exact/shadow spelling, else "".

    A shadow ``pending``/``completed`` is that status, never
    an absent one hiding the work (kpi-check).
    """
    return _vocab(value, vocab) or ""


_KPI_FIELDS = (
    "employee_name", "agent_count", "agent_types",
    "total_tasks_submitted", "completed_tasks", "failed_tasks",
    "success_rate", "agent_stats", "pending_tasks",
    "running_tasks",
)


def _agent_stats(value: Any) -> dict:
    """Cleaned per-agent KPI stats; canonical ids, first wins,
    rate derived from judged counts, latency bounded."""
    out = {}
    for agent_id, stat in report_mapping(value).items():
        if ":" in agent_id:
            continue
        fields = _fields(stat, ("agent_type", "completed",
                                "failed", "success_rate",
                                "avg_latency_ms"))
        if fields is None:
            continue
        completed = report_count(fields.get("completed"))
        failed = report_count(fields.get("failed"))
        latency = _bounded_float(fields.get("avg_latency_ms"))
        out[agent_id] = {
            "agent_type": _identity_text(
                fields.get("agent_type")),
            "completed": completed,
            "failed": failed,
            "success_rate": report_rate(completed, failed),
            # kpi-check-c: an average over zero work is a fake
            # latency beside no tasks; producer reads 0 there.
            "avg_latency_ms": (
                min(latency, 1e12) + 0.0
                if latency is not None and latency >= 0
                and completed + failed > 0 else 0),
        }
    return out


def _raw_count(value: Any, stats: dict, key: str) -> int:
    """Uncapped judged count for the rate: the claimed raw
    count reconciled upward with the per-agent sums."""
    raw = value if type(value) is int and value > 0 else 0
    return max(raw, sum(s[key] for s in stats.values()))


def clean_kpi_report_row(row: Any) -> Optional[dict]:
    """Whitelist-clean one KPI report row (kpi-check).

    Shadow fields are that field, exact+shadow conflicts and
    evil keys refuse the row, unknown/secret fields never
    ride, the success rate is derived from judged counts
    (never the stored claim), submitted is never below
    completed+failed, and agent_count matches the cleaned
    agent_stats when stats are present.  A garbage prefix
    must not mask real fields: the scan is bounded, the
    fields are read by name regardless of position.
    """
    if type(row) is not dict:
        return None
    keys = list(islice(row, 100000))
    if any(type(key) is not str for key in keys):
        return None
    fields = _fields({key: row[key] for key in keys}, _KPI_FIELDS)
    if fields is None:
        return None
    completed = report_count(fields.get("completed_tasks"))
    failed = report_count(fields.get("failed_tasks"))
    pending = report_count(fields.get("pending_tasks"))
    running = report_count(fields.get("running_tasks"))
    stats = _agent_stats(fields.get("agent_stats"))
    # kpi-check-b: per-agent sums above the totals and
    # pending/running work above submitted rode beside the
    # reconciled terminal counts; totals reconcile upward
    # with every judged row beside them, capped like counts.
    completed = min(_MAX_COUNT, max(
        completed, sum(s["completed"] for s in stats.values())))
    failed = min(_MAX_COUNT, max(
        failed, sum(s["failed"] for s in stats.values())))
    # kpi-check-d: each part caps at _MAX_COUNT, so the
    # submitted cap is the parts bound; capping submitted at
    # _MAX_COUNT read below its own parts (and the pool sum).
    submitted = min(4 * _MAX_COUNT, max(report_count(
        fields.get("total_tasks_submitted")),
        completed + failed + pending + running))
    return {
        "employee_name": _identity_text(
            fields.get("employee_name"), strict_colon=True),
        # kpi-check-d: garbage agent_stats is no stats at
        # all; it must not hide the claimed agent count.
        "agent_count": (
            len(stats)
            if type(fields.get("agent_stats")) is dict
            else report_count(fields.get("agent_count"))),
        # kpi-check-c: types beside judged stats never read
        # empty; claimed types keep, else derive from stats.
        "agent_types": (
            report_text_list(fields.get("agent_types"))
            or report_text_list([
                s["agent_type"] for s in stats.values()
                if s["agent_type"]])),
        "total_tasks_submitted": submitted,
        "completed_tasks": completed,
        "failed_tasks": failed,
        "success_rate": report_rate(
            _raw_count(fields.get("completed_tasks"), stats,
                       "completed"),
            _raw_count(fields.get("failed_tasks"), stats,
                       "failed")),
        "agent_stats": stats,
        "pending_tasks": pending,
        "running_tasks": running,
    }


def clean_employee_stats_row(row: Any) -> dict:
    """Judged employee stats row (kpi-check-b).

    The roster/stats faces echoed raw name/counters: a
    secret name, container/negative/huge counts and
    submitted below completed+failed rode to the API.
    Counts judge like KPI counts, submitted reconciles
    upward with terminal work, garbage reads zero/blank.
    """
    fields = _fields(row, (
        "name", "agent_count", "total_tasks_submitted",
        "total_tasks_completed", "total_tasks_failed",
        "total_goals_submitted", "total_goals_completed",
        "total_goals_failed", "task_queue_length"))
    if fields is None:
        fields = {}
    completed = report_count(fields.get("total_tasks_completed"))
    failed = report_count(fields.get("total_tasks_failed"))
    goals_done = report_count(fields.get("total_goals_completed"))
    goals_failed = report_count(fields.get("total_goals_failed"))
    queue = report_count(fields.get("task_queue_length"))
    return {
        "name": _identity_text(fields.get("name"),
                               strict_colon=True),
        "agent_count": report_count(fields.get("agent_count")),
        # kpi-check-c: queued work was submitted too; a
        # submitted total below terminal+queued hid it.
        # kpi-check-d: submitted cap is the parts bound,
        # never below completed+failed+queued beside it.
        "total_tasks_submitted": min(3 * _MAX_COUNT, max(
            report_count(fields.get("total_tasks_submitted")),
            completed + failed + queue)),
        "total_tasks_completed": completed,
        "total_tasks_failed": failed,
        "total_goals_submitted": min(2 * _MAX_COUNT, max(
            report_count(fields.get("total_goals_submitted")),
            goals_done + goals_failed)),
        "total_goals_completed": goals_done,
        "total_goals_failed": goals_failed,
        "task_queue_length": queue,
    }


_fleet_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def _report_params_clean(value: Any, depth: int = 0) -> Any:
    """Drop sensitive/shadow keys and labelled values.

    report-check-l: bank_account/pin_code/magic_link/
    credit_score keys (nested ssh_key too), synonym-
    namespace and leet shadow keys beside the bare key,
    and labelled values rode report IPC params beside the
    clean facts while cron/schedule params already dropped
    them.  Judgement delegates to the privacy plaintext-
    field, mascot namespace/labelled and retention shadow
    authorities; first spelling wins, author/token_count/
    country_code/bare email keep.
    """
    if depth > 8:
        return None
    if type(value) is dict:
        from src.common.mascot_value import (
            _labelled_bad_text, _space_token_identity_refused,
            _synonym_namespace_refused)
        from src.common.privacy_value import (
            _is_plaintext_field)
        from src.common.retention_value import shadow_word
        result = {}
        seen: set = set()
        for key, item in value.items():
            # ci49: typed numeric fact keys (kind/value/
            # special) are the IPC fact shape, not sensitive
            # fields; dropping value made every int summary
            # read as overflow in the TS core.
            if type(key) is not str or (
                    key not in ("kind", "value", "special")
                    and not (key.endswith("_token")
                             and type(item) is int)
                    and (_is_plaintext_field(key)
                         or _synonym_namespace_refused(key))):
                continue
            folded = shadow_word(key)
            if folded in seen:
                continue
            cleaned = _report_params_clean(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            # ci A46: typed integer *_text facts are the IPC
            # fact shape (rss_text/total_text), not labelled
            # text; an 11-digit byte total starting 1[3-9]
            # reads phone-shaped and was dropped, so the TS
            # core refused its own producer's total_text
            # (CI 52942131630 psutil real readings).
            if type(cleaned) is str and not (
                    key.endswith("_text") and cleaned
                    and all(ch in "0123456789-"
                            for ch in cleaned)
                    and cleaned.count("-") == (
                        1 if cleaned.startswith("-") else 0)
                    and any(ch.isdigit() for ch in cleaned)) and (
                    _labelled_bad_text(cleaned)
                    or _space_token_identity_refused(cleaned)):
                continue
            seen.add(folded)
            result[key] = cleaned
        return result
    if type(value) is list:
        result = []
        for item in value:
            cleaned = _report_params_clean(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            result.append(cleaned)
        return result
    return value


def judged_report_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    judged = failure_params_or_none(value)
    if judged is None:
        return None
    return _report_params_clean(judged)


def report_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    from src.common.mascot_value import _labelled_bad_text
    parts = failure_error_parts(error)
    # report-check-l: labelled message/params rode the
    # error face beside the judged report text/params.
    if parts["message"] == "model failure core refused" \
            or _labelled_bad_text(parts["message"]):
        parts["message"] = fallback
    parts["params"] = judged_report_params(parts["params"]) or {}
    return parts


_RENDER_FMTS = ("markdown", "csv", "html")
_VERDICT_ACTIONS = frozenset({
    "proceed", "refuse_space", "refuse_fmt", "refuse_columns",
    "refuse_rows", "refuse_row_dict", "refuse_unknown",
    "use_default_title", "use_title", "csv_prefixes",
    "summary", "no_summary", "raise_overflow", "raise",
})


def judged_report_title(value: Any) -> str:
    """Exact bounded single-line title; garbage reads blank.

    Container titles previously str()-ified their repr (secrets
    included) into the report; newlines injected headings.
    Canonical spelling is one title identity (report-check-f).
    """
    if type(value) is not str or len(value) > _MAX_RAW:
        return ""
    if _unsafe("".join(ch for ch in value
                       if ch not in "\n\t\r")):
        return ""
    folded = "".join(
        ch if ch.isprintable()
        or unicodedata.category(ch) == "Zs" else " "
        for ch in value)
    return _canonical_text(folded, 500)


def judged_report_columns(value: Any) -> Optional[list]:
    """Exact bounded single-line column names; garbage None.

    Canonical duplicates (fullwidth/NBSP spellings) are one
    column, never two (report-check-f).
    """
    if type(value) not in (list, tuple) or not value or \
            len(value) > 256:
        return None
    out = []
    for item in value:
        if type(item) is not str or len(item) > 200 or \
                any(ch in "\n\t\r" for ch in item):
            return None
        text = _canonical_text(item, 200)
        if not text and item.strip() != "*":
            return None
        out.append(text or "*")
    if len(set(out)) != len(out):
        return None
    return out


def judged_report_fmt(value: Any) -> Optional[str]:
    """Whitelisted format by exact/shadow spelling; else None."""
    return _vocab(value, _RENDER_FMTS)


def judged_report_verdict(value: Any) -> Optional[dict]:
    """Plain-dict TS verdict with a known action; else None.

    Non-dict verdicts crashed unwrap in the adapter and a
    container action/source rode repr into the raise.
    Shadow field/action spellings read their true value;
    exact+shadow conflicts and evil keys refuse
    (report-check-f).
    """
    known = ("action", "source", "fmt_class", "prefixes",
             "summary", "op")
    keys = _exact_keys(value) if type(value) is dict else None
    if keys is None:
        return None
    fields = _fields(value, known)
    if fields is None or len(fields) != len(keys):
        return None
    action = _vocab(fields.get("action"), _VERDICT_ACTIONS)
    if action is None:
        return None
    # report-check-h: exact TS action shapes.  Fields beside
    # the wrong action are a second verdict riding the first;
    # the raise_overflow op and the fmt-phase "other" class
    # are true TS shapes that previously read malformed.
    shapes = {
        "proceed": ({"action"}, {"action", "fmt_class"}),
        "raise": (RAISE_VERDICT_KEYS,),
        "csv_prefixes": ({"action", "prefixes"},),
        "summary": ({"action", "summary"},),
        "raise_overflow": ({"action", "op"},),
    }
    if set(fields) not in shapes.get(action, ({"action"},)):
        return None
    out = dict(fields)
    out["action"] = action
    if action == "raise":
        source = _canonical_text(fields.get("source"), 128)
        if not source:
            return None
        out["source"] = source
    if "fmt_class" in out:
        fmt = _vocab(out.get("fmt_class"),
                     (*_RENDER_FMTS, "other"))
        if fmt is None:
            return None
        out["fmt_class"] = fmt
    if action == "raise_overflow":
        if _vocab(out.get("op"), ("int_to_float",)) is None:
            return None
        out["op"] = "int_to_float"
    # report-check-g/h: verdict content never rides unjudged
    # -- non-bool prefixes and secret summary keys/values
    # rode through beside the judged action.
    if "prefixes" in out and (
            type(out["prefixes"]) is not list
            or any(type(item) is not bool
                   for item in out["prefixes"])):
        return None
    if "summary" in out:
        summary = out["summary"]
        if type(summary) is not dict \
                or _exact_keys(summary) is None:
            return None
        sfields = _fields(
            summary, ("count", "sum", "avg", "min", "max"))
        if sfields is None or set(sfields) != {
                "count", "sum", "avg", "min", "max"} \
                or len(sfields) != len(summary) \
                or type(sfields.get("count")) is not int \
                or not 1 <= sfields["count"] <= _MAX_COUNT \
                or any(_summary_fact(sfields.get(key)) is None
                       for key in ("sum", "avg", "min", "max")):
            return None
        # report-check-i: the verdict summary face judged
        # shape only -- min above max, a NaN avg beside a
        # finite sum and impossible bounds rode beside the
        # judged action while judged_summary_agg refused
        # them; one consistency authority for both faces.
        if judged_summary_agg(
                dict(sfields), sfields["count"]) is None:
            return None
        out["summary"] = dict(sfields)
    if type(out.get("prefixes")) is list:
        out["prefixes"] = list(out["prefixes"])
    return out


def judged_csv_prefixes(value: Any, expected: int) -> Optional[list]:
    """Exact bool list of exactly ``expected``; else None.

    A short list crashed with StopIteration and a bare string
    was iterated character by character (every cell prefixed).
    """
    if type(value) is not list or len(value) != expected:
        return None
    if any(type(item) is not bool for item in value):
        return None
    return list(value)


def _summary_fact(value: Any) -> Optional[float]:
    # TS core emits {kind, value, special}; check probes use
    # {value} / {value, special}. Both are the true shape;
    # unknown extra fields still refuse (ci33-misc).
    fields = _fields(value, ("kind", "special", "value"))
    if fields is None or len(fields) != len(value):
        return None
    # report-check-h: the TS summary fact is kind float;
    # a special beside a garbage value (or an int kind
    # carrying 1.5) is a tampered fact presenting two
    # truths, never the special alone.
    if "kind" in fields and _vocab(
            fields.get("kind"), ("float",)) is None:
        return None
    special = _vocab(fields.get("special"),
                     ("nan", "inf", "-inf", "negzero")) \
        if fields.get("special") is not None else None
    if fields.get("special") is not None:
        if special is None or fields.get("value") is not None:
            return None
        # -0.0 presents as 0.0 (report-check-f consistency).
        return {"nan": float("nan"), "inf": float("inf"),
                "-inf": float("-inf"), "negzero": 0.0}[special]
    return _bounded_float(fields.get("value"))


def judged_summary_agg(value: Any, row_count: int) -> Optional[dict]:
    """TS summary aggregate in its true shape; else None.

    Container counts rode into the report and container fact
    values crashed float() with the garbage in the message.
    Shadow field spellings read their true value
    (report-check-f).
    """
    fields = _fields(value, ("count", "sum", "avg", "min", "max"))
    if fields is None or len(fields) != len(value):
        return None
    count = fields.get("count")
    if type(count) is not int or count != row_count or count < 1:
        return None
    out = {"count": count}
    for key in ("sum", "avg", "min", "max"):
        fact = _summary_fact(fields.get(key))
        if fact is None:
            return None
        out[key] = fact
    # report-check-g: specials must agree -- a NaN avg beside
    # a finite sum/min/max (or inf sum, finite avg) is a
    # tampered verdict presenting two truths at once.
    facts = [out[k] for k in ("sum", "avg", "min", "max")]
    if any(math.isnan(fact) for fact in facts) \
            and not all(math.isnan(fact) for fact in facts):
        return None
    if math.isinf(out["sum"]) != math.isinf(out["avg"]) \
            or (math.isinf(out["sum"])
                and (out["sum"] > 0) != (out["avg"] > 0)):
        return None
    if not math.isnan(out["min"]) \
            and not math.isnan(out["max"]) \
            and out["min"] > out["max"]:
        return None
    # report-check-h: a finite sum/avg cannot sit beside
    # an infinite min/max (it would have poisoned the
    # sum), avg always lies between min and max, and a
    # single row's four facts are the same number.
    if math.isfinite(out["sum"]) and not (
            math.isfinite(out["min"])
            and math.isfinite(out["max"])):
        return None
    if not any(math.isnan(out[k])
               for k in ("avg", "min", "max")) \
            and not out["min"] <= out["avg"] <= out["max"]:
        return None
    if count == 1 and not all(
            out[k] == out["sum"] or math.isnan(out[k])
            for k in ("avg", "min", "max")):
        return None
    if all(math.isfinite(out[k]) for k in
           ("sum", "avg", "min", "max")):
        if not out["min"] <= out["avg"] <= out["max"]:
            return None
        if abs(out["sum"] - out["avg"] * count) > \
                1e-6 * max(1.0, abs(out["sum"])):
            return None
        # report-check-i: with min and max both present the
        # sum is bounded -- count=2/min=0/max=100 can only
        # sum to 100, never 150 beside avg=75.
        tol = 1e-6 * max(1.0, abs(out["sum"]),
                         abs(out["min"]), abs(out["max"]))
        if out["sum"] < (count - 1) * out["min"] + out["max"] - tol \
                or out["sum"] > out["min"] \
                + (count - 1) * out["max"] + tol:
            return None
    return out


def judged_report_indices(value: Any, count: int) -> Optional[list]:
    """Exact in-bounds index list; -1 wrap/999 garbage reads None."""
    if type(value) is not list or len(value) > 100000 or \
            type(count) is not int or count < 0:
        return None
    if any(type(i) is not int or i < 0 or i >= count for i in value):
        return None
    if len(set(value)) != len(value):
        return None
    return list(value)


_EVAL_KEYS = frozenset({
    "total", "outcomes", "success_rate", "avg_score",
    "replan_rate", "escalation_rate", "human_checkpoint_rate",
    "feedback_types", "top_failures", "by_goal", "healthy",
})


def _eval_count(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 0, _MAX_COUNT)


def _eval_rate(value: Any) -> Optional[float]:
    rate = _bounded_float(value)
    return rate if rate is not None and 0 <= rate <= 1 else None


def _eval_code_rows(value: Any, decoded: int, keys: tuple) -> Optional[list]:
    if type(value) is not list or len(value) > 100000:
        return None
    out, seen = [], set()
    for item in value:
        raw_len = len(item) if type(item) is dict else -1
        item = _fields(item, keys)
        if item is None or set(item) != set(keys) or \
                len(item) != raw_len:
            return None
        code = item.get("code")
        if type(code) is not int or code < 0 or code >= decoded:
            return None
        if code in seen:
            return None
        seen.add(code)
        row = {"code": code}
        for key in keys:
            if key == "code":
                continue
            if key == "avg_score":
                score = _bounded_float(item.get(key))
                if score is not None and abs(score) > _MAX_COUNT:
                    score = None
                if score is None:
                    return None
                row[key] = score
            else:
                count = _eval_count(item.get(key))
                # report-check-h: distribution rows are
                # positive; a zero-count row is a fake row
                # beside the real distribution.  by_goal
                # success may legitimately be zero.
                if count is None or (
                        key in ("count", "total") and count < 1):
                    return None
                row[key] = count
        out.append(row)
    return out


def judged_eval_report(value: Any, *, outcomes: int,
                       feedback_types: int, feedbacks: int,
                       goals: int, staged_total: int) -> Optional[dict]:
    """TS eval-report verdict in its true shape; else None.

    Tampered healthy="false" read healthy, code=-1 wrapped to
    the wrong row, code=999/container counts crashed, NaN/9
    rates and negative totals rode into the report, and extra
    secret keys rode along (report-check-d).
    """
    raw_len = len(value) if type(value) is dict else -1
    value = _fields(value, _EVAL_KEYS)
    if value is None or set(value) != _EVAL_KEYS or \
            len(value) != raw_len:
        return None
    total = _eval_count(value.get("total"))
    if total is None or total > staged_total:
        return None
    if type(value.get("healthy")) is not bool:
        return None
    out = {"total": total, "healthy": value["healthy"]}
    for key in ("success_rate", "replan_rate",
                "escalation_rate", "human_checkpoint_rate"):
        rate = _eval_rate(value.get(key))
        if rate is None:
            return None
        out[key] = rate
    raw_avg = _bounded_float(value.get("avg_score"))
    if raw_avg is None or abs(raw_avg) > _MAX_COUNT:
        return None
    out["avg_score"] = raw_avg
    for key, decoded, keys in (
            ("outcomes", outcomes, ("code", "count")),
            ("feedback_types", feedback_types, ("code", "count")),
            ("top_failures", feedbacks, ("code", "count")),
            ("by_goal", goals, ("code", "total", "success",
                                "avg_score"))):
        rows = _eval_code_rows(value.get(key), decoded, keys)
        if rows is None:
            return None
        out[key] = rows
    if sum(r["count"] for r in out["outcomes"]) != total:
        return None
    if sum(r["count"] for r in out["feedback_types"]) != total:
        return None
    if sum(r["total"] for r in out["by_goal"]) != total:
        return None
    if any(r["success"] > r["total"] for r in out["by_goal"]):
        return None
    if any(r["count"] > total for r in out["top_failures"]):
        return None
    # report-check-h: the verdict must agree with itself --
    # healthy fabricated beside failing rates, a success
    # rate / avg score contradicting the by-goal counts,
    # non-rational rates, and top failures exceeding the
    # failures there were all rode as a true report.
    if total == 0:
        if not out["healthy"] or out["avg_score"] != 0 or any(
                out[key] != 0 for key in (
                    "success_rate", "replan_rate",
                    "escalation_rate", "human_checkpoint_rate")):
            return None
        return out
    if out["healthy"] != (out["success_rate"] >= 0.8
                          and out["escalation_rate"] <= 0.2):
        return None
    successes = sum(r["success"] for r in out["by_goal"])
    if abs(out["success_rate"] - successes / total) > 1e-9:
        return None
    weighted = sum(r["avg_score"] * r["total"]
                   for r in out["by_goal"]) / total
    if abs(out["avg_score"] - weighted) > \
            1e-6 * max(1.0, abs(weighted)):
        return None
    for key in ("success_rate", "replan_rate",
                "escalation_rate", "human_checkpoint_rate"):
        if abs(out[key] * total
               - round(out[key] * total)) > 1e-6:
            return None
    failures = total - successes
    top = out["top_failures"]
    if sum(r["count"] for r in top) > failures or any(
            top[i]["count"] < top[i + 1]["count"]
            for i in range(len(top) - 1)):
        return None
    return out


def judged_report_cell(value: Any) -> str:
    """Exact bounded cell text; evil hooks/secrets read blank.

    Evil int/float __str__ and arbitrary isoformat hooks rode
    secrets into rendered reports, giant ints crashed str(),
    and secret/bidi cell text rendered verbatim
    (report-check-e). Containers keep the export-cleaned JSON
    path in the renderer.
    """
    if value is None:
        return ""
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is str:
        if len(value) > 65536 or _unsafe(value):
            return ""
        from src.common.approval_value import _bare_email
        if not _bare_email(value):
            from src.common.mascot_value import (
                _labelled_bad_text)
            if _secret(value) or _labelled_bad_text(value):
                return ""
        return value
    if type(value) is int:
        return str(value) if value.bit_length() <= 3320 else ""
    if type(value) is float:
        return repr(0.0 if value == 0 else value)
    import datetime
    if type(value) in (datetime.datetime, datetime.date,
                       datetime.time):
        try:
            return value.isoformat()
        except Exception:
            return ""  # broken tzinfo hooks read garbage (a27)
    return ""


# --------------------------------------------------------------------------- #
# Fleet status section judgement (fleet-check 20261228)
# --------------------------------------------------------------------------- #
# The bots section was judged in kpi-check-c; the sibling
# routines/circuits/pumps/queue/ledger sections still echoed
# raw source rows: routine ids read the wrong field (blank),
# shadow duplicates double-counted, secret/container text and
# inf timestamps rode, one garbage circuit row crashed its
# section, shadow ledger status counted active beside the
# terminal spelling, and string/negative counts coerced by
# int() into aggregate params.  Section rows judge here, the
# one report authority; aggregation stays the TS core.

_FLEET_TS_MAX = 4102444800.0  # 2100-01-01 UTC


def judged_fleet_timestamp(value: Any) -> Optional[float]:
    """Finite epoch seconds in [0, 2100]; garbage reads None."""
    result = _bounded_float(value)
    if result is None or result < 0 or result > _FLEET_TS_MAX:
        return None
    return result


def clean_fleet_routine_row(row: Any) -> Optional[dict]:
    """One judged routine row; dual-id/second identity drops."""
    if type(row) is not dict:
        return None
    routine_id = judged_report_identity(row.get("routine_id"))
    legacy_id = judged_report_identity(row.get("id"))
    if routine_id and legacy_id and \
            _squashed(routine_id) != _squashed(legacy_id):
        return None
    return {
        "id": routine_id or legacy_id,
        "name": report_text(row.get("name")),
        "enabled": _fleet_flag(row.get("enabled")),
        "auto_paused": _fleet_flag(row.get("auto_paused")),
        "first_run_pending": _fleet_flag(
            row.get("first_run_pending")),
        "trigger_type": judged_report_identity(
            row.get("trigger_type")),
        "action_kind": judged_report_identity(
            row.get("action_kind")),
        "agent_bot": judged_report_identity(row.get("agent_bot")),
        "next_run_at": judged_fleet_timestamp(
            row.get("next_run_at")),
        "last_run_at": judged_fleet_timestamp(
            row.get("last_run_at")),
    }


def clean_fleet_circuit_row(row: Any) -> Optional[dict]:
    """One judged circuit row; secret hints/reason never ride."""
    if type(row) is not dict:
        return None
    hints = row.get("last_hints")
    clean_hints = {
        key: _fleet_flag(hints.get(key))
        for key in ("retryable", "should_compress",
                    "should_rotate_credential", "should_fallback")
    } if type(hints) is dict else {}
    cooldown = _bounded_float(
        row.get("cooldown_remaining_seconds"))
    return {
        "key": judged_report_identity(row.get("key")),
        "consecutive_failures": report_count(
            row.get("consecutive_failures")),
        "circuit_opens": report_count(row.get("circuit_opens")),
        "cooling_down": _fleet_flag(row.get("cooling_down")),
        "last_reason": report_text(
            row.get("last_reason"), "unknown"),
        "last_hints": clean_hints,
        "cooldown_remaining_seconds": (
            min(cooldown, 86400.0)
            if cooldown is not None and cooldown > 0 else 0.0),
    }


def clean_fleet_status_map(value: Any) -> dict:
    """Status/priority counts, shadow spellings one bucket.

    ``COMPLETED`` beside ``completed`` counted active tasks
    beside the terminal spelling; secret/garbage statuses and
    string/negative counts rode aggregate params.
    """
    out: dict = {}
    if type(value) is not dict:
        return out
    for raw_key, raw_count in islice(value.items(), 10000):
        key = judged_report_identity(raw_key)
        if not key:
            continue
        folded = _squashed(key)
        existing = next(
            (name for name in out if _squashed(name) == folded),
            None)
        name = existing or key
        out[name] = min(
            _MAX_COUNT,
            out.get(name, 0) + report_count(raw_count))
        if len(out) >= 1000:
            break
    return out


def clean_fleet_queue_view(value: Any) -> dict:
    """Judged dispatch-queue section; unknown keys dropped."""
    if type(value) is not dict:
        return {}
    running_ids, seen = [], set()
    raw_ids = value.get("running_ids")
    if type(raw_ids) in (list, tuple):
        for item in islice(raw_ids, 100000):
            judged = judged_report_identity(item)
            if judged and _squashed(judged) not in seen:
                seen.add(_squashed(judged))
                running_ids.append(judged)
                if len(running_ids) >= 10000:
                    break
    return {
        "max_concurrency": report_count(
            value.get("max_concurrency")),
        "max_queue": report_count(value.get("max_queue")),
        "running": report_count(value.get("running")),
        "queued": report_count(value.get("queued")),
        "overflow": report_count(value.get("overflow")),
        "running_ids": running_ids,
        "message": report_text(value.get("message")),
    }


def clean_fleet_ledger_view(value: Any) -> dict:
    """Judged task-ledger section; db path/secret never ride."""
    if type(value) is not dict:
        return {}
    by_status = clean_fleet_status_map(value.get("by_status"))
    counts = value.get("counts")
    counts = counts if type(counts) is dict else {}
    migrations, seen = [], set()
    raw_migrations = value.get("recent_migrations")
    if type(raw_migrations) in (list, tuple):
        for row in islice(raw_migrations, 10000):
            if type(row) is not dict:
                continue
            migration_id = judged_report_identity(
                row.get("migration_id"))
            if migration_id and _squashed(migration_id) in seen:
                continue
            if migration_id:
                seen.add(_squashed(migration_id))
            migrations.append({
                "migration_id": migration_id,
                "source_sha256": judged_report_identity(
                    row.get("source_sha256")),
                "started_at": report_text(row.get("started_at")),
                "finished_at": report_text(row.get("finished_at")),
                "status": judged_report_identity(
                    row.get("status")),
                "entries_scanned": report_count(
                    row.get("entries_scanned")),
                "tasks_imported": report_count(
                    row.get("tasks_imported")),
                "steps_imported": report_count(
                    row.get("steps_imported")),
                "runs_imported": report_count(
                    row.get("runs_imported")),
                "skipped": report_count(row.get("skipped")),
                "error": report_text(row.get("error")) or None,
            })
            if len(migrations) >= 100:
                break
    return {
        "schema_version": report_count(value.get("schema_version")),
        "counts": {
            # tasks total reconciles upward to the status sum;
            # a string/garbage total beside real statuses
            # read zero work.
            "tasks": min(_MAX_COUNT, max(
                report_count(counts.get("tasks")),
                sum(by_status.values()))),
            "steps": report_count(counts.get("steps")),
            "runs": report_count(counts.get("runs")),
        },
        "by_status": by_status,
        "by_priority": clean_fleet_status_map(
            value.get("by_priority")),
        "recent_migrations": migrations,
    }


def _clean_fleet_pump_row(row: Any) -> Optional[dict]:
    if type(row) is not dict:
        return None
    block = row.get("dispatch_block")
    clean_block = None
    if type(block) is dict:
        clean_block = {
            "bot_id": judged_report_identity(block.get("bot_id")),
            "taken_over": _fleet_flag(block.get("taken_over")),
            "paused": _fleet_flag(block.get("paused")),
            "code": judged_report_identity(block.get("code")),
            "dispatch_blocked": _fleet_flag(
                block.get("dispatch_blocked")),
            "message": report_text(block.get("message")),
        }
    tracked, seen = {}, set()
    raw_tracked = row.get("tracked_goals")
    if type(raw_tracked) is dict:
        for raw_key, raw_value in islice(
                raw_tracked.items(), 10000):
            key = judged_report_identity(raw_key)
            if key and _squashed(key) not in seen:
                seen.add(_squashed(key))
                tracked[key] = report_text(raw_value)
                if len(tracked) >= 1000:
                    break
    cap = row.get("bot_monthly_token_cap")
    return {
        "bot_id": judged_report_identity(row.get("bot_id")),
        "dispatch_blocked": _fleet_flag(
            row.get("dispatch_blocked")),
        "dispatch_block": clean_block,
        "state": judged_report_identity(row.get("state")),
        "stop_reason": report_text(row.get("stop_reason")) or None,
        "resident": _fleet_flag(row.get("resident")),
        "resident_scope": report_text(row.get("resident_scope")),
        "executor_bound": _fleet_flag(row.get("executor_bound")),
        "gate_bound": _fleet_flag(row.get("gate_bound")),
        "current_item_id": judged_report_identity(
            row.get("current_item_id")) or None,
        "approval_id": judged_report_identity(
            row.get("approval_id")) or None,
        "tracked_goals": tracked,
        "monthly_tokens_used": report_count(
            row.get("monthly_tokens_used")),
        "bot_monthly_token_cap": (
            None if cap is None else report_count(cap)),
        "deferred": report_count(row.get("deferred")),
        "last_error": report_text(row.get("last_error")) or None,
        "started_at": judged_fleet_timestamp(
            row.get("started_at")),
        "stopped_at": judged_fleet_timestamp(
            row.get("stopped_at")),
        "queue": clean_fleet_queue_view(row.get("queue")),
    }


def clean_fleet_pumps_view(value: Any) -> dict:
    """Judged resident-pump section; counts derive from rows."""
    if type(value) is not dict:
        return {}
    pumps, seen = {}, set()
    raw_pumps = value.get("pumps")
    if type(raw_pumps) is dict:
        for raw_key, raw_row in islice(raw_pumps.items(), 100000):
            key = judged_report_identity(raw_key)
            row = _clean_fleet_pump_row(raw_row)
            if not key or row is None or _squashed(key) in seen:
                continue
            seen.add(_squashed(key))
            pumps[key] = row
            if len(pumps) >= 10000:
                break
    if pumps:
        counts = {
            state: sum(1 for row in pumps.values()
                       if row["state"] == state)
            for state in ("running", "suspended", "stopped")
        }
        resident = any(row["resident"] for row in pumps.values())
    else:
        raw_counts = value.get("counts")
        raw_counts = raw_counts if type(raw_counts) is dict else {}
        counts = {
            state: report_count(raw_counts.get(state))
            for state in ("running", "suspended", "stopped")
        }
        resident = _fleet_flag(value.get("resident"))
    return {
        "resident": resident,
        "resident_scope": report_text(value.get("resident_scope")),
        "pumps": pumps,
        "counts": counts,
    }
