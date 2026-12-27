"""selfmod-check-c guards: cli/models/commands/service/evidence residual."""
import hashlib
import json

import pytest

from src.selfmod.cli import main as cli_main
from src.selfmod.commands import TestCommandPolicy
from src.selfmod.errors import SelfModError
from src.selfmod.evidence import build_evidence, content_digest, rollback_command, write_evidence
from src.selfmod.models import FileEdit, Proposal, RunResult, SelfModResourceLimits
from src.selfmod.service import SelfModService


def _svc(tmp_path, **kw):
    ws = tmp_path / "ws"; ws.mkdir(exist_ok=True)
    (ws / "a.py").write_text("x=1\n")
    return SelfModService(ws, **kw), ws


def test_rollback_backup_dir_must_stay_in_state(tmp_path):
    svc, ws = _svc(tmp_path)
    p = svc.propose(title="t", rationale="", edits=[{"path": "a.py", "content": "x=2\n"}])
    evil = tmp_path / "evil"; (evil / "files").mkdir(parents=True)
    (evil / "files" / "a.py").write_text("PWNED\n")
    (evil / "backup.json").write_text(json.dumps({
        "schema": "jarvis.selfmod-backup/1", "proposal_id": p["id"],
        "entries": [{"path": "a.py", "existed": True,
                     "sha256": hashlib.sha256(b"PWNED\n").hexdigest()}]}))
    svc.ledger.update(p["id"], status="applied", backup_dir=str(evil))
    with pytest.raises(SelfModError):
        svc.rollback(p["id"])
    assert (ws / "a.py").read_text() == "x=1\n"
    svc.close()


def test_service_construct_shape_and_empty_allowlist(tmp_path):
    with pytest.raises(ValueError):
        SelfModService({"token": "s"})
    svc, _ws = _svc(tmp_path, allowed_test_commands=[])
    assert svc.test_commands.allowed == ()
    svc.close()
    with pytest.raises(ValueError):
        _svc(tmp_path, limits=SelfModResourceLimits(timeout_seconds=float("inf")))
    with pytest.raises(ValueError):
        _svc(tmp_path, limits=SelfModResourceLimits(memory_mb="x"))
    with pytest.raises(ValueError):
        _svc(tmp_path, limits=SelfModResourceLimits(poll_interval_seconds=0))


def test_models_to_dict_clean_not_crash_or_ride():
    doc = Proposal(id="x", created_at="", updated_at="", title={"token": "s"},
                   rationale="", status="passed", diff="", edits="ab",
                   base_hashes={"a": {"token": 1}}, test_command="rm",
                   test_summary=[1]).to_dict()
    assert doc["title"] == "" and doc["status"] == "passed"
    assert doc["edits"] == [] and doc["base_hashes"] == {}
    assert doc["test_command"] is None and doc["test_summary"] == {}
    assert FileEdit(path={"t": 1}, content=[1]).to_dict() == {
        "path": "", "content": None, "delete": True}
    run = RunResult(["x"], {"t": 1}, "false", {"t": 1}, float("nan"), {"t": 1}).to_dict()
    assert run["returncode"] == -1 and run["timed_out"] is False
    assert run["limit_reason"] == "" and run["output_tail"] == ""
    assert run["passed"] is False


def test_evidence_build_shape_and_rollback_quote(tmp_path):
    base = dict(proposal_id="p1", edits=[{"path": "a.py", "content": "x"}],
                diff="d", diff_stat={}, gate_report={})
    for kw in (dict(proposal_id={"t": 1}), dict(result="PASS "),
               dict(stage="bogus"), dict(diff={"t": 1}),
               dict(gate_report=[1]), dict(test=[1]),
               dict(approver={"t": 1}), dict(base_hashes=[("a", "b")])):
        with pytest.raises(ValueError):
            build_evidence(**{**base, **kw})
    assert rollback_command("p1").endswith("--proposal-id p1")
    assert rollback_command("x; rm -rf / #").endswith("--proposal-id 'x; rm -rf / #'")
    with pytest.raises(ValueError):
        content_digest([1])
    with pytest.raises(ValueError):
        write_evidence(tmp_path, [1])


def test_cli_garbage_refused_not_crash(tmp_path):
    assert cli_main(["--workspace", str(tmp_path), "--timeout", "nan", "list"]) == 1
    assert cli_main(["--workspace", str(tmp_path), "--memory-mb", "-5", "list"]) == 1
    assert cli_main(["--workspace", str(tmp_path), "propose",
                     "--edits-file", str(tmp_path / "nope.json"),
                     "--title", "t"]) == 1
    bad = tmp_path / "bad.json"; bad.write_text("{oops")
    assert cli_main(["--workspace", str(tmp_path), "propose",
                     "--edits-file", str(bad), "--title", "t"]) == 1


def test_command_policy_shape_and_error_single_line():
    with pytest.raises(Exception):
        TestCommandPolicy(None)
    with pytest.raises(Exception) as exc:
        TestCommandPolicy().validate(["python", "-m", "pytest\nFAKE PASS"])
    assert "\nFAKE" not in str(exc.value)
