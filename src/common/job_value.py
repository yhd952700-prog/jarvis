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

import hashlib
import json
import re
import time
import unicodedata
from typing import Any, Optional
from src.common.policy_value import JOINER_CHARS, finite_number
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import int_in_range_or_none
job_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

__all__ = [
    "clean_job_row", "job_channel_or_none", "job_cost_or_none",
    "job_count_or_none", "job_sha256_or_none",
    "job_epoch_or_none", "job_flag", "job_id_or_none",
    "job_status_or_none", "job_stub_named",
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


def _decoded_job_word(value: Any) -> Any:
    """Encoded vocabulary spelling reads the true word
    (job-check-f): ``succ&#101;eded`` read unknown, so a stored
    terminal job lost terminal protection and downgraded to
    running; ``op&#101;nai`` read no channel beside the verified
    name. Decoding delegates to the protocol authority; QP
    ``=XX`` is the one encoding it does not cover. Judgement
    only -- identity faces still refuse encoded spellings."""
    if type(value) is not str or len(value) > 256:
        return value
    from src.common.protocol_value import decoded_identity_text

    decoded = decoded_identity_text(value)
    if "=" in decoded:
        decoded = re.sub(
            r"=([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), decoded)
    return decoded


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
        return "" if allow_empty is True else None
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
    # job-check-g: synonym secret (magic_link/invite_code/
    # reset_code/verification_code <v>) and labelled PII rode
    # job text / clean output while compliance/dataset faces
    # refused them; judgement delegates to those authorities.
    from src.common.compliance_value import _contains_secret_joined
    from src.common.redaction import pii_violations

    if _contains_secret_joined(text) or pii_violations(text):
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
    if text is None:
        # Producer hex identities (dataset version ds-<digest12>,
        # stub job/model ids) are derived, never caller text: an
        # all-digit hex suffix read as labelled PII and the
        # snapshot/job the producer just made refused itself
        # (CI 53200894096 shard 5 class).  Only the exact shapes
        # are allowed back.
        if type(value) is str and len(value) <= max_len \
                and re.fullmatch(
                    r"(?:ds|stub-job|stub-student(?:-ds)?)"
                    r"-[0-9a-f]{12}", value):
            return value
        return None
    if not text:
        return text
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity

    from src.common.grant_value import _named_entity_shadow

    # job-check-e: entity/legacy/injection spellings rode job
    # identity beside the bare name (alice&ampbob, alice;bob)
    # while task/profile faces refused them; named entities
    # delegate to the grant authority, bare & (AT&T) keeps.
    if _named_entity_shadow(text) \
            or any(ch in text for ch in ";|<>?#,\u2022") \
            or text[-1] in "。｡·・\u2022\u2027" \
            or reserved_principal_identity(text, allow_dotted_system=True) \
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
            if not core or core[0] in "._-[](){}" \
                    or core[-1] in "._-[](){}":
                return None
    return text


def job_channel_or_none(value: Any) -> Optional[str]:
    """Channel identity folds case (job-check-c): ``OpenAI`` and
    ``openai`` are one channel, never two rows / a verification
    miss beside the verified name."""
    text = job_identity_or_none(_decoded_job_word(value), max_len=64)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text.lower() if text else None


_LEET_FOLD = str.maketrans({
    "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t",
    "@": "a", "$": "s",
})


def _folded_job_word(value: Any) -> Any:
    """Vocabulary spelling folds to the true word (job-check-g):
    variant-trailing/wrapped/leet status (``succeeded。`` /
    ``[succeeded]`` / ``succ33d3d``) read unknown, so a stored
    terminal job lost terminal protection (workflow parity).
    Folding only ever lands on a known word or stays garbage;
    identity faces do not use this."""
    decoded = _decoded_job_word(value)
    if type(decoded) is not str:
        return decoded
    text = unicodedata.normalize("NFKC", decoded).strip()
    text = text.strip("[](){}<>«»\"'").rstrip("。｡·・•‥")
    return text.lower().translate(_LEET_FOLD)


def job_status_or_none(value: Any, *,
                       allow_empty: bool = False) -> Optional[str]:
    """Job status canonical spelling (job-check-d): ``SUCCEEDED``
    read unknown on the read face, so a stored terminal job lost
    its terminal protection and a second record downgraded it;
    case/fullwidth spellings are the one status (channel parity).
    """
    if allow_empty is True and (type(value) is str and value == ""):
        return ""
    text = _folded_job_word(value)
    return text if type(text) is str and text in _JOB_STATUSES and text else None


def job_stub_named(name: Any) -> bool:
    """Stub identity spelling (job-check-d/e): a ``stub`` token
    split by any separator carries the stub mark in the ledger
    itself (stub/student, stub:student, student/stub); a stub
    channel/model named like a paid vendor does not, and
    ``stubx`` is not the mark."""
    if type(name) is not str:
        return False
    # job-check-f: fullwidth/encoded stub spelling folded to the
    # stub identity on judged faces but read no mark here.
    folded = unicodedata.normalize(
        "NFKC", _decoded_job_word(name)).lower()
    # job-check-g: leet stub spelling (5tub-student) passed the
    # identity face with no stub mark beside stub-student.
    tokens = re.split(r"[^a-z0-9@$]+", folded)
    return any(token.translate(_LEET_FOLD) == "stub"
               for token in tokens)


def _shadow_known_keys(mapping: dict, known) -> bool:
    """Shadow spelling of a known key beside the exact keys posed
    a second row the judged output silently dropped (job-check-d;
    catalog/preset parity). Encoded spellings (``&#99;ount`` /
    ``%63ount`` / ``\\u0063ount``) are the same second identity
    (job-check-e); decoding delegates to the protocol authority."""
    from src.common.catalog_value import shadow_known_key
    from src.common.protocol_value import decoded_identity_text

    for key in dict.keys(mapping):
        if type(key) is not str or len(key) > 64:
            return True
        if shadow_known_key(key, known):
            return True
        decoded = decoded_identity_text(key)
        if decoded != key and (decoded in known
                               or shadow_known_key(decoded, known)):
            return True
    return False


def job_sha256_or_none(value: Any, *,
                       allow_empty: bool = False) -> Optional[str]:
    """Dataset hash is a real sha256 (job-check-c): ``abc`` /
    ``nothex`` rode as training_data_hash, so rollback/trace
    pointed at nothing. Uppercase folds to canonical lower."""
    if allow_empty is True and (type(value) is str and value == ""):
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
    return int_in_range_or_none(value, 0, _MAX_COUNT)


_finite = finite_number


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
    # Extra snapshot keys are stripped by the submit whitelist
    # before the channel (job-check-d payload whitelist), so
    # only shadow spellings of known keys refuse here.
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
    if "jsonl" in snapshot:
        # job-check-e: a tiny jsonl beside a claimed huge count /
        # foreign sha submitted and ledgered as that dataset;
        # the training text must be the snapshot it claims.
        jsonl = snapshot.get("jsonl")
        if type(jsonl) is not str or not jsonl:
            return None
        lines = jsonl.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        if len(lines) != count or any(not line.strip()
                                      for line in lines) \
                or hashlib.sha256(
                    jsonl.encode("utf-8")).hexdigest() != sha:
            return None
        # job-check-f: a non-JSON / secret / duplicated line
        # submitted to the channel as training data; the export
        # shape is one messages object per line, deduped and
        # rescanned, and the snapshot must be that shape.
        from src.common.compliance_value import (
            _contains_secret_joined)
        from src.common.redaction import contains_secret, pii_violations

        if len(set(lines)) != len(lines):
            return None
        for line in lines:
            try:
                item = json.loads(
                    line,
                    object_pairs_hook=lambda pairs: (
                        (_ for _ in ()).throw(ValueError)
                        if len({k for k, _v in pairs}) != len(pairs)
                        else dict(pairs)))
            except (ValueError, RecursionError):
                return None
            # job-check-g: empty messages / blank content /
            # garbage role / extra keys submitted as training
            # data; the export shape is exact {messages} of
            # exact {role, content} with a user+assistant pair
            # and real content (filler glyphs refused, sample
            # parity).
            # ci51: the real export line is {messages, metadata}
            # (example_id/category/classification); requiring
            # exact {messages} refused every exported snapshot
            # as refused_invalid.  Metadata exact keys, judged
            # text values; anything else still refuses.
            if type(item) is not dict \
                    or set(item) not in ({"messages"},
                                         {"messages", "metadata"}) \
                    or type(item["messages"]) is not list \
                    or not item["messages"]:
                return None
            meta = item.get("metadata")
            if meta is not None and (
                    type(meta) is not dict
                    or set(meta) != {"example_id", "category",
                                     "classification"}
                    or any(type(v) is not str or not v.strip()
                           or len(v) > 200
                           for v in meta.values())):
                return None
            # Whole-line secret/PII rescan, with one producer
            # exemption: metadata.example_id is a system id
            # (ex-<16hex>, ingest_example), and a random hex id
            # whose digit runs read as a bank card refused the
            # exporter's own snapshot (CI 53200894096 shard 5
            # class).  Redact only that exact shape before the
            # scan; secret/PII anywhere else in the line --
            # content, category, classification, a non-producer
            # example_id -- still refuses.
            scan_line = line
            if meta is not None and re.fullmatch(
                    r"ex-[0-9a-f]{16}", meta["example_id"]):
                scan_line = line.replace(
                    meta["example_id"], "ex-redacted", 1)
            if contains_secret(scan_line) \
                    or _contains_secret_joined(scan_line) \
                    or pii_violations(scan_line):
                return None
            roles = []
            for message in item["messages"]:
                if type(message) is not dict \
                        or set(message) != {"role", "content"} \
                        or message["role"] not in (
                            "system", "user", "assistant") \
                        or type(message["content"]) is not str \
                        or not message["content"].strip() \
                        or any(
                            unicodedata.category(ch)
                            in FORMAT_SEPARATOR_CATEGORIES
                            and ch not in JOINER_CHARS
                            for ch in message["content"]) \
                        or _contains_secret_joined(message["content"]) \
                        or pii_violations(message["content"]):
                    return None
                roles.append(message["role"])
            if "user" not in roles or "assistant" not in roles:
                return None
    return {"version": version, "sha256": sha, "count": count}


def judged_job_record(job: Any) -> dict:
    """Write-path job record: exact shapes or neutral ValueError
    (zero writes, zero echo of the offending value)."""
    if type(job) is not dict or _shadow_known_keys(job, (
            "job_id", "channel", "base_model", "dataset_version",
            "dataset_sha256", "dataset_count", "estimated_cost_usd",
            "status", "output_model", "is_stub", "created_at")) \
            or any(type(key) is not str or key not in (
                "job_id", "channel", "base_model", "dataset_version",
                "dataset_sha256", "dataset_count",
                "estimated_cost_usd", "status", "output_model",
                "is_stub", "created_at") for key in job):
        # job-check-g: unknown second payload (error/api_key
        # beside a valid record) rode silently dropped.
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
            or (output and job_stub_named(output) is not raw_stub)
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
    is_stub = job_flag(row.get("is_stub"))
    output = text(row.get("output_model"))
    if output and job_stub_named(output) is not is_stub:
        # job-check-e: a stored stub job naming a real output
        # model (or the reverse) reads no output, never a
        # trained model the stub never produced.
        output = ""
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
        "output_model": output,
        "is_stub": is_stub,
        "created_at": job_epoch_or_none(row.get("created_at")) or 0.0,
    }


def exam_report_or_none(report: Any) -> Optional[dict]:
    """Exam verdict judged against its own evidence, else None.

    A fabricated ``passed=True`` beside a not-implemented status,
    zero total, a student that is not cheaper, or results that
    recompute below the claimed rates never registers a student
    (training-check). Rates/costs reuse this module's judges.
    """
    # exam-check-d: exact emitted key set -- an unknown second
    # payload (error beside passed=True) rode the evidence.
    if type(report) is not dict or _shadow_known_keys(report, (
            "passed", "status", "total", "student_pass_rate",
            "teacher_pass_rate", "student_cost_per_item",
            "teacher_cost_per_item", "student_cheaper", "results",
            "phase", "category", "limit", "thresholds")) \
            or any(type(key) is not str or key not in (
                "passed", "status", "phase", "category", "limit",
                "total", "student_pass_rate", "teacher_pass_rate",
                "student_cost_per_item", "teacher_cost_per_item",
                "student_cheaper", "thresholds", "results")
                for key in report) \
            or report.get("passed") is not True:
        return None
    thresholds = report.get("thresholds")
    if thresholds is not None:
        from src.common.distill_value import (
            EXAM_MAX_GAP_TO_TEACHER, EXAM_MIN_STUDENT_RATE)

        if type(thresholds) is not dict \
                or thresholds.get("min_student_rate") \
                != EXAM_MIN_STUDENT_RATE \
                or thresholds.get("max_gap_to_teacher") \
                != EXAM_MAX_GAP_TO_TEACHER \
                or len(thresholds) != 2:
            return None
    if _folded_job_word(report.get("status")) != "evaluated":
        return None
    # job-check-f: garbage phase/limit/category beside a passed
    # report rode evidence the evaluator never emits (phase is
    # S3-4, limit bounds total, category is a real category).
    # job-check-g: QP phase spelling reads the true phase.
    if "phase" in report and _decoded_job_word(
            report.get("phase")) != "S3-4":
        return None
    if "limit" in report and (
            type(report.get("limit")) is not int
            or not 1 <= report["limit"] <= 10000):
        return None
    total = report.get("total")
    if type(total) is not int or not 1 <= total <= 10000 \
            or ("limit" in report and report["limit"] < total):
        return None
    if report.get("category") is not None:
        from src.common.distill_value import CATEGORIES, category_or_none

        if category_or_none(report["category"], CATEGORIES) is None:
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
    from src.common.distill_value import (
        CATEGORIES, category_or_none, exam_fold, exam_text_or_none)

    student_passed = teacher_passed = 0
    seen_items = set()
    for item in results:
        if type(item) is not dict or _shadow_known_keys(item, (
                "student_passed", "teacher_passed", "question",
                "source_example_id", "category")) \
                or any(type(key) is not str or key not in (
                    "question", "category", "source_example_id",
                    "student_passed", "teacher_passed")
                    for key in item) \
                or type(item.get("student_passed")) is not bool \
                or type(item.get("teacher_passed")) is not bool:
            return None
        # exam-check-b/d: one item repeated/respelled in the
        # results is not total-many pieces of evidence; encoded
        # and whitespace respellings are the same item too
        # (exam_fold decodes and collapses). Category must be a
        # real category (shadow spelling folds to it) -- nonsense
        # categories the evaluator never emits rode evidence.
        category = item.get("category")
        if category is not None \
                and category_or_none(category, CATEGORIES) is None:
            return None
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
            judged = exam_text_or_none(
                raw, cap, identity=field == "source_example_id")
            if judged is None:
                return None
            # job-check-g: synonym secret / labelled PII in the
            # question rode exam evidence verbatim.
            from src.common.compliance_value import (
                _contains_secret_joined)
            from src.common.redaction import pii_violations

            if _contains_secret_joined(judged) \
                    or pii_violations(judged):
                return None
            identity = field + "\x00" + exam_fold(
                _decoded_job_word(judged)
                if len(judged) <= 4096 else judged)
            if identity in seen_items:
                return None
            seen_items.add(identity)
        student_passed += item["student_passed"]
        teacher_passed += item["teacher_passed"]
    # Evaluator rounds rates to 4dp; claimed rates must be that
    # rounding exactly -- a tolerance let 7999/10000 claim 0.80
    # and register below the pass line (job-check-e).
    if student_rate != round(student_passed / total, 4) \
            or teacher_rate != round(teacher_passed / total, 4):
        return None
    return {"student_pass_rate": student_rate,
            "teacher_pass_rate": teacher_rate, "total": total}
