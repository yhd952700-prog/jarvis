"""Job judgement (job-check).

Finetune job surfaces took caller/stored shapes at face value:
verification ``finetuning_offered="false"`` / ``available_to_us=
"false"`` / ``configured="false"`` read available (paid-channel
gate bypass), ``allow_stub="false"`` submitted the stub, a stored
``is_stub="false"`` read True, container job fields crashed the
store after a channel had already submitted (orphan job), and
tampered rows rode secret reprs and garbage types into reads.
This module is the single authority: flags are only true ``True``
(stored 1 also reads True), text is exact bounded text, counts /
costs / epochs / rates are true finite numbers in bounds, and
garbage is a neutral refusal or a cleaned read -- never a
fabricated success.

Training-check residual: an exam report's ``passed=True`` must
agree with its own evidence (evaluated status, non-zero total,
cheaper student cost, and per-item results recomputing to the
claimed rates) before a student may register.
"""
from __future__ import annotations

import math
import re
import time
import unicodedata
from typing import Any, Optional

__all__ = [
    "clean_job_row", "job_channel_or_none", "job_cost_or_none",
    "job_count_or_none", "job_sha256_or_none",
    "job_epoch_or_none", "job_flag", "job_id_or_none",
    "job_status_or_none",
    "exam_report_or_none", "job_identity_or_none", "job_rate_or_none",
    "job_snapshot_or_none", "job_text_or_none", "judged_job_record",
]

_MAX_TEXT = 256
_MAX_COUNT = 10_000_000
_MAX_COST = 1_000_000.0
_MAX_EPOCH = 4_102_444_800.0  # 2100-01-01
_JOB_STATUSES = frozenset({
    "", "submitted", "running", "succeeded", "failed", "unknown",
    "cancelled", "canceled", "pending", "queued",
})


def job_flag(value: Any) -> bool:
    """Only true ``True`` (or stored integer 1) is a set flag."""
    return value is True or (type(value) is int and value == 1)


def job_text_or_none(value: Any, *, max_len: int = _MAX_TEXT,
                     allow_empty: bool = False) -> Optional[str]:
    """Exact bounded single-line text, else None (job-check-b).

    Shadow glyphs (PUA/unassigned/bidi), secret and
    separator-split secret spellings rode channel/model/
    snapshot/reason text while other faces refused them.
    Judgement delegates to the catalog label authority plus
    the grant/session secret authorities; fullwidth folds to
    the one canonical spelling, café/Chinese prose keeps.
    """
    if type(value) is not str:
        return None
    if not value.strip():
        return "" if allow_empty else None
    from src.common.catalog_value import label_or_none

    text = label_or_none(value, max_len)
    if text is None:
        return None
    from src.common.session_value import secret_shaped_text

    demarked = "".join(
        ch for ch in unicodedata.normalize("NFD", text)
        if not unicodedata.category(ch).startswith("M"))
    if secret_shaped_text(demarked.replace(" ", "")):
        return None
    from src.common.grant_value import _leading_mark, _split_secret

    if _leading_mark(text) or (
            re.search(r"[A-Za-z0-9]{16,}", text)
            and _split_secret(text)):
        return None
    return text


def job_identity_or_none(value: Any, *, max_len: int = _MAX_TEXT,
                         allow_empty: bool = False) -> Optional[str]:
    """Job identity text (channel/model/version/sha): namespace,
    reserved and Windows-alias spellings are second identities
    beside the bare name (job-check-b); judgement delegates to
    the principal/path authorities. ``llama3:8b`` keeps."""
    text = job_text_or_none(value, max_len=max_len,
                            allow_empty=allow_empty)
    if text is None or not text:
        return text
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity

    if reserved_principal_identity(text, allow_dotted_system=True) \
            or _windows_alias_stem(text.split(":", 1)[0]) \
            or text.endswith("."):
        return None
    # job-check-c: edge-punctuation / double-dot / empty-segment /
    # backslash spellings rode as second identities beside the
    # bare name (.alice, a..b, a//b); segments keep inner dots
    # and hyphens (gpt-4.1-mini, meta-llama/Llama-3).
    if "\\" in text or ".." in text or "//" in text:
        return None
    for segment in text.split("/"):
        # job-check-d: alice::b rode beside alice:b; every colon
        # part is a judged segment (llama3:8b keeps).
        if segment.count(":") > 1:
            return None
        for core in segment.split(":"):
            if not core or core[0] in "._-" or core[-1] in "._-":
                return None
    return text


def job_channel_or_none(value: Any) -> Optional[str]:
    """Channel identity folds case (job-check-c): ``OpenAI`` and
    ``openai`` are one channel, never two rows / a verification
    miss beside the verified name."""
    text = job_identity_or_none(value, max_len=64)
    return text.lower() if text else None


