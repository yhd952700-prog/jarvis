"""Kernels registry lookup judgement sole authority
is the TS core (dual280 A): get_entry/_read_private
judge through
sidecar/src/kernels-registry-lookup-judgement.ts
via the resident test transport injected in
conftest; only typed facts cross IPC (kernel name /
entry / private value never cross) and a core
outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.kernels_registry_lookup_judgement as contract
from src.kernels import _registry as registry


def test_get_entry_found_and_missing():
    entry = registry.get_entry("audit")
    assert entry is not None
    assert entry.name == "audit"
    assert registry.get_entry("nope") is None
    assert registry.get_entry("") is None


def test_get_entry_unhashable_reads_missing():
    # kernel-check 20261226: container name reads missing
    # fail-closed (kernel_value), never crashes the lookup.
    assert registry.get_entry(["audit"]) is None  # type: ignore[arg-type]


def test_read_private_present_and_absent():
    class _Mod:
        _global_x = object()

    assert registry._read_private(_Mod, "_global_x") is _Mod._global_x
    assert registry._read_private(_Mod, "_missing") is None

    class _None:
        _global_x = None

    assert registry._read_private(_None, "_global_x") is None


def test_space_claim_refused():
    with pytest.raises(
            contract.KernelsRegistryLookupRefusalError):
        contract.judge(
            "get_entry", contract.GLOBAL_SPACE,
            {"present": True, "space_id": "other"})


def test_bad_facts_refused():
    with pytest.raises(
            contract.KernelsRegistryLookupRefusalError):
        contract.judge(
            "get_entry", contract.GLOBAL_SPACE,
            {"present": "yes"})


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.KernelsRegistryLookupContractError(
            "down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(
            contract.KernelsRegistryLookupContractError):
        registry.get_entry("audit")
    with pytest.raises(
            contract.KernelsRegistryLookupContractError):
        registry._read_private(object(), "_x")
