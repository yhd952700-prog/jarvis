"""rollback-check guards (2026-12-27): residual rollback shapes.

Probes before fix: garbage checks crashed evaluate (bare string /
container item / dict), dry_run="false" read as dry-run, container
status read as pass, garbage listen_port produced nonsense port items,
tampered rollback records rode through list/status, known-good
non-dict crashed, container installer echoed repr, empty sha256
skipped hash verification entirely, garbage port passed through.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.gateway import a3s  # noqa: E402
import src.selfupgrade.rollback as rb  # noqa: E402


def test_garbage_checks_never_crash_or_fake_pass():
    for bad in ("fail", {"status": "fail"}, [{"x": 1}, "fail"],
                [{"name": {"s": 1}, "status": {"s": 1}}],
                [{"name": "p", "status": "weird"}], [None], 42):
        out = a3s.evaluate_startup_and_rollback(checks=bad)
        assert out["ok"] is False and out["rolled_back"] is False, (bad, out)


def test_dry_run_only_true_and_failed_names_text():
    out = a3s.evaluate_startup_and_rollback(
        checks=[{"name": "port", "status": "fail"}], dry_run=True)
    assert out["dry_run"] is True and out["failed_checks"] == ["port"]
    # "false" must not read as dry-run; with restore stubbed it proceeds
    import src.gateway.a2a as a2a
    orig = a2a.restore_latest_backup
    a2a.restore_latest_backup = lambda: {"ok": True, "backup_id": "b1",
                                         "message": "done"}
    saved = []
    orig_load, orig_save = a3s.load_state, a3s.save_state
    a3s.load_state = lambda: {}
    a3s.save_state = lambda s: saved.append(s)
    try:
        out = a3s.evaluate_startup_and_rollback(
            checks=[{"name": "port", "status": "fail"}], dry_run="false")
    finally:
        a2a.restore_latest_backup = orig
        a3s.load_state, a3s.save_state = orig_load, orig_save
    assert out["rolled_back"] is True and saved


def test_listen_port_judged():
    base = [{"name": "port", "label": "x", "status": "pass", "detail": ""},
            {"name": "disk", "label": "y", "status": "pass", "detail": ""}]
    for bad in (True, "8137", 8137.9, -1, 0, 70000, None, {"p": 1}):
        out = a3s._with_real_port_check(list(base), bad)
        # garbage port: original checks untouched, no nonsense item
        assert out == base, (bad, out)


def test_records_read_clean_and_recent_judged(monkeypatch):
    monkeypatch.setattr(a3s, "load_state", lambda: {"rollback_records": [
        {"at": "2999-01-01T00:00:00+00:00", "reason": {"secret": 1},
         "failed_checks": "port", "restore_ok": "false",
         "backup_id": {"secret": 2}, "extra_secret": "x"},
        "garbage", {"at": 123}]})
    recs = a3s.list_rollback_records()
    assert len(recs) == 1
    assert "extra_secret" not in recs[0]
    assert recs[0]["restore_ok"] is False
    assert recs[0]["failed_checks"] == []
    assert "secret" not in str(recs)
    for bad in ("10", True, -5, float("nan"), None):
        assert a3s._recent_rollback_record(minutes=bad) is None


def _stub_rollback(monkeypatch):
    calls = []
    monkeypatch.setattr(rb.paths, "assert_safe_test_target",
                        lambda i, d: (Path(i), Path(d)))
    monkeypatch.setattr(rb, "stop_installed", lambda d: calls.append("stop"))
    monkeypatch.setattr(rb, "install_and_smoke",
                        lambda *a: calls.append(a) or "SMOKED")
    monkeypatch.setattr(rb, "sha256_file", lambda p: "a" * 64)
    return calls


def test_known_good_garbage_refused_neutral(tmp_path, monkeypatch):
    calls = _stub_rollback(monkeypatch)
    inst = tmp_path / "setup.exe"
    inst.write_bytes(b"x")
    for kg in ([], "x", {"installer": {"secret": 1}, "sha256": "a" * 64},
               {"installer": str(inst), "sha256": ""},
               {"installer": str(inst), "sha256": {"secret": 1}},
               {"installer": str(inst), "sha256": "xyz"},
               {"installer": "", "sha256": "a" * 64}):
        out = rb.rollback_to_known_good(tmp_path, kg, tmp_path / "i",
                                        tmp_path / "d", 8137, tmp_path / "e")
        assert out.ok is False and "secret" not in out.detail, (kg, out)
    assert calls == []


def test_known_good_port_and_happy_path(tmp_path, monkeypatch):
    calls = _stub_rollback(monkeypatch)
    inst = tmp_path / "setup.exe"
    inst.write_bytes(b"x")
    kg = {"installer": str(inst), "sha256": "A" * 64}
    for bad_port in ("8137", True, 0, -1, 70000, 8137.5, None):
        out = rb.rollback_to_known_good(tmp_path, kg, tmp_path / "i",
                                        tmp_path / "d", bad_port,
                                        tmp_path / "e")
        assert out.ok is False, bad_port
    assert calls == []
    out = rb.rollback_to_known_good(tmp_path, kg, tmp_path / "i",
                                    tmp_path / "d", 8137, tmp_path / "e")
    assert out == "SMOKED" and calls[0] == "stop"
