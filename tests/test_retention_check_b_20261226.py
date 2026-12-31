"""Retention-check-b guards: anchor witness, claim sweeper, dated archive.

Probes: garbage append poisoned the anchor file corrupt-forever and
extra secret fields rode into it; NaN/inf ts and empty/giant hashes
read as valid witness; assess crashed on container floor and a
raising hash callback; sweeper env horizons of 1e308 made every
purge round fail in the store (retention silently never ran) and
batch/rounds were unbounded; dated-archive date traversal wrote and
read outside the archive root, container dates became repr filenames.
"""
from __future__ import annotations

import json
import os

import pytest

from src.kernels.audit import retention_anchor as ra
from src.permission_center import claim_sweeper as cs
from src.tasks.dated_archive import DatedArchive

GOOD = {"kind": "prune", "pruned_through_seq": 2,
        "pruned_through_hash": "h2", "pruned_through_link_hash": None,
        "tail_seq": 5, "tail_hash": "t5", "ts": 10.0}


def test_anchor_append_garbage_rejected_not_poisoned(tmp_path):
    db = str(tmp_path / "a.db")
    for bad in ({**GOOD, "pruned_through_seq": True},
                {**GOOD, "pruned_through_seq": -1},
                {**GOOD, "pruned_through_seq": 9},
                {**GOOD, "ts": float("nan")},
                {**GOOD, "tail_hash": ""},
                {**GOOD, "tail_hash": "x" * 9999},
                {**GOOD, "api_key": "SECRET"},
                {**GOOD, "kind": {"token": "SECRET"}},
                {"kind": "prune"}, ["x"], "x"):
        with pytest.raises(ValueError):
            ra.append_anchor(db, bad)
    assert not os.path.exists(ra.anchor_path_for(db))
    assert ra.append_anchor(db, dict(GOOD))["tail_seq"] == 5
    assert ra.read_anchors(ra.anchor_path_for(db))[0]["kind"] == "prune"
    with pytest.raises(ValueError):
        ra.anchor_path_for({"db": 1})


def test_anchor_read_garbage_corrupt_without_echo(tmp_path):
    db = str(tmp_path / "a.db")
    path = ra.anchor_path_for(db)
    for record in ({**GOOD, "ts": float("nan")},
                   {**GOOD, "pruned_through_hash": ""},
                   {**GOOD, "tail_hash": "a\r\nb"},
                   {**GOOD, "api_key": "SECRET"},
                   {**GOOD, "kind": {"token": "SECRET"}}):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
        with pytest.raises(ra.AnchorCorruptError) as exc:
            ra.read_anchors(path)
        assert "SECRET" not in str(exc.value)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('{"kind":"prune","pruned_through_seq":1,'
                 '"pruned_through_hash":null,'
                 '"pruned_through_link_hash":null,"tail_seq":2,'
                 '"tail_hash":null,"ts":1e999}\n')
    with pytest.raises(ra.AnchorCorruptError):
        ra.read_anchors(path)


def test_assess_garbage_never_crashes_or_rides(tmp_path):
    db = str(tmp_path / "a.db")
    ra.append_anchor(db, dict(GOOD))
    for kwargs in ({"floor_seq": {"x": 1}}, {"floor_seq": True},
                   {"floor_seq": -1}, {"tail_seq": "5"},
                   {"floor_hash": {"x": 1}}, {"tail_hash": ""}):
        base = {"floor_seq": 2, "floor_hash": "h2",
                "tail_seq": 5, "tail_hash": "t5"}
        base.update(kwargs)
        out = ra.assess_anchor(db, **base)
        assert out["status"] in ("corrupt", "mismatch")
        assert "{'x'" not in json.dumps(out, default=str)
    out = ra.assess_anchor(
        db, floor_seq=2, floor_hash="h2", tail_seq=5, tail_hash="t5",
        hash_at_seq=lambda seq: (_ for _ in ()).throw(
            RuntimeError("boom SECRET")))
    assert out["status"] in ("corrupt", "mismatch")
    assert "SECRET" not in json.dumps(out)
    out = ra.assess_anchor(
        db, floor_seq=2, floor_hash="h2", tail_seq=5, tail_hash="t5",
        hash_at_seq=lambda seq: {"x": 1})
    assert out["status"] in ("corrupt", "mismatch")