def job_status_or_none(value: Any, *,
                       allow_empty: bool = False) -> Optional[str]:
    """Job status canonical spelling (job-check-d): ``SUCCEEDED``
    read unknown on the read face, so a stored terminal job lost
    its terminal protection and a second record downgraded it;
    case/fullwidth spellings are the one status (channel parity).
    """
    text = job_text_or_none(value, max_len=64,
                            allow_empty=allow_empty)
    if text is None:
        return None
    text = text.lower()
    return text if text in _JOB_STATUSES else None


def _shadow_known_keys(mapping: dict, known) -> bool:
    """Shadow spelling of a known key beside the exact keys posed
    a second row the judged output silently dropped (job-check-d;
    catalog/preset parity)."""
    from src.common.catalog_value import shadow_known_key

    return any(type(key) is not str or len(key) > 64
               or shadow_known_key(key, known)
               for key in dict.keys(mapping))


def job_sha256_or_none(value: Any, *,
                       allow_empty: bool = False) -> Optional[str]:
    """Dataset hash is a real sha256 (job-check-c): ``abc`` /
    ``nothex`` rode as training_data_hash, so rollback/trace
    pointed at nothing. Uppercase folds to canonical lower."""
    if allow_empty and value == "":
        return ""
    if type(value) is not str or not re.fullmatch(
            r"[0-9a-fA-F]{64}", value):
        return None
    return value.lower()


def job_id_or_none(value: Any) -> Optional[str]:
    """Job id: poll shape plus identity judgement (job-check-b).

    ``agent:job-1``/``null``/``CON``/ADS/encoded spellings rode
    beside the bare id; fullwidth folds to the one id.
    """
    text = job_identity_or_none(value)
    if text is None or any(ch.isspace() for ch in text):
        return None
    from src.common.grant_value import _colon_shadow, _encoded_shadow
    from src.common.poll_value import poll_job_id

    if poll_job_id(text) is None or "/" in text or "\\" in text \
            or _colon_shadow(text) or _encoded_shadow(text):
        return None
    return text


def job_count_or_none(value: Any) -> Optional[int]:
    if type(value) is not int or not 0 <= value <= _MAX_COUNT:
        return None
    return value


