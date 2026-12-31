"""Ingest job judgement sole authority is the
TS core (dual283 A): _friendly_ingest_error /
_Job.progress_percent / _max_queued_jobs judge
through sidecar/src/ingest-job-judgement.ts via
the resident test transport injected in conftest;
only typed facts cross IPC (exception text /
business code text / message text / raw env text
never cross) and a core outage fails closed."""
from __future__ import annotations

import errno

import pytest

import src.dual_engine.ingest_job_judgement as contract
from src.knowledge.extractors import ExtractionError
from src.knowledge.ingest_jobs import (
    _INGEST_ERROR_MESSAGES,
    _friendly_ingest_error,
    _Job,
    _max_queued_jobs,
)


class _CodedError(Exception):
    def __init__(self, code):
        super().__init__("secret detail")
        self.code = code


class ServiceTimeoutError(Exception):
    pass


def test_business_code_wins_and_message_known_or_fallback():
    known = _friendly_ingest_error(_CodedError(" pdf_encrypted "))
    assert known == {
        "code": "pdf_encrypted",
        "message": _INGEST_ERROR_MESSAGES["pdf_encrypted"],
    }
    unknown = _friendly_ingest_error(_CodedError("custom_code"))
    assert unknown == {
        "code": "custom_code",
        "message": _INGEST_ERROR_MESSAGES["ingest_failed"],
    }


def test_type_fallback_branches():
    enospc = OSError(errno.ENOSPC, "full")
    assert _friendly_ingest_error(enospc)["code"] == "disk_full"
    assert _friendly_ingest_error(
        ServiceTimeoutError())["code"] == "service_unavailable"
    assert _friendly_ingest_error(
        ExtractionError("bad"))["code"] == "extraction_failed"
    assert _friendly_ingest_error(
        OSError(errno.EACCES, "denied"))["code"] == \
        "service_unavailable"
    assert _friendly_ingest_error(
        ValueError("x"))["code"] == "ingest_failed"


def test_progress_percent_branches():
    job = _Job(job_id="j", document_id="d", status="succeeded")
    assert job.progress_percent() == 100.0
    job = _Job(job_id="j", document_id="d", status="running",
               total_pages=10, extracted_pages=10,
               embedded_pages=5)
    assert job.progress_percent() == 75.0
    job = _Job(job_id="j", document_id="d", status="running",
               total_pages=2, extracted_pages=2, embedded_pages=2)
    assert job.progress_percent() == 99.0
    job = _Job(job_id="j", document_id="d", status="running",
               total_chunks=8, processed_chunks=1)
    assert job.progress_percent() == 12.5
    job = _Job(job_id="j", document_id="d", status="queued")
    assert job.progress_percent() == 0.0


def test_queue_limit_env_branches(monkeypatch):
    monkeypatch.delenv("JARVIS_INGEST_MAX_QUEUED", raising=False)
    assert _max_queued_jobs() == 32
    monkeypatch.setenv("JARVIS_INGEST_MAX_QUEUED", " 64 ")
    assert _max_queued_jobs() == 64
    monkeypatch.setenv("JARVIS_INGEST_MAX_QUEUED", "0")
    assert _max_queued_jobs() == 1
    monkeypatch.setenv("JARVIS_INGEST_MAX_QUEUED", "nope")
    assert _max_queued_jobs() == 32


def test_space_claim_and_bad_facts_refused():
    with pytest.raises(contract.IngestJobRefusalError):
        contract.judge(
            "queue_limit", contract.GLOBAL_SPACE,
            {"raw_empty": True, "space_id": "other"})
    with pytest.raises(contract.IngestJobRefusalError):
        contract.judge(
            "classify", contract.GLOBAL_SPACE,
            {"phase": "code", "code_taken": False,
             "message_known": True})
    with pytest.raises(contract.IngestJobRefusalError):
        contract.judge(
            "progress", contract.GLOBAL_SPACE,
            {"phase": "paged", "status_succeeded": False,
             "total_pages": 1, "extracted_pages": "x",
             "embedded_pages": 0})
    # Denominator is the second probe read; a zero there
    # is the old float-division-by-zero verdict.
    assert contract.judge(
        "progress", contract.GLOBAL_SPACE,
        {"phase": "paged", "status_succeeded": False,
         "total_pages": 0, "extracted_pages": 0,
         "embedded_pages": 0}) == {"zero_division": True}


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.IngestJobContractError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.IngestJobContractError):
        _friendly_ingest_error(ValueError("x"))
    with pytest.raises(contract.IngestJobContractError):
        _Job(job_id="j", document_id="d").progress_percent()
    monkeypatch.setenv("JARVIS_INGEST_MAX_QUEUED", "8")
    with pytest.raises(contract.IngestJobContractError):
        _max_queued_jobs()
