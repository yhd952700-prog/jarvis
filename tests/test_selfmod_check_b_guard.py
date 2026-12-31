"""selfmod-check-b guards: gates/generator residual shapes fail closed."""
import json
from pathlib import Path

import pytest

from src.selfmod import gates as g
from src.selfmod.generator import Finding
from src.selfmod.models import FileEdit


def _finalize(approvals):
    return g._run_finalize_stage(
        "G13", root=Path("."), edits=[FileEdit("src/x.py", "a")],
        snapshot=None, evidence=None, approvals=approvals, diff="")


def test_g13_approver_must_be_real_text():
    assert _finalize({"test": {"approver": ["t"]},
                      "promote": {"approver": {"x": 1}}}).status == "fail"
    assert _finalize("yes").status == "fail"
    assert _finalize({"test": "bob", "promote": "bob"}).status == "fail"
    assert _finalize({"test": {"approver": "  "},
                      "promote": {"approver": "bob"}}).status == "fail"
    assert _finalize({"test": {"approver": "ann"},
                      "promote": {"approver": "bob"}}).status == "pass"


def test_g11_manifest_shape():
    def run(manifest):
        return g._run_copy_stage(
            "G11", root=Path("."), edits=[], diff="", changed=[],
            stat=g.diff_stat(""), policy=None, limits=None, run_cmd=None,
            input_manifest=manifest)
    assert run("fp").status == "fail"
    assert run({"fingerprint": ["x"]}).status == "fail"
    assert run({"fingerprint": "  "}).status == "fail"
    bad = run({"fingerprint": "f", ("a", "b"): 1})
    assert bad.status == "fail" and "('a'" not in bad.reason
    assert run({"fingerprint": "f", "model": "m"}).status == "pass"


def test_validate_snapshot_shape_and_hash(tmp_path):
    (tmp_path / "files").mkdir()
    (tmp_path / "files" / "a.py").write_text("hi")
    import hashlib
    digest = hashlib.sha256(b"hi").hexdigest()
    cases = [
        ([], True),
        ({"entries": "a.py"}, True),
        ({"entries": ["a.py"]}, True),
        ({"entries": [{"path": "a.py", "existed": "false"}]}, True),
        ({"entries": [{"path": "a.py", "existed": True}]}, True),
        ({"entries": [{"path": "a.py", "existed": True, "sha256": "x"}]}, True),
        ({"entries": [{"path": "a.py", "existed": True, "sha256": digest}]}, False),
        ({"entries": [{"path": "a.py", "existed": False, "sha256": None}]}, False),
    ]
    for manifest, bad in cases:
        (tmp_path / "backup.json").write_text(json.dumps(manifest))
        problems = g.validate_snapshot(tmp_path, [FileEdit("a.py", "new")])
        assert bool(problems) is bad, manifest
    assert g.validate_snapshot(["x"], [])
    assert g.validate_snapshot(tmp_path, "a.py")


def test_gate_report_result_derived_and_garbage_safe():
    report = g.GateReport(stage="copy",
                          gates=[g.GateResult("G0", "x", "fail", "bad")],
                          started_at="t", duration_ms=1)
    assert report.result == "FAIL"
    assert report.to_dict()["result"] == "FAIL"
    garbage = g.GateReport(stage=["x"], gates="nope", started_at=None,
                           duration_ms=float("nan"), result="PASS")
    doc = garbage.to_dict()
    assert doc["gates"] == [] and doc["duration_ms"] == 0
    assert g.GateResult("G0", "x", "banana", "r").status == "fail"
    assert g.CommandResult("pytest -q", False, "pass", "", -1, "", "").to_dict()[
        "command"] == ""


def test_gate_from_commands_empty_never_passes():
    assert g._gate_from_commands("G1", []).status == "fail"
    failed = g.CommandResult([], 1, "fail", "x", 0, "", "")
    assert g._gate_from_commands("G1", [failed]).status == "fail"


def test_parse_counts_and_classify_empty_diff():
    assert g.parse_test_counts("9" * 5000 + " passed") == {}
    assert g.parse_test_counts("3 passed, 1 failed") == {"passed": 3, "failed": 1}
    tier = g.classify_frontend_change(
        [FileEdit("frontend/x.css", "body{color:red}")], "")
    assert tier["tier"] == "major"


def test_run_gates_garbage_edits_refused(tmp_path):
    with pytest.raises(ValueError):
        g.run_gates(tmp_path, edits="src/x.py", diff="", policy=None, limits=None)
    with pytest.raises(ValueError):
        g.run_gates(tmp_path, edits=[], diff="", policy=None, limits=None,
                    stage=["copy"])


def test_finding_from_dict_shape():
    finding = Finding.from_dict({
        "id": ["x"], "source": {"a": 1}, "paths": "src/a.py",
        "auto_eligible": "false", "title": "t"})
    assert finding.id == "" and finding.source == ""
    assert finding.paths == ("src/a.py",)
    assert finding.auto_eligible is False
    assert Finding.from_dict("nope").id == ""
    assert Finding.from_dict({"id": "f1", "auto_eligible": True}).auto_eligible
