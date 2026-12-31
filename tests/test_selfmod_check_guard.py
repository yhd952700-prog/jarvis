"""selfmod-check guard: shape/false-success judgement (20261226)."""
import json
import pathlib

import pytest

from src.gateway.selfmod import _is_owner, _public, is_phase1_allowed
from src.selfmod.commands import normalise_command
from src.selfmod.errors import InvalidEdit, SelfModError
from src.selfmod.evidence import build_evidence, evidence_path
from src.selfmod.models import FileEdit, RunResult
from src.selfmod.service import SelfModService


def _svc(tmp_path, **kw):
    ws = tmp_path / "ws"; ws.mkdir(exist_ok=True)
    return SelfModService(ws, **kw)


def test_allow_promote_only_true(tmp_path):
    svc = _svc(tmp_path, allow_promote="false")
    assert svc.allow_promote is False
    svc.close()


def test_garbage_limits_refused(tmp_path):
    with pytest.raises(ValueError):
        _svc(tmp_path, max_file_bytes="x")
    with pytest.raises(ValueError):
        _svc(tmp_path, limits={"timeout_seconds": 1})


def test_propose_shape_refused(tmp_path):
    svc = _svc(tmp_path)
    bad = [
        dict(title=["x"], rationale="", edits=[{"path": "src/a.py", "content": "x"}]),
        dict(title="t", rationale="", edits={"path": "src/a.py", "content": "x"}),
        dict(title="t", rationale="", edits=[{"path": ["src/a.py"], "content": "x"}]),
        dict(title="t", rationale="", edits=[FileEdit("src/a.py", b"x")]),
        dict(title="t", rationale="", edits=[{"path": "src/a.py", "content": "x" * 2_000_000}]),
    ]
    for kw in bad:
        with pytest.raises((InvalidEdit, ValueError)):
            svc.propose(**kw)
    with pytest.raises(Exception):
        svc.confirm("x", approver=["a"])
    svc.close()


def test_run_result_false_success():
    assert RunResult(["x"], False, False, "", 0, "").passed is False
    assert RunResult(["x"], 0, "false", "", 0, "").passed is False
    assert RunResult(["x"], 0, False, "", 0, "").passed is True
    assert RunResult("pytest", 0, False, "", 0, "").to_dict()["command"] == []


def test_phase1_traversal_refused():
    assert is_phase1_allowed("frontend/src/x.css") is True
    assert is_phase1_allowed("frontend/src/locales/en.json") is True
    assert is_phase1_allowed("frontend/src/../../src/security/x.css") is False
    assert is_phase1_allowed("frontend/src/xlocales/evil.json") is False
    assert is_phase1_allowed("frontend/src/locales/../secret.json") is False
    assert is_phase1_allowed(["frontend/src/x.css"]) is False


def test_public_shape_and_id():
    assert _public({"id": "p1", "edits": [{"path": "a"}]})["proposal_id"] == "p1"
    assert _public({"edits": "abc"})["files"] == []
    assert _public({"edits": [{"path": ["a"]}, "x"]})["files"] == []


def test_owner_only_true(monkeypatch):
    import src.gateway.auth as auth
    monkeypatch.setattr(auth, "_account_is_root", lambda p: {"is_root": "false"})
    assert _is_owner("x") is False
    monkeypatch.setattr(auth, "_account_is_root", lambda p: {"is_root": True})
    assert _is_owner("x") is True


def test_command_tokens_judged():
    with pytest.raises(Exception):
        normalise_command([["python"], "-m", "pytest"])
    with pytest.raises(Exception):
        normalise_command("python -m pytest")


def test_evidence_shape_and_reserved():
    with pytest.raises(ValueError):
        build_evidence(proposal_id="p", edits="ab", diff="", diff_stat={}, gate_report={})
    doc = build_evidence(proposal_id="p", edits=[{"path": "a", "content": "x"}],
                         diff="", diff_stat={}, gate_report={},
                         extra={"result": "PASS", "schema": "evil", "verdict": {"passed": True}})
    assert doc["result"] == "FAIL" and doc["schema"] != "evil"
    assert evidence_path(pathlib.Path("/tmp"), ["p"]).name == "unknown.json"


def test_restore_backup_shape(tmp_path):
    svc = _svc(tmp_path)
    bd = tmp_path / "bk"; bd.mkdir()
    for manifest in ([], {"schema": "jarvis.selfmod-backup/1", "entries": "ab"},
                     {"schema": "jarvis.selfmod-backup/1",
                      "entries": [{"path": "src/a.py", "existed": "false"}]},
                     {"schema": "jarvis.selfmod-backup/1",
                      "entries": [{"path": ["src/a.py"], "existed": False}]}):
        (bd / "backup.json").write_text(json.dumps(manifest))
        with pytest.raises(SelfModError):
            svc._restore_backup(bd)
    svc.close()
