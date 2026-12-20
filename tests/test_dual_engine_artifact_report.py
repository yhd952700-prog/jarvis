"""Dual-engine artifact report core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.artifact_report import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route artifact-report adapter calls to the one-shot TS core."""
    import src.dual_engine.artifact_report as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _record(path, version=1, workspace="/ws", execution_id=None,
            goal_id=None, sha=None):
    from src.artifacts.index import ArtifactRecord

    return ArtifactRecord(
        artifact_id=f"{workspace}:{path}:{version}",
        workspace=workspace,
        path=path,
        abs_path=f"{workspace}/{path}",
        version=version,
        content_sha256=sha,
        size=None,
        execution_id=execution_id,
        goal_id=goal_id,
        correlation_id=None,
        task_id=None,
        task_name=None,
        capability_id=None,
        agent_id=None,
        journal_seq=None,
        source="test",
        recorded_at="2026-12-19T00:00:00+00:00",
    )


def test_latest_per_path(ts_core):
    from src.artifacts.report import latest_per_path

    records = [
        _record("a.md", 1),
        _record("b.md", 1),
        _record("a.md", 3),
        _record("a.md", 2, workspace="/other"),
        _record("a.md", 2),
    ]
    latest = latest_per_path(records)
    assert [(r.workspace, r.path, r.version) for r in latest] == [
        ("/ws", "a.md", 3),
        ("/ws", "b.md", 1),
        ("/other", "a.md", 2),
    ]


def test_usage_and_cleanup_end_to_end(ts_core, tmp_path):
    from src.artifacts.index import ArtifactIndex
    from src.artifacts.report import cleanup_suggestions, usage

    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "docs").mkdir()
    (ws / "docs" / "b.md").write_text("b" * 100)
    (ws / "root.txt").write_text("a" * 10)
    (ws / "dup1.txt").write_text("same-content")
    (ws / "dup2.txt").write_text("same-content")
    index = ArtifactIndex(str(tmp_path / "artifacts.db"))
    try:
        for rel in ("docs/b.md", "root.txt", "dup1.txt", "dup2.txt"):
            index.record(workspace=str(ws), path=rel, execution_id="exec-1")
        summary = usage(index, str(ws), top=1)
        assert summary.total_files == 4
        assert summary.total_bytes == 134
        assert [state.path for state in summary.largest] == ["docs/b.md"]
        suggestions = cleanup_suggestions(index, str(ws))
        duplicate = [s for s in suggestions if s.kind == "duplicate_content"]
        assert len(duplicate) == 1
        assert duplicate[0].paths == ("dup1.txt", "dup2.txt")
        assert duplicate[0].reclaimable_bytes == len("same-content")
    finally:
        index.close()


def test_invalid_top_and_min_versions_fail_closed(ts_core, tmp_path):
    from src.artifacts.index import ArtifactIndex
    from src.artifacts.report import (
        ArtifactReportError,
        cleanup_suggestions,
        usage,
    )

    ws = tmp_path / "ws"
    ws.mkdir()
    index = ArtifactIndex(str(tmp_path / "artifacts.db"))
    try:
        with pytest.raises(ArtifactReportError):
            usage(index, str(ws), top=1.5)  # type: ignore[arg-type]
        with pytest.raises(ArtifactReportError):
            cleanup_suggestions(index, str(ws), min_versions="3")  # type: ignore[arg-type]
    finally:
        index.close()


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.artifact_report import ArtifactReportRefusalError

    with pytest.raises(ArtifactReportRefusalError) as caught:
        ts_core.call(
            "latest",
            "global_legacy",
            {"records": [], "artifact_space_id": "other-space"},
        )
    assert caught.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.artifact_report as contract
    from src.artifacts.report import latest_per_path
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(request):
        raise SidecarUnavailableError("down")

    client = contract.ArtifactReportClient(boom)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(SidecarUnavailableError):
        latest_per_path([_record("a.md", 1)])


def test_python_judgement_deleted():
    text = (ROOT / "src/artifacts/report.py").read_text(encoding="utf-8")
    for gone in (
        "def _execution_outcome",
        "by_execution.setdefault",
        "versions.setdefault",
        "by_hash",
        "buckets.setdefault",
        "suggestions.sort",
    ):
        assert gone not in text
    assert "artifact-report.ts" in text
