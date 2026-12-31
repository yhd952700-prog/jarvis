"""artifact-check 20261227 guard: report/CLI verdict refill + CLI adapter.

Tampered TS verdicts must fail closed neutrally: index -1 must not
wrap to another artifact, garbage outcome must not read cancelled,
a tampered CLI lookup/handler must never dispatch to an arbitrary
index method, and container/secret shapes must never ride IPC,
errors or presentation. TS cores remain judgement authority;
Python only judges refill shape against staged facts.
"""
from __future__ import annotations

import argparse
import os

import pytest

from src.artifacts import cli as CLI
from src.artifacts import report as R
from src.artifacts.index import ArtifactIndex
from src.dual_engine import artifacts_cli_judgement as C

SECRET = "sk-artifact-probe-secret-1234567890"


@pytest.fixture()
def env(tmp_path):
    ws = os.path.realpath(str(tmp_path / "ws"))
    os.makedirs(ws)
    for rel, text in (("a.txt", "hello"), ("b.txt", "world!")):
        with open(os.path.join(ws, rel), "w", encoding="utf-8") as fh:
            fh.write(text)
    idx = ArtifactIndex(str(tmp_path / "idx.db"))
    for rel in ("a.txt", "b.txt"):
        idx.record(workspace=ws, path=rel, execution_id="exec-1",
                   goal_id="g1")
    yield idx, ws
    idx.close()


def _records(idx):
    return idx.artifacts_for_execution("exec-1")


def test_latest_refill_judged(env, monkeypatch):
    idx, _ws = env
    records = _records(idx)
    for bad in ({"indices": [-1]}, {"indices": [999]},
                {"indices": [0, 0]}, {"indices": [True]},
                {"indices": ["0"]}, {"indices": "01"},
                {"indices": [0], "api_key": SECRET}, "x",
                {"indices": [[SECRET]]}):
        monkeypatch.setattr(R, "_call", lambda m, p, b=bad: b)
        with pytest.raises(R.ArtifactReportError) as ei:
            R.latest_per_path(records)
        assert SECRET not in str(ei.value)
    # artifact-check-b: verdict order reconciles with staged
    # facts (first-seen key order), fabricated order rejected.
    monkeypatch.setattr(R, "_call", lambda m, p: {"indices": [1, 0]})
    with pytest.raises(R.ArtifactReportError):
        R.latest_per_path(records)
    monkeypatch.setattr(R, "_call", lambda m, p: {"indices": [0, 1]})
    assert [r.path for r in R.latest_per_path(records)] == ["a.txt", "b.txt"]
    # bare-string / garbage records never iterate as records
    with pytest.raises(R.ArtifactReportError):
        R.latest_per_path("ab")  # type: ignore[arg-type]
    assert R.status_label(SECRET * 20) == "未知"
    assert R.status_label("missing") == "缺失"


def test_usage_refill_judged(env, monkeypatch):
    idx, ws = env

    def install(res):
        monkeypatch.setattr(
            R, "_call",
            lambda m, p: {"indices": [0, 1]} if m == "latest" else res)

    good = {"total_files": 2, "total_bytes": 11, "index_records": 2,
            "missing_records": 0,
            "directories": [{"dir": 0, "files": 2, "bytes": 11}],
            "largest_indices": [1, 0]}
    install(good)
    summary = R.usage(idx, ws)
    assert (summary.total_files, summary.total_bytes) == (2, 11)

    for bad in (
        {**good, "total_files": -1, "total_bytes": -5},
        {**good, "index_records": 999, "missing_records": 999},
        {**good, "total_files": [SECRET]},
        {**good, "directories": [{"dir": -1, "files": 1, "bytes": 5}]},
        {**good, "directories": [{"dir": 999, "files": 1, "bytes": 5}]},
        {**good, "largest_indices": [-1]},
        {**good, "largest_indices": [0, 0]},
        {**good, "api_key": SECRET},
        "x",
    ):
        install(bad)
        with pytest.raises(R.ArtifactReportError) as ei:
            R.usage(idx, ws)
        assert SECRET not in str(ei.value)
    with pytest.raises(R.ArtifactReportError):
        R.usage(idx, ws, top=True)  # type: ignore[arg-type]