def _finite(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def job_cost_or_none(value: Any) -> Optional[float]:
    number = _finite(value)
    if number is None or not 0.0 <= number <= _MAX_COST:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0


def job_epoch_or_none(value: Any) -> Optional[float]:
    number = _finite(value)
    # Future created_at (job-check-b): a job dated years ahead
    # sorted/rode as fresh; small clock skew keeps.
    if number is None or not 0.0 <= number <= min(
            _MAX_EPOCH, time.time() + 300.0):
        return None
    return number + 0.0


def job_rate_or_none(value: Any) -> Optional[float]:
    number = _finite(value)
    if number is None or not 0.0 <= number <= 1.0:
        return None
    return number + 0.0


def job_snapshot_or_none(snapshot: Any) -> Optional[dict]:
    """Dataset snapshot identity judged before any channel submit,
    so a garbage snapshot never orphans a submitted job."""
    if type(snapshot) is not dict or _shadow_known_keys(
            snapshot, ("version", "sha256", "count", "jsonl")):
        return None
    version = job_identity_or_none(snapshot.get("version"))
    sha = job_sha256_or_none(snapshot.get("sha256"))
    count = job_count_or_none(snapshot.get("count"))
    # job-check-d: an empty dataset snapshot submitted/registered
    # as a trained job; count is at least one example.
    if version is None or sha is None or count is None or count < 1:
        return None
    return {"version": version, "sha256": sha, "count": count}


def judged_job_record(job: Any) -> dict:
    """Write-path job record: exact shapes or neutral ValueError
    (zero writes, zero echo of the offending value)."""
    if type(job) is not dict or _shadow_known_keys(job, (
            "job_id", "channel", "base_model", "dataset_version",
            "dataset_sha256", "dataset_count", "estimated_cost_usd",
            "status", "output_model", "is_stub", "created_at")):
        raise ValueError("invalid finetune job record")
    job_id = job_id_or_none(job.get("job_id"))
    channel = job_channel_or_none(job.get("channel"))
    base_model = job_identity_or_none(job.get("base_model", ""),
                                      allow_empty=True)
    version = job_identity_or_none(job.get("dataset_version", ""),
                                   allow_empty=True)
    sha = job_sha256_or_none(job.get("dataset_sha256", ""),
                             allow_empty=True)
    count = job_count_or_none(job.get("dataset_count", 0))
    raw_cost = job.get("estimated_cost_usd")
    cost = None if raw_cost is None else job_cost_or_none(raw_cost)
    status = job_status_or_none(job.get("status", ""),
                                allow_empty=True)
    output = job_identity_or_none(job.get("output_model", ""),
                                  allow_empty=True)
    raw_stub = job.get("is_stub", False)
    raw_created = job.get("created_at")
    created = time.time() if raw_created is None \
        else job_epoch_or_none(raw_created)
    if (job_id is None or channel is None or base_model is None
            or version is None or sha is None or count is None
            or (raw_cost is not None and cost is None)
            or status is None
            or output is None or type(raw_stub) is not bool
            or created is None):
        raise ValueError("invalid finetune job record")
    return {
        "job_id": job_id, "channel": channel, "base_model": base_model,
        "dataset_version": version, "dataset_sha256": sha,
        "dataset_count": count, "estimated_cost_usd": cost,
        "status": status, "output_model": output,
        "is_stub": raw_stub, "created_at": created,
    }


def clean_job_row(row: Any) -> Optional[dict]:
    """Read-path cleaning for stored rows: garbage fields read
    empty/zero/unknown, secret-shaped text never rides, a garbage
    job id drops the row. Stored rows are never rewritten here."""
    if type(row) is not dict:
        return None
    from src.common.redaction import contains_secret

    job_id = job_id_or_none(row.get("job_id"))
    if job_id is None:
        return None

    def text(value: Any, max_len: int = _MAX_TEXT) -> str:
        judged = job_identity_or_none(value, max_len=max_len,
                                      allow_empty=True)
        if judged is None or contains_secret(judged):
            return ""
        return judged

    status = job_status_or_none(row.get("status"),
                                allow_empty=True)
    return {
        "job_id": job_id,
        "channel": job_channel_or_none(row.get("channel")) or "",
        "base_model": text(row.get("base_model")),
        "dataset_version": text(row.get("dataset_version")),
        "dataset_sha256": job_sha256_or_none(
            row.get("dataset_sha256"), allow_empty=True) or "",
        "dataset_count": job_count_or_none(row.get("dataset_count")) or 0,
        "estimated_cost_usd": job_cost_or_none(
            row.get("estimated_cost_usd")),
        "status": status if status is not None else "unknown",
        "output_model": text(row.get("output_model")),
        "is_stub": job_flag(row.get("is_stub")),
        "created_at": job_epoch_or_none(row.get("created_at")) or 0.0,
    }


def exam_report_or_none(report: Any) -> Optional[dict]:
    """Exam verdict judged against its own evidence, else None.

    A fabricated ``passed=True`` beside a not-implemented status,
    zero total, a student that is not cheaper, or results that
    recompute below the claimed rates never registers a student
    (training-check). Rates/costs reuse this module's judges.
    """
    if type(report) is not dict or _shadow_known_keys(report, (
            "passed", "status", "total", "student_pass_rate",
            "teacher_pass_rate", "student_cost_per_item",
            "teacher_cost_per_item", "student_cheaper", "results")) \
            or report.get("passed") is not True:
        return None
    if report.get("status") != "evaluated":
        return None
    total = report.get("total")
    if type(total) is not int or not 1 <= total <= 10000:
        return None
    student_rate = job_rate_or_none(report.get("student_pass_rate"))
    teacher_rate = job_rate_or_none(report.get("teacher_pass_rate"))
    student_cost = job_cost_or_none(report.get("student_cost_per_item"))
    teacher_cost = job_cost_or_none(report.get("teacher_cost_per_item"))
    if student_rate is None or teacher_rate is None \
            or student_cost is None or teacher_cost is None \
            or not student_cost < teacher_cost \
            or report.get("student_cheaper") is not True:
        return None
    results = report.get("results")
    if type(results) is not list or len(results) != total:
        return None
    student_passed = teacher_passed = 0
    seen_items = set()
    for item in results:
        if type(item) is not dict or _shadow_known_keys(item, (
                "student_passed", "teacher_passed", "question",
                "source_example_id", "category")) \
                or type(item.get("student_passed")) is not bool \
                or type(item.get("teacher_passed")) is not bool:
            return None
        # exam-check-b: one item repeated/respelled in the results
        # is not total-many pieces of evidence.
        from src.common.distill_value import exam_fold, exam_text_or_none

        for field, cap in (("source_example_id", 128),
                           ("question", 200_000)):
            raw = item.get(field)
            if raw is None:
                # job-check-d: bare pass/fail rows with no question
                # are not evidence -- one fabricated row repeated
                # total times registered a student; the real
                # evaluator always carries the question.
                if field == "question":
                    return None
                continue
            judged = exam_text_or_none(raw, cap)
            if judged is None:
                return None
            identity = field + "\x00" + exam_fold(judged)
            if identity in seen_items:
                return None
            seen_items.add(identity)
        student_passed += item["student_passed"]
        teacher_passed += item["teacher_passed"]
    # Evaluator rounds rates to 4dp; recomputed counts must agree.
    if abs(student_passed / total - student_rate) > 0.0001 \
            or abs(teacher_passed / total - teacher_rate) > 0.0001:
        return None
    return {"student_pass_rate": student_rate,
            "teacher_pass_rate": teacher_rate, "total": total}