def test_guarded_judges_before_append(tmp_path):
    db = str(tmp_path / "a.db")
    assert ra.append_anchor_guarded(db, dict(GOOD)) == "appended"
    assert ra.append_anchor_guarded(db, dict(GOOD)) == "duplicate"
    for bad in ({"kind": "other", "tail_seq": 5},
                {**GOOD, "pruned_through_seq": 2.9},
                {**GOOD, "tail_seq": True}):
        with pytest.raises(ValueError):
            ra.append_anchor_guarded(db, bad)
    assert len(ra.read_anchors(ra.anchor_path_for(db))) == 1


def test_sweeper_env_and_batch_bounded(monkeypatch):
    monkeypatch.setenv(cs.ENV_RETENTION_DAYS, "1e308")
    monkeypatch.setenv(cs.ENV_AUDIT_RETENTION_DAYS, "1e308")
    monkeypatch.setenv(cs.ENV_RETENTION_MAX_ROWS, "9" * 100)
    monkeypatch.setenv(cs.ENV_AUDIT_RETENTION_MAX_ROWS, "9" * 100)
    assert cs.retention_days() <= 36500
    assert cs.audit_retention_days() <= 36500
    assert cs.retention_max_rows() <= 10_000_000
    assert cs.audit_retention_max_rows() <= 10_000_000
    sweeper = cs.ClaimSweeper(object(), batch_limit={"x": 1},
                              max_rounds=10 ** 18)
    assert 1 <= sweeper._batch_limit <= 10000
    assert 1 <= sweeper._max_rounds <= 1000
    assert cs.ClaimSweeper(object(), batch_limit=True)._batch_limit >= 1
    assert cs.ClaimSweeper(object(), batch_limit=2.9)._batch_limit == 200


def test_sweep_garbage_rows_not_char_counted(monkeypatch):
    monkeypatch.setenv(cs.ENV_RETENTION, "on")
    monkeypatch.setenv(cs.ENV_AUDIT_RETENTION, "on")

    class Svc:
        class store:
            @staticmethod
            def count_expired_finalized():
                return {"n": 1}

        def reconcile_expired_claims(self, limit):
            return []

        def purge_terminal_claims(self, **kw):
            return "xy"

        def purge_audit_events(self, **kw):
            return {"purged": "zzz", "over_cap": {"x": 1}}

    out = cs.ClaimSweeper(Svc(), batch_limit=2, max_rounds=2).sweep_once()
    assert out["released"] == 0 and out["purged"] == 0
    Svc.reconcile_expired_claims = lambda self, limit: "abc"
    with pytest.raises(TypeError):
        cs.ClaimSweeper(Svc(), batch_limit=2,
                        max_rounds=2).sweep_once()
    assert out["audit_purged"] == 0 and out["finalized_expired"] == 0
    assert out["purge_error"] and out["audit_purge_error"]


def test_dated_archive_no_traversal_or_repr(tmp_path):
    archive = DatedArchive(root=tmp_path / "arch")
    for bad_date in ("../escape", "..\\escape", {"d": 1}, "", ".hidden",
                     "2026/01/01"):
        with pytest.raises(ValueError):
            archive.save(bad_date, "PWNED")
        with pytest.raises(ValueError):
            archive.load(bad_date)
    assert not (tmp_path / "escape.md").exists()
    with pytest.raises(ValueError):
        archive.save("2026-01-01", {"t": 1})
    with pytest.raises(ValueError):
        archive.record_run("hello")
    with pytest.raises(ValueError):
        archive.record_run({"x": object()})
    path = archive.save("2026-01-01", "report")
    assert archive.load("2026-01-01") == "report"
    assert path.parent == tmp_path / "arch"
    archive.record_run({"ok": True})
    assert archive.list_runs() == [{"ok": True}]
