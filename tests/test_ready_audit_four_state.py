"""Audit ready four-state wiring (shard B): store evidence + backup in /v1/ready.

Existing ready semantics (unchanged): overall ``ready|degraded`` (200|503),
per-check ``healthy|degraded|unhealthy`` + ``blocks_readiness``.  This file
pins the audit check's four-state ``state`` on top of that single system:

``ready``         store available, no evidence gap, backup ok/disabled/
                  pending/not-yet-merged, writes healthy.  Coverage
                  ``unverified``/``pending`` stay non-gating (prior ruling).
``degraded``      transient write failure still retrying (io_error/db_locked
                  with a write in flight or a single failure), or backup
                  failing/stale/unknown.  Blocking (503), never fake-green,
                  but not reported as dead.
``unavailable``   store unreachable / store evidence unavailable / write path
                  persistently failing.  ``unhealthy``, blocking.
``evidence_gap``  segmented chain (post-quarantine segment continuation or
                  restored backup with an anchored gap) or broken coverage.
                  Blocking even when the retained suffix verifies.

Backup status is read tolerantly from ``audit_stats()["backup"]``: shard A
(periodic backup producer) may not be merged yet, so absence is the honest
``not_available`` (visible, non-blocking), while a present-but-malformed
backup dict fails closed as ``unknown``/degraded.
"""

from __future__ import annotations

import json
import time

import pytest

import src.kernels.audit as audit_mod
from src.gateway.health import _readiness_payload_sync


class _Resp:
    def __init__(self, status_code):
        self.status_code = status_code

VERIFIED = {
    "tail_seq": 100,
    "coverage_ratio": 1.0,
    "uncovered_events": 0,
    "covered_through": 100,
    "checkpoint_count": 1,
    "newest_verified_at": 1700000000.0,
    "rooted_at_genesis": True,
    "rooted_at_retention_floor": True,
    "retention_floor_seq": 0,
}

BROKEN = dict(
    VERIFIED,
    coverage_ratio=0.5,
    uncovered_events=50,
    covered_through=50,
    rooted_at_genesis=False,
    rooted_at_retention_floor=False,
)


# Drive _readiness_payload_sync directly: readiness_probe wraps it in a
# 2s probe-pool timeout that flakes under host load unrelated to audit
# semantics (the wrapper itself is covered by the consistency suite).


@pytest.fixture(autouse=True)
def _pin_checkpointer_ready(monkeypatch):
    import src.reliability.checkpointer as cp_mod

    monkeypatch.setattr(
        cp_mod,
        "get_checkpointer_status",
        lambda: {
            "available": True,
            "last_status": "ok",
            "status_counts": {"ok": 1},
            "ticks": 1,
            "last_error": None,
        },
    )


@pytest.fixture(autouse=True)
def _pin_write_health(monkeypatch):
    monkeypatch.setattr(
        audit_mod,
        "get_audit_write_health",
        lambda: {
            "attempted": 3,
            "failed": 0,
            "failing": False,
            "failure_streak": 0,
            "last_failure_kind": None,
            "inflight": 0,
        },
    )


async def _probe(monkeypatch, stats, coverage=None):
    monkeypatch.setattr(audit_mod, "audit_stats", lambda: dict(stats))
    monkeypatch.setattr(
        audit_mod,
        "audit_verification_coverage",
        lambda: dict(coverage or VERIFIED),
    )
    body, code = _readiness_payload_sync("test-trace")
    return _Resp(code), body


def _audit_blocking(body):
    """Audit check participates in the 503 gate (existing derivation).

    Overall status also depends on unrelated checks that are degraded in a
    bare --noconftest process, so pin the audit check's own contribution.
    """
    audit = body["checks"]["audit_store"]
    return audit.get("status") != "healthy" and audit.get(
        "blocks_readiness", True
    )


def _stats(**over):
    base = {"total_events": 100, "failures": 0, "evidence_status": "available"}
    base.update(over)
    return base


def _backup(**over):
    now = time.time()
    base = {
        "enabled": True,
        "backup_path": "/secret/dir/audit.db.backup",
        "ok": True,
        "last_backup_at": now - 60,
        "last_backup_seq": 100,
        "last_backup_hash": "abc123",
        "last_attempt_at": now - 60,
        "last_error": None,
        "consecutive_failures": 0,
        "next_attempt_at": now + 840,
        "interval_sec": 900,
        "keep": 3,
        "max_age_days": 30,
        "generations": 2,
    }
    base.update(over)
    return base


