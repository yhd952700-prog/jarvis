"""R1 follow-up fix: identity registry cap / LRU (2026-11-27).

Covers: the registry stays bounded at ``_MAX_IDENTITIES``; protected
identities (human namespace, built-in ``system``, internal service) are
never evicted; eviction is least-recently-used; an evicted principal can
be re-created; when every resident identity is protected the insert
overflows the cap instead of being refused.
"""
import pytest

import src.kernels.identity as identity_module
from src.kernels.identity import IdentityManager


@pytest.fixture(autouse=True)
def isolated_identity_env(monkeypatch):
    """Pin every test to "no human registry configured" (same as test_identity.py)."""
    for name in (
        "LIUHAO_HUMAN_IDENTITIES_FILE",
        "LIUHAO_HUMAN_IDENTITIES_DB",
        "LIUHAO_HUMAN_IDENTITIES_BACKEND",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(identity_module, "_global_manager", None)


@pytest.fixture
def manager() -> IdentityManager:
    """Fresh manager per test (seeded with the two built-in identities)."""
    return IdentityManager()


def _small_cap(monkeypatch, n: int) -> None:
    monkeypatch.setattr(identity_module, "_MAX_IDENTITIES", n)


class TestRegistryCap:
    def test_cap_bounds_registry(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        # Manager starts with 2 built-ins (system + service).
        assert len(manager._identities) == 2
        for i in range(10):
            created = manager.create_identity(f"audit-{i:03d}")
            assert created is not None
        assert len(manager._identities) <= 5
        assert len(manager._principal_index) <= 5

    def test_protected_identities_never_evicted(self, manager, monkeypatch):
        _small_cap(monkeypatch, 4)
        human = manager.create_human_identity("alice")
        assert human is not None
        assert manager.get_identity_by_principal("alice") is not None
        for i in range(20):
            manager.create_identity(f"ephemeral-{i:03d}")
        # Human + both built-ins survive the churn.
        assert manager.get_identity_by_principal("alice") is not None
        assert manager.get_identity("system") is not None
        assert manager.get_identity(identity_module.INTERNAL_SERVICE_PRINCIPAL) is not None
        assert len(manager._identities) <= 4

    def test_lru_evicts_least_recently_used(self, manager, monkeypatch):
        _small_cap(monkeypatch, 5)
        manager.create_identity("agent-a")
        manager.create_identity("agent-b")
        manager.create_identity("agent-c")
        assert len(manager._identities) == 5  # 2 built-ins + a + b + c
        # Touch A so B becomes least-recently-used among evictable identities.
        assert manager.get_identity_by_principal("agent-a") is not None
        d = manager.create_identity("agent-d")
        assert d is not None
        assert len(manager._identities) <= 5
        assert manager.get_identity_by_principal("agent-b") is None
        assert manager.get_identity_by_principal("agent-a") is not None
        assert manager.get_identity_by_principal("agent-c") is not None
        assert manager.get_identity_by_principal("agent-d") is not None

    def test_evicted_principal_recreatable(self, manager, monkeypatch):
        _small_cap(monkeypatch, 3)
        first = manager.create_identity("single-use-1")
        assert first is not None
        # Fill past the cap so the first identity is evicted.
        for i in range(5):
            manager.create_identity(f"churn-{i}")
        assert manager.get_identity_by_principal("single-use-1") is None
        # Re-creating the same principal succeeds (fresh identity).
        again = manager.create_identity("single-use-1")
        assert again is not None
        assert manager.get_identity_by_principal("single-use-1") is not None
        assert again.id != first.id

    def test_overflow_when_all_protected(self, manager, monkeypatch):
        # Cap equals the two built-ins: nothing is evictable.
        _small_cap(monkeypatch, 2)
        human = manager.create_human_identity("bob")
        assert human is not None
        # The insert overflows the cap instead of being refused.
        assert len(manager._identities) == 3
        assert manager.get_identity_by_principal("bob") is not None
        assert manager.get_identity("system") is not None
        assert manager.get_identity(identity_module.INTERNAL_SERVICE_PRINCIPAL) is not None
