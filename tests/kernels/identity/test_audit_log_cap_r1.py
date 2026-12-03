"""R1 follow-up fix: identity audit log cap / ring buffer (2026-11-27).

Covers: ``_audit_log`` stays bounded at ``_MAX_AUDIT_LOG``; the newest
entries are retained (ring buffer); all four append sites (``_audit``,
grant allowed/denied, revoke) go through the cap; ``audit_trail`` and
``stats`` keep working on the retained window; the default cap is 4096
(~6.8x the 600-entry audit-verify window, ~4.8MB bound).
"""
import sys

import pytest

import src.kernels.identity as identity_module
from src.kernels.identity import IdentityManager, IdentityScope


@pytest.fixture(autouse=True)
def isolated_identity_env(monkeypatch):
    """Pin every test to "no human registry configured" (same as test_identity.py)."""
    for name in (
        "JARVIS_HUMAN_IDENTITIES_FILE",
        "JARVIS_HUMAN_IDENTITIES_DB",
        "JARVIS_HUMAN_IDENTITIES_BACKEND",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(identity_module, "_global_manager", None)


@pytest.fixture
def manager() -> IdentityManager:
    """Fresh manager per test (seeded with the two built-in identities)."""
    return IdentityManager()


def _small_cap(monkeypatch, n: int) -> None:
    monkeypatch.setattr(identity_module, "_MAX_AUDIT_LOG", n)


def _shallow_bytes(obj) -> int:
    """Shallow size: object + __dict__ + one level of values (fix ② method)."""
    total = sys.getsizeof(obj)
    d = getattr(obj, "__dict__", None)
    if d is None:
        return total
    total += sys.getsizeof(d)
    for k, v in d.items():
        total += sys.getsizeof(k) + sys.getsizeof(v)
    return total


class TestAuditLogCap:
    def test_cap_bounds_audit_log(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        assert len(manager._audit_log) == 0
        for i in range(10):
            created = manager.create_identity(f"audit-{i:03d}")
            assert created is not None
        assert len(manager._audit_log) <= 5

    def test_newest_entries_retained(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        created_ids = []
        for i in range(10):
            created = manager.create_identity(f"audit-{i:03d}")
            created_ids.append(created.id)
        retained = {e.identity_id for e in manager._audit_log}
        assert retained == set(created_ids[5:])
        assert not (set(created_ids[:5]) & retained)

    def test_grant_revoke_paths_bounded(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        ident = manager.create_identity("audit-worker")
        assert ident is not None
        for i in range(10):
            assert manager.grant_permission(ident.id, f"perm-{i}")
        assert len(manager._audit_log) <= 5
        for i in range(3):
            assert manager.revoke_permission(ident.id, f"perm-{i}")
        assert len(manager._audit_log) <= 5

    def test_grant_denied_path_bounded(self, manager, monkeypatch):
        # Scope above the identity's scope is denied -- and still audited
        # (and still capped).
        _small_cap(monkeypatch, 5)
        ident = manager.create_identity("audit-worker", scope=IdentityScope.L0)
        assert ident is not None
        for i in range(10):
            assert not manager.grant_permission(
                ident.id, f"perm-{i}", scope=IdentityScope.L1
            )
        assert len(manager._audit_log) <= 5
        assert all(e.result == "denied" for e in manager._audit_log)

    def test_audit_trail_reads_retained_window(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        created_ids = []
        for i in range(10):
            created = manager.create_identity(f"audit-{i:03d}")
            created_ids.append(created.id)
        trail = manager.audit_trail("")
        assert len(trail) <= 5
        assert {e.identity_id for e in trail} == set(created_ids[5:])
        # Filtering by identity still works inside the window.
        assert {e.identity_id for e in manager.audit_trail(created_ids[-1])} == {
            created_ids[-1]
        }

    def test_stats_reports_retained_count(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        for i in range(10):
            manager.create_identity(f"audit-{i:03d}")
        assert manager.stats()["total_audit_entries"] == len(manager._audit_log) <= 5

    def test_default_cap_value(self, manager, monkeypatch):
        # 4096: ~6.8x the 600-entry audit-verify window, and the bound stays
        # small -- measure the live per-entry size rather than hard-coding it.
        assert identity_module._MAX_AUDIT_LOG == 4096
        assert identity_module._MAX_AUDIT_LOG >= 6 * 600
        for i in range(50):
            manager.create_identity(f"audit-{i:03d}")
        sample = manager._audit_log[:50]
        mean = sum(_shallow_bytes(e) for e in sample) / len(sample)
        assert identity_module._MAX_AUDIT_LOG * mean < 6 * 1024 * 1024