class TestEvidenceGap:
    async def test_segmented_gap_unknown_is_evidence_gap_not_fake_green(
        self, monkeypatch
    ):
        resp, body = await _probe(
            monkeypatch,
            _stats(
                evidence_status="segmented",
                segment={
                    "gap_unknown": True,
                    "quarantine_dir": "/secret/quarantine-1",
                    "restored_from": None,
                },
                quarantine_dir="/secret/quarantine-1",
            ),
        )
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "evidence_gap"
        assert audit["store_evidence_status"] == "segmented"
        assert audit["availability"] == "available"
        assert audit["status"] == "degraded"
        assert audit["segment"]["gap_unknown"] is True
        assert _audit_blocking(body)
        assert resp.status_code == 503
        assert any("segment" in e.lower() for e in body.get("errors", []))
        # Unauthenticated probe: no filesystem paths leak.
        assert "/secret/" not in json.dumps(body)

    async def test_segmented_restored_backup_still_evidence_gap(self, monkeypatch):
        resp, body = await _probe(
            monkeypatch,
            _stats(
                evidence_status="segmented",
                segment={"gap_unknown": False, "restored_from": "/secret/bak"},
            ),
        )
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "evidence_gap"
        assert audit["segment"]["restored_from_backup"] is True
        assert _audit_blocking(body)
        assert resp.status_code == 503

    async def test_broken_coverage_is_evidence_gap(self, monkeypatch):
        resp, body = await _probe(monkeypatch, _stats(), coverage=BROKEN)
        audit = body["checks"]["audit_store"]
        assert audit["evidence_status"] == "broken"
        assert audit["state"] == "evidence_gap"
        assert audit["status"] == "degraded"
        assert _audit_blocking(body)
        assert resp.status_code == 503


class TestUnavailable:
    async def test_store_evidence_unavailable(self, monkeypatch):
        resp, body = await _probe(
            monkeypatch,
            _stats(
                evidence_status="unavailable",
                unavailable_reason="reopen failed: disk gone",
            ),
        )
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "unavailable"
        assert audit["availability"] == "unavailable"
        assert audit["status"] == "unhealthy"
        assert _audit_blocking(body)
        assert resp.status_code == 503

    async def test_store_exception_is_unavailable_state(self, monkeypatch):
        def _raise():
            raise RuntimeError("audit store unreachable")

        monkeypatch.setattr(audit_mod, "audit_stats", _raise)
        body, code = _readiness_payload_sync("test-trace")
        resp = _Resp(code)
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "unavailable"
        assert audit["status"] == "unhealthy"
        assert _audit_blocking(body)
        assert resp.status_code == 503

    async def test_unknown_store_evidence_value_fails_closed(self, monkeypatch):
        resp, body = await _probe(
            monkeypatch, _stats(evidence_status="something_new")
        )
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "degraded"
        assert audit["status"] == "degraded"
        assert _audit_blocking(body)
        assert resp.status_code == 503


class TestBackup:
    async def test_backup_ok_ready_and_sanitized(self, monkeypatch):
        resp, body = await _probe(monkeypatch, _stats(backup=_backup()))
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "ready"
        assert audit["status"] == "healthy"
        assert audit["backup"]["state"] == "ok"
        assert audit["backup"]["last_backup_seq"] == 100
        assert audit["backup"]["generations"] == 2
        assert not _audit_blocking(body)
        assert "/secret/" not in json.dumps(body)
        assert "abc123" not in json.dumps(body)

    async def test_backup_absent_pre_merge_is_visible_not_blocking(
        self, monkeypatch
    ):
        resp, body = await _probe(monkeypatch, _stats())
        audit = body["checks"]["audit_store"]
        assert audit["backup"]["state"] == "not_available"
        assert audit["state"] == "ready"
        assert not _audit_blocking(body)

    async def test_backup_disabled_visible_not_blocking(self, monkeypatch):
        resp, body = await _probe(
            monkeypatch, _stats(backup=_backup(enabled=False, ok=False))
        )
        audit = body["checks"]["audit_store"]
        assert audit["backup"]["state"] == "disabled"
        assert audit["state"] == "ready"
        assert not _audit_blocking(body)

    async def test_backup_pending_first_tick_visible_not_blocking(
        self, monkeypatch
    ):
        resp, body = await _probe(
            monkeypatch,
            _stats(
                backup=_backup(
                    ok=False,
                    last_backup_at=None,
                    last_backup_seq=None,
                    last_attempt_at=None,
                    generations=0,
                )
            ),
        )
        audit = body["checks"]["audit_store"]
        assert audit["backup"]["state"] == "pending"
        assert audit["state"] == "ready"
        assert not _audit_blocking(body)

    async def test_backup_failing_degrades_and_blocks(self, monkeypatch):
        resp, body = await _probe(
            monkeypatch,
            _stats(
                backup=_backup(
                    ok=False,
                    last_error="IOERR_WRITE 778",
                    consecutive_failures=3,
                )
            ),
        )
        audit = body["checks"]["audit_store"]
        assert audit["backup"]["state"] == "failing"
        assert audit["backup"]["consecutive_failures"] == 3
        assert audit["state"] == "degraded"
        assert audit["status"] == "degraded"
        assert _audit_blocking(body)
        assert resp.status_code == 503
        assert any("backup" in e.lower() for e in body.get("errors", []))

    async def test_backup_stale_degrades_and_blocks(self, monkeypatch):
        resp, body = await _probe(
            monkeypatch,
            _stats(backup=_backup(last_backup_at=time.time() - 100000)),
        )
        audit = body["checks"]["audit_store"]
        assert audit["backup"]["state"] == "stale"
        assert audit["state"] == "degraded"
        assert _audit_blocking(body)
        assert resp.status_code == 503

    async def test_backup_malformed_fails_closed(self, monkeypatch):
        resp, body = await _probe(monkeypatch, _stats(backup="yes"))
        audit = body["checks"]["audit_store"]
        assert audit["backup"]["state"] == "unknown"
        assert audit["state"] == "degraded"
        assert _audit_blocking(body)
        assert resp.status_code == 503


