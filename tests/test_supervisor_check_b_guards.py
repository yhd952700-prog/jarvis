"""supervisor-check-b guards: exact/secret/bidi/state-file shapes."""
import json
import sys
from pathlib import Path

import pytest

from src.common import supervisor_value as sv
from src.workers.process_supervisor import ProcessSupervisor, main, read_status

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def split(self, *a, **k):
        return [SECRET]

    def strip(self, *a, **k):
        return SECRET


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter(["true"] + [SECRET] * 5000)


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilFloat(float):
    def __float__(self):
        return 1.0


class EvilPath(Path):
    def __str__(self):
        return SECRET


def _sup(tmp_path, **kw):
    kw.setdefault("name", "w")
    kw.setdefault("state_dir", tmp_path)
    return ProcessSupervisor(["true"], **kw)


def test_evil_subclass_hooks_never_run(tmp_path):
    assert sv.clean_text_or_none(EvilStr("hello")) is None
    assert sv.clean_command(EvilList()) is None
    assert sv.clean_command(["true", EvilStr("x")]) is None
    assert sv.clean_count(EvilInt(10**12)) is None
    assert sv.clean_seconds(EvilFloat(float("inf"))) is None
    assert sv.clean_path(EvilPath("/tmp/x")) is None
    assert sv.clean_name(EvilStr("worker")) is None
    assert sv.clean_kind(EvilStr("worker"), ("worker",)) is None
    assert sv.parse_env_float(EvilStr("1.0")) is None
    with pytest.raises(ValueError):
        _sup(tmp_path, name=EvilStr("w"))
    with pytest.raises(ValueError):
        ProcessSupervisor(EvilList(), name="w", state_dir=tmp_path)
    # real shapes still pass
    assert sv.clean_name("worker") == "worker"
    assert sv.clean_command(("true", "--flag")) == ["true", "--flag"]
    assert sv.clean_path(Path("/tmp/x")) == Path("/tmp/x")


def test_secret_and_bidi_text_path_command_presentation(tmp_path):
    assert sv.clean_text_or_none(f"failed {SECRET}") is None
    assert sv.clean_text_or_none("bad \u202eevil") is None
    assert sv.clean_path("/tmp/" + SECRET) is None
    assert sv.clean_path("/tmp/\u202eevil") is None
    with pytest.raises(ValueError):
        ProcessSupervisor(["true", "\u202eevil"], name="w", state_dir=tmp_path)
    # secret argv may execute but never rides state/status/audit presentation
    audits = []
    sup = ProcessSupervisor(
        ["python", "--api-key", SECRET, "--token=" + SECRET],
        name="w", state_dir=tmp_path,
        audit_sink=lambda a, o, d: audits.append((a, o, d)))
    sup._set_state("running", event="started")
    assert SECRET not in (tmp_path / "w.json").read_text()
    assert SECRET not in json.dumps(sup.status())
    assert sup.status()["command"] == [
        "python", "--api-key", "[redacted]", "--token=[redacted]"]
    sup._audit("supervisor.start", "started",
               {"command": sv.judged_command(sup.command)})
    assert SECRET not in json.dumps(audits)


def test_state_file_strict_judged_and_symlink(tmp_path):
    (tmp_path / "d.json").write_text(
        '{"state":"dead","state":"running","consecutive_failures":0}')
    assert read_status(tmp_path, "d") is None
    (tmp_path / "n.json").write_text(json.dumps({
        "state": "dead", "consecutive_failures": 3,
        "api_key": SECRET, "last_exit_reason": f"boom {SECRET}",
        "history": [{"event": "crashed", "reason": SECRET}] * 5000,
        "command": ["python", "--api-key", SECRET],
        "pid": {"x": 1}, "restart_count": "9",
    }).replace('"consecutive_failures": 3', '"consecutive_failures": NaN'))
    nan_state = read_status(tmp_path, "n")
    assert nan_state["consecutive_failures"] == 0  # NaN field-cleaned
    assert SECRET not in json.dumps(nan_state)
    (tmp_path / "n.json").write_text(json.dumps({
        "state": "dead", "consecutive_failures": 3,
        "api_key": SECRET, "last_exit_reason": f"boom {SECRET}",
        "history": [{"event": "crashed", "reason": SECRET}] * 5000,
        "command": ["python", "--api-key", SECRET],
        "pid": {"x": 1}, "restart_count": "9",
    }))
    state = read_status(tmp_path, "n")
    assert state["state"] == "dead"
    assert state["consecutive_failures"] == 3
    assert "api_key" not in state
    assert state["last_exit_reason"] is None
    assert len(state["history"]) <= 20
    assert SECRET not in json.dumps(state)
    assert state["pid"] is None and state["restart_count"] == 0
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"state": "dead", "secret": SECRET}))
    (tmp_path / "s.json").symlink_to(outside)
    assert read_status(tmp_path, "s") is None


def test_env_underscore_and_cli_child_dashdash_preserved(tmp_path, monkeypatch):
    assert sv.parse_env_float("1_0") is None
    assert sv.parse_env_int("1_0") is None
    assert sv.parse_env_int("9" * 5000) is None
    out = tmp_path / "argv.json"
    code = f"import sys,json;open({str(out)!r},'w').write(json.dumps(sys.argv))"
    rc = main(["supervise", "--name", "cli", "--state-dir", str(tmp_path),
               "--", sys.executable, "-c", code, "--", "--flag"])
    assert rc == 0
    assert json.loads(out.read_text()) == ["-c", "--", "--flag"]


def test_resume_duplicate_key_dead_not_resurrected(tmp_path):
    (tmp_path / "w.json").write_text(
        '{"state":"dead","state":"running","consecutive_failures":0,'
        '"last_run_seconds":9999}')
    # strict read fails closed: garbage state does not prove dead, but the
    # duplicate-key flip must not be trusted as running/stable either.
    assert read_status(tmp_path, "w") is None
    assert _sup(tmp_path)._resume_consecutive() == 0
