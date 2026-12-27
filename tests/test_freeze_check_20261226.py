"""freeze-check 20261226 guards: freeze gate shape/false-green judgement."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "jarvis_freeze_checks", ROOT / "scripts/release/freeze_checks.py")
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)


def test_import_detection_ignores_comments_strings_and_lookalikes():
    code = "# import openai\nimport openaix\nx = 'import httpx'\nimport anthropic\nfrom google import genai\n"
    found = fc._measure_imports(code)
    assert "openai" not in found
    assert "httpx" not in found
    assert "anthropic" in found
    assert "google.genai" in found


def test_measure_code_garbage_is_hard_fail_not_crash(tmp_path):
    (tmp_path / "packaging").mkdir()
    for src in ('_MEASURE_CODE = 123\n', '_MEASURE_CODE = "100% done"\n'):
        (tmp_path / "packaging/stage_payload.py").write_text(src)
        with pytest.raises(SystemExit):
            fc._load_measure_code(tmp_path, Path("packaging/stage_payload.py"))


def test_deps_payload_shape_garbage_fails_not_crashes(monkeypatch):
    monkeypatch.setattr(fc, "_load_measure_code", lambda repo, stage: "\n".join(
        f"import {m}" for m in fc.REQUIRED_MODULE_IMPORTS))
    for payload in ({"dists": [1], "unmapped": []},
                    {"dists": {}, "unmapped": [123]},
                    {"dists": {"openai": ["x"]}, "unmapped": []}):
        monkeypatch.setattr(fc, "_run_measure", lambda r, p, c, payload=payload: payload)
        assert fc.check_deps(Path("."), "python3") == 2


def test_baseline_non_dict_and_bool_count(tmp_path, monkeypatch):
    baseline = tmp_path / "b.json"
    monkeypatch.setenv(fc.BASELINE_ENV, str(baseline))
    baseline.write_text("[1, 2]")
    assert fc._load_baseline() == {}
    assert fc._valid_count(True) is None
    assert fc._valid_count("80") is None
    assert fc._valid_count(0) is None
    assert fc._valid_count(80) == 80


def _payload_tree(tmp_path, stamp):
    repo, app = tmp_path / "repo", tmp_path / "app"
    for base in (repo, app):
        (base / "ui2-workbench").mkdir(parents=True)
        (base / "ui2-workbench/index.html").write_text("x")
    (app / "frontend-contract.json").write_text(json.dumps(stamp))
    return repo, app


def test_payload_stamp_shape_garbage_fails_not_crashes(tmp_path):
    repo, app = _payload_tree(tmp_path, [1])
    assert fc.check_frontend_payload(repo, app, "1") == 2
    repo, app = _payload_tree(tmp_path / "b", {"frontend_version": 1})
    assert fc.check_frontend_payload(repo, app, "1") == 2
    pairs = [("ui2-workbench/index.html", fc._sha256_file(app / "ui2-workbench/index.html"))]
    repo, app = _payload_tree(tmp_path / "c", {
        "frontend_version": "1",
        "ui2_fingerprint": fc._set_fingerprint(pairs),
        "ui2_files": "abc"})
    assert fc.check_frontend_payload(repo, app, "1") == 2


def test_log_leak_shape_and_hits_on_clean_exit(monkeypatch):
    class R:
        def __init__(self, rc, out):
            self.returncode, self.stdout, self.stderr = rc, out, ""
    for rc, out in ((0, '{"files": [], "total_plaintext_hits": 5}'),
                    (0, '[1]'),
                    (1, '{"files": [123], "total_plaintext_hits": 1}'),
                    (0, '{"files": "abc"}')):
        monkeypatch.setattr(fc.subprocess, "run", lambda *a, **k: R(rc, out))
        assert fc.check_log_leak(ROOT) == 2


def test_session_freeze_idempotent_and_closed_immutable():
    from types import SimpleNamespace
    from src.automation.sessions import AutomationSession, AutomationSessionRegistry
    sess = AutomationSession(
        principal="alice", principal_kind="bot", backend=object(),
        guard=SimpleNamespace(tripped=False, consecutive_failures=0),
        broker=object(), audit=object(),
        estop=SimpleNamespace(active=False))
    reg = AutomationSessionRegistry()
    reg._sessions[sess.session_id] = sess
    assert reg.freeze_all("emergency_stop") == 1
    assert reg.freeze_all("emergency_stop") == 0
    sess.close("done")
    reason = sess.freeze_reason
    assert sess.freeze("late") is False
    assert sess.freeze_reason == reason
