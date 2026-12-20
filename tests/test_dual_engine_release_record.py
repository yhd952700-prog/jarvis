"""Dual-engine release record core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.release_record import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.release_record as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _record(**overrides):
    from src.upgrade.release_record import (
        PRE_RELEASE_ACCEPTANCE_12,
        RELEASE_EIGHT_PIECES,
        ReleaseRecord,
    )

    values = dict(
        version="2.0.1",
        commit="411b1aae",
        changes=["fix"],
        dependencies="locked",
        schema="2",
        api="v1",
        compatibility="ok",
        build_time="2026-12-20T00:00:00Z",
        sha256="a" * 64,
        tests="green",
        acceptance_12=dict.fromkeys(PRE_RELEASE_ACCEPTANCE_12, True),
        eight_pieces=dict.fromkeys(RELEASE_EIGHT_PIECES, True),
    )
    values.update(overrides)
    return ReleaseRecord(**values)


def test_bump_kind_judges_through_ts_core(ts_core):
    from src.upgrade.release_record import ReleaseRecordError, bump_kind

    assert bump_kind("2.0.0", "2.0.1") == "PATCH"
    assert bump_kind("2.0.1", "2.1.0") == "MINOR"
    assert bump_kind("2.1.0", "3.0.0") == "MAJOR"
    with pytest.raises(
            ReleaseRecordError,
            match=r"version must increase: 2\.0\.0 -> 2\.0\.0"):
        bump_kind("2.0.0", "2.0.0")
    with pytest.raises(
            ReleaseRecordError, match=r"PATCH step must be 2\.0\.1"):
        bump_kind("2.0.0", "2.0.2")


def test_validate_judges_through_ts_core(ts_core):
    from src.upgrade.release_record import (
        PRE_RELEASE_ACCEPTANCE_12,
        ReleaseRecordError,
    )

    _record().validate()
    with pytest.raises(
            ReleaseRecordError, match="commit must be a git hash"):
        _record(commit="XYZ").validate()
    with pytest.raises(
            ReleaseRecordError, match="sha256 must be 64"):
        _record(sha256="A" * 64).validate()
    with pytest.raises(
            ReleaseRecordError, match="field empty: schema"):
        _record(schema="  ").validate()
    acceptance = dict.fromkeys(PRE_RELEASE_ACCEPTANCE_12, True)
    acceptance[PRE_RELEASE_ACCEPTANCE_12[3]] = False
    with pytest.raises(
            ReleaseRecordError,
            match=r"acceptance incomplete \(1/12\)"):
        _record(acceptance_12=acceptance).validate()
    _record(acceptance_12={}).validate(require_acceptance=False)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.release_record as contract
    from src.upgrade.release_record import bump_kind

    class Down:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError, match="sidecar down"):
        bump_kind("2.0.0", "2.0.1")
    with pytest.raises(RuntimeError, match="sidecar down"):
        _record().validate()
