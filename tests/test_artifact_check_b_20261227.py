"""artifact-check-b guards: residual exact/secret/unbounded
shapes and verdict-vs-staged-facts reconciliation."""
import pytest

from src.common.artifact_value import (
    exact_int_or_none, judged_cleanup_result, judged_cli_verdict,
    judged_latest_indices, judged_usage_result,
)
from src.artifacts.index import ArtifactRecord
from src.artifacts.report import ArtifactReportError, _judged_records

SECRET = "sk-" + "a" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


def test_counts_and_caps_judged():
    assert exact_int_or_none(5, minimum="x") is None
    assert exact_int_or_none(5, minimum=True) is None
    assert judged_latest_indices({"indices": [0]}, "x") is None
    assert judged_latest_indices({"indices": [0]}, True) is None
    assert judged_latest_indices({"indices": [0]}, -1) is None
    usage = {"total_files": 0, "total_bytes": 0, "index_records": 0,
             "missing_records": 0, "directories": [],
             "largest_indices": []}
    assert judged_usage_result(
        usage, index_records=0, latest_count=0, dir_count=0,
        exists_count=0, exists_bytes=0, top="x") is None
    assert judged_usage_result(
        usage, index_records=0, latest_count=0, dir_count=True,
        exists_count=0, exists_bytes=0, top=10) is None
    assert judged_cleanup_result(
        {"suggestions": []}, record_count="x",
        latest_indices=set()) is None
    assert judged_cleanup_result(
        {"suggestions": []}, record_count=1,
        latest_indices={True}) is None


def test_cleanup_evil_and_unbounded_ids():
    evil = {"suggestions": [{
        "kind": "failed_execution", "record_indices": [0],
        "reclaimable_bytes": 10, "execution": 0,
        "outcome": EvilEq(), "files": 1}]}
    assert judged_cleanup_result(
        evil, record_count=1, latest_indices={0}) is None
    big = {"suggestions": [{
        "kind": "failed_execution", "record_indices": [0],
        "reclaimable_bytes": 10, "execution": 999999,
        "outcome": "failed", "files": 1}]}
    assert judged_cleanup_result(
        big, record_count=1, latest_indices={0}) is None
    pile = {"suggestions": [{
        "kind": "version_pileup", "record_indices": [0],
        "reclaimable_bytes": 0, "path": 999999, "versions": 3,
        "latest_version": 0, "latest_status": "missing",
        "latest_size": None}]}
    assert judged_cleanup_result(
        pile, record_count=1, latest_indices={0}) is None
    dup = {"suggestions": [
        {"kind": "stale_record", "record_indices": [0],
         "reclaimable_bytes": 0, "records": 1,
         "statuses": ["missing"]},
        {"kind": "stale_record", "record_indices": [0],
         "reclaimable_bytes": 0, "records": 1,
         "statuses": ["missing"]}]}
    assert judged_cleanup_result(
        dup, record_count=1, latest_indices={0}) is None
    ok = {"suggestions": [{
        "kind": "failed_execution", "record_indices": [0],
        "reclaimable_bytes": 10, "execution": 0,
        "outcome": "failed", "files": 1}]}
    assert judged_cleanup_result(
        ok, record_count=1, latest_indices={0}) is not None


def test_cli_unhashable_and_evil():
    assert judged_cli_verdict(
        {}, {"phase": "by_key_kind", "kind": []}) is None
    assert judged_cli_verdict(
        {}, {"phase": "row_fields", "kind": {}}) is None
    assert judged_cli_verdict(
        {"action": "raise", "source": EvilEq()},
        {"phase": "fmt_bytes"}) is None
    assert judged_cli_verdict(
        {"action": "handler", "handler": EvilEq()},
        {"phase": "main_dispatch", "eq_execution": True}) is None


def _rec(**kw):
    data = dict(
        artifact_id="a1", workspace="/tmp/ws", path="x.txt",
        abs_path="/tmp/ws/x.txt", version=1, content_sha256=None,
        size=5, execution_id="e1", goal_id=None,
        correlation_id=None, task_id=None, task_name="t",
        capability_id=None, agent_id=None, journal_seq=None,
        source="direct", recorded_at="2026-01-01T00:00:00+00:00")
    data.update(kw)
    return ArtifactRecord(**data)


def test_records_secret_unsafe_and_shape():
    assert _judged_records([_rec()])[0].artifact_id == "a1"
    for bad in (
            _rec(task_name=SECRET), _rec(execution_id=SECRET),
            _rec(path="x\u202etxt"), _rec(size=10 ** 400),
            _rec(size=True), _rec(version=0),
            _rec(content_sha256="zz"), _rec(journal_seq="1"),
            _rec(path="../etc/passwd"), _rec(abs_path="/etc/passwd"),
            _rec(source=SECRET), _rec(recorded_at=SECRET)):
        with pytest.raises(ArtifactReportError):
            _judged_records([bad])
    with pytest.raises(ArtifactReportError):
        _judged_records([_rec(), _rec()])