class TestTransientWriteFailure:
    async def test_ioerr_retrying_is_degraded_not_dead(self, monkeypatch):
        monkeypatch.setattr(
            audit_mod,
            "get_audit_write_health",
            lambda: {
                "attempted": 5,
                "failed": 1,
                "failing": True,
                "failure_streak": 1,
                "last_failure_kind": "io_error",
                "inflight": 1,
            },
        )
        resp, body = await _probe(monkeypatch, _stats(backup=_backup()))
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "degraded"
        assert audit["status"] == "degraded"
        assert audit["write_retrying"] is True
        assert audit["availability"] == "available"
        assert _audit_blocking(body)
        assert resp.status_code == 503
        assert audit.get("display_status") != "审计记录已中断"

    async def test_persistent_write_failure_is_unavailable(self, monkeypatch):
        monkeypatch.setattr(
            audit_mod,
            "get_audit_write_health",
            lambda: {
                "attempted": 20,
                "failed": 10,
                "failing": True,
                "failure_streak": 10,
                "last_failure_kind": "io_error",
                "inflight": 0,
            },
        )
        resp, body = await _probe(monkeypatch, _stats(backup=_backup()))
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "unavailable"
        assert audit["status"] == "unhealthy"
        assert audit["write_retrying"] is False
        assert _audit_blocking(body)
        assert resp.status_code == 503


class TestPriority:
    async def test_segmented_plus_backup_failing_keeps_both_visible(
        self, monkeypatch
    ):
        resp, body = await _probe(
            monkeypatch,
            _stats(
                evidence_status="segmented",
                segment={"gap_unknown": True},
                backup=_backup(
                    ok=False, last_error="boom", consecutive_failures=2
                ),
            ),
        )
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "evidence_gap"
        assert audit["backup"]["state"] == "failing"
        assert _audit_blocking(body)
        assert resp.status_code == 503

    async def test_all_good_is_ready_state(self, monkeypatch):
        resp, body = await _probe(monkeypatch, _stats(backup=_backup()))
        audit = body["checks"]["audit_store"]
        assert audit["state"] == "ready"
        assert audit["store_evidence_status"] == "available"
        assert audit["evidence_status"] == "verified"
        assert not _audit_blocking(body)


class TestCoverageNonGatingPreserved:
    """Prior ruling unchanged: unverified/pending coverage do not gate."""

    async def test_unverified_coverage_stays_ready_state(self, monkeypatch):
        cov = dict(
            VERIFIED,
            coverage_ratio=0.0,
            uncovered_events=100,
            covered_through=0,
            checkpoint_count=0,
            rooted_at_genesis=False,
            rooted_at_retention_floor=False,
        )
        _resp, body = await _probe(monkeypatch, _stats(backup=_backup()), cov)
        audit = body["checks"]["audit_store"]
        assert audit["evidence_status"] == "unverified"
        assert audit["state"] == "ready"
        assert not _audit_blocking(body)

    async def test_pending_tail_lag_stays_ready_state(self, monkeypatch):
        cov = dict(
            VERIFIED,
            tail_seq=104,
            uncovered_events=4,
            uncovered_ranges=[(101, 104)],
            rooted_at_genesis=False,
            rooted_at_retention_floor=False,
        )
        _resp, body = await _probe(monkeypatch, _stats(backup=_backup()), cov)
        audit = body["checks"]["audit_store"]
        assert audit["evidence_status"] == "pending"
        assert audit["state"] == "ready"
        assert not _audit_blocking(body)