def test_cleanup_refill_judged(env, monkeypatch):
    idx, ws = env

    def install(suggestions):
        monkeypatch.setattr(
            R, "_call",
            lambda m, p: {"indices": [0, 1]} if m == "latest"
            else {"suggestions": suggestions})

    os.remove(os.path.join(ws, "a.txt"))  # b: stale must be truly missing
    good = [{"kind": "stale_record", "record_indices": [0],
             "reclaimable_bytes": 0, "records": 1,
             "statuses": ["missing"]}]
    install(good)
    assert R.cleanup_suggestions(idx, ws)[0].kind == "stale_record"

    for bad in (
        [{"kind": SECRET, "record_indices": [0],
          "reclaimable_bytes": 0}],
        [{"kind": "stale_record", "record_indices": [-1],
          "reclaimable_bytes": -99, "records": 999,
          "statuses": [SECRET]}],
        [{"kind": "failed_execution", "record_indices": [0],
          "reclaimable_bytes": 5, "execution": 0,
          "outcome": "banana", "files": 999}],
        [{"kind": "duplicate_content", "record_indices": [0, 1],
          "reclaimable_bytes": 5, "hash": 0, "keep_index": -1,
          "files": 999, "size_each": [SECRET]}],
        [{"kind": "version_pileup", "record_indices": [0],
          "reclaimable_bytes": 0, "path": 0, "versions": 999,
          "latest_version": 999, "latest_status": SECRET,
          "latest_size": [SECRET]}],
        [{"kind": "stale_record", "record_indices": [],
          "reclaimable_bytes": 0, "records": 0, "statuses": []}],
        [{"kind": "stale_record", "record_indices": [0],
          "reclaimable_bytes": 0, "records": 1,
          "statuses": ["missing"], "api_key": SECRET}],
    ):
        install(bad)
        with pytest.raises(R.ArtifactReportError) as ei:
            R.cleanup_suggestions(idx, ws)
        assert SECRET not in str(ei.value)
    with pytest.raises(R.ArtifactReportError):
        R.cleanup_suggestions(idx, ws, min_versions="3")  # type: ignore[arg-type]


def test_cli_adapter_envelope_judged():
    assert C.envelope_space_id([SECRET]) == "global_legacy"
    assert C.envelope_space_id("global_legacy") == "global_legacy"
    req = C.build_request("cli", "global_legacy",
                          {"phase": "fmt_bytes", "api_key": SECRET})
    assert "api_key" not in req["params"]
    for bad_call in (
        lambda: C.build_request(SECRET, "global_legacy", {}),
        lambda: C.build_request([SECRET], "global_legacy", {}),
        lambda: C.build_request("cli", "global_legacy", "abc"),
        lambda: C.unwrap_response("x"),
        lambda: C.unwrap_response(
            {"ok": False, "error": {"name": [SECRET],
                                    "message": [SECRET],
                                    "reason": [SECRET]}}),
        lambda: C.ArtifactsCliClient(
            lambda r: (_ for _ in ()).throw(
                RuntimeError(SECRET))).call(
                    "cli", "global_legacy", {}),
    ):
        with pytest.raises(Exception) as ei:
            bad_call()
        assert SECRET not in str(ei.value)
        assert not isinstance(ei.value, (TypeError, AttributeError,
                                         KeyError, ValueError)) or \
            isinstance(ei.value, C.ArtifactsCliContractError)

    class FakeSidecar:
        def call(self, *a, **k):
            return {"nope": 1}

    for bad_req in ({"space_id": "global_legacy", "method": "cli",
                     "params": {}},
                    {"space_id": [SECRET], "method": [SECRET],
                     "params": {"api_key": SECRET}},
                    "x"):
        with pytest.raises(C.SidecarUnavailableError) as ei:
            C.sidecar_transport(FakeSidecar())(bad_req)
        assert SECRET not in str(ei.value)


def test_cli_verdict_refill_judged(env, monkeypatch):
    idx, _ws = env
    args = argparse.Namespace(all_versions=False, as_json=True,
                              execution_id="exec-1", goal_id="g1")

    def install(fn):
        monkeypatch.setattr(CLI._contract, "judge",
                            lambda m, s, p: fn(p))

    # tampered lookup must never dispatch to index.close etc.
    def tamper_lookup(p):
        if p.get("phase") == "by_key_kind":
            return {"action": "kind", "command": SECRET,
                    "key_attr": "execution_id", "lookup": "close",
                    "empty_id": "execution_empty",
                    "title_id": "execution_title"}
        if p.get("phase") == "by_key_lookup":
            return {"action": "lookup", "latest_only": "false"}
        return {"action": "json"}

    install(tamper_lookup)
    with pytest.raises(Exception) as ei:
        CLI._cmd_by_key(idx, args, kind="execution")
    assert SECRET not in str(ei.value)

    install(lambda p: {"action": "fields", "fields": [SECRET]})
    with pytest.raises(Exception) as ei:
        CLI._row("state", {"path": "a"})
    assert SECRET not in str(ei.value)

    install(lambda p: "garbage")
    with pytest.raises(Exception):
        CLI._fmt_bytes(10)

    # legit verdict shapes still pass
    install(lambda p: {"action": "value"})
    assert CLI._fmt_bytes(10)
    install(lambda p: {"action": "fields",
                       "fields": ["path", "version", "size",
                                  "recorded_at", "status", "task"]})
    assert CLI._row("state", {"path": "a", "version": "1",
                              "size": "-", "recorded_at": "t",
                              "status": "s", "task": "-"})[0] == "a"
