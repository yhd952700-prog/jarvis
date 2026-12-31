"""RMW sweep 2: registered residuals must not lose updates cross-process.

Same proof shape as sweep 1: hold the store's ``<path>.lock`` externally
(another process inside its write transaction); the mutator must wait,
then apply on top of the other writer's change.
"""
from __future__ import annotations

import json
import threading
from types import SimpleNamespace

from src.common.atomic_write import exclusive_file_lock


def _run_blocked(fn, lock_path, during=None, wait=0.6):
    done = threading.Event()
    box = {}

    def target():
        try:
            box["result"] = fn()
        except BaseException as exc:  # noqa: BLE001 - surfaced below
            box["error"] = exc
        finally:
            done.set()

    with exclusive_file_lock(lock_path, description="test holder"):
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        assert not done.wait(wait), "mutator did not wait for cross-process lock"
        if during is not None:
            during()
    thread.join(timeout=20)
    assert done.is_set()
    if "error" in box:
        raise box["error"]
    return box.get("result")


def test_voice_settings_save_waits_for_lock(tmp_path, monkeypatch):
    from src.voice import settings

    path = tmp_path / "voice" / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    monkeypatch.setattr(settings, "validate_voice_settings",
                        lambda **kw: None)
    monkeypatch.setattr(
        settings, "load_voice_settings",
        lambda client=None: json.loads(path.read_text(encoding="utf-8")))
    _run_blocked(
        lambda: settings.save_voice_settings(min_silence_duration_ms=600),
        f"{path}.lock")
    assert json.loads(path.read_text(encoding="utf-8"))[
        "min_silence_duration_ms"] == 600


def test_remote_mode_persist_waits_for_lock(tmp_path, monkeypatch):
    from src.gateway import remote_access

    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    path = tmp_path / remote_access.REMOTE_MODE_FILENAME
    _run_blocked(lambda: remote_access.persist_remote_mode("tailscale"),
                 f"{path}.lock")
    assert json.loads(path.read_text(encoding="utf-8"))["mode"] == "tailscale"


def test_dated_archive_record_run_waits_and_appends(tmp_path):
    from src.tasks.dated_archive import DatedArchive

    archive = DatedArchive(root=tmp_path)
    archive.record_run({"n": 1})

    def other_writer():
        with (tmp_path / "runs.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"n": 2}) + "\n")

    _run_blocked(lambda: archive.record_run({"n": 3}),
                 f"{tmp_path / 'runs.jsonl'}.lock", during=other_writer)
    assert archive.list_runs() == [{"n": 1}, {"n": 2}, {"n": 3}]


def test_retention_rewrite_waits_and_keeps_appended_run(tmp_path):
    from src.data_retention import prune_briefs

    runs = tmp_path / "runs.jsonl"
    runs.write_text(
        json.dumps({"date": "2020-01-01", "n": 1}) + "\n"
        + json.dumps({"date": "2999-01-01", "n": 2}) + "\n",
        encoding="utf-8")

    def other_writer():
        with runs.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"date": "2999-01-02", "n": 3}) + "\n")

    result = _run_blocked(
        lambda: prune_briefs(tmp_path, "2026-01-01"),
        f"{runs}.lock", during=other_writer)
    assert result["runs"] == 1
    kept = [json.loads(line) for line in
            runs.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert [row["n"] for row in kept] == [2, 3]


def test_selfupgrade_journal_chain_waits_and_links_prev(tmp_path):
    from src.selfupgrade.state import StateStore

    store = StateStore(tmp_path)
    store.journal({"event": "first"})

    def other_writer():
        with store.journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"event": "other", "line_sha256": "a" * 64}) + "\n")

    _run_blocked(lambda: store.journal({"event": "second"}),
                 f"{store.journal_path}.lock", during=other_writer)
    lines = [json.loads(line) for line in
             store.journal_path.read_text(encoding="utf-8").splitlines()]
    assert lines[-1]["event"] == "second"
    assert lines[-1]["prev"] == "a" * 64


def test_selfupgrade_failure_counts_on_fresh_disk_state(tmp_path, monkeypatch):
    from src.selfupgrade import state as state_mod

    def fake_judge(method, params):
        if method == "failure":
            return {"consecutive_failures":
                    int(params["consecutive_failures"]["value"]) + 1,
                    "state": "IDLE", "event": "failure"}
        raise AssertionError(method)

    monkeypatch.setattr(state_mod, "_judge", fake_judge)
    store_a = state_mod.StateStore(tmp_path)
    store_b = state_mod.StateStore(tmp_path)
    snap_a = store_a.load()
    snap_b = store_b.load()
    store_b.failure(snap_b, "b failed")
    # snap_a is stale (failures=0); its failure must count on top of b's.
    store_a.failure(snap_a, "a failed")
    assert snap_a.consecutive_failures == 2
    disk = json.loads(store_a.state_path.read_text(encoding="utf-8"))
    assert disk["consecutive_failures"] == 2
    assert [h["detail"] for h in disk["history"]] == ["b failed", "a failed"]


def test_trial_promotion_request_waits_and_keeps_other_fields(tmp_path):
    from src.ai.trial_zone import TrialZone

    gate = SimpleNamespace(workflow=SimpleNamespace(
        submit=lambda **kw: SimpleNamespace(id="appr-1")))
    zone = TrialZone(root=tmp_path, formal_store=object(), gate=gate)
    run_dir = zone.run_dir("bot", "trial-1")
    run_dir.mkdir(parents=True)
    report_path = run_dir / "report.json"
    report_path.write_text(json.dumps({
        "run_id": "trial-1", "bot": "bot", "status": "completed",
        "promotion_status": "none"}), encoding="utf-8")

    def other_writer():
        data = json.loads(report_path.read_text(encoding="utf-8"))
        data["note"] = "other writer"
        report_path.write_text(json.dumps(data), encoding="utf-8")

    result = _run_blocked(
        lambda: zone.request_promotion("bot", "trial-1"),
        f"{report_path}.lock", during=other_writer)
    assert result["ok"] is True
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["promotion_status"] == "pending"
    assert saved["note"] == "other writer"


def test_app_env_migrate_waits_and_keeps_other_line(tmp_path, monkeypatch):
    from src.security import app_env_secrets

    path = tmp_path / "app.env"
    path.write_text("SECRET_KEY=plain-secret\nOTHER=old\n", encoding="utf-8")
    monkeypatch.setattr(app_env_secrets.os, "name", "nt")
    monkeypatch.setattr(
        app_env_secrets, "wrap_machine_bound",
        lambda data, purpose=None: b"JARVIS-DPAPI-1:wrapped")

    def other_writer():
        text = path.read_text(encoding="utf-8").replace(
            "OTHER=old", "OTHER=new")
        path.write_text(text, encoding="utf-8", newline="")

    result = _run_blocked(
        lambda: app_env_secrets._migrate_plain_line(
            path, "SECRET_KEY", "plain-secret"),
        f"{path}.lock", during=other_writer)
    assert result is True
    text = path.read_text(encoding="utf-8")
    assert "SECRET_KEY=JARVIS-DPAPI-1:wrapped" in text
    assert "OTHER=new" in text
