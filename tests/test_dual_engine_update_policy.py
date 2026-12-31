"""Dual-engine update policy core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.update_policy import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.update_policy as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_policy_judges_through_ts_core(ts_core, monkeypatch):
    from src.upgrade.autoupdate import (
        allow_unsigned_from_env,
        normalize_policy,
        policy_from_env,
    )

    assert normalize_policy(None) == "notify"
    assert normalize_policy("  ") == "notify"
    assert normalize_policy(" AUTO ") == "auto"
    with pytest.raises(ValueError, match="自动更新策略无效：'beta'"):
        normalize_policy("beta")
    monkeypatch.setenv("JARVIS_UPGRADE_AUTO", "off")
    assert policy_from_env() == "off"
    monkeypatch.setenv("JARVIS_UPGRADE_ALLOW_UNSIGNED", "yes")
    assert allow_unsigned_from_env() is True
    monkeypatch.setenv("JARVIS_UPGRADE_ALLOW_UNSIGNED", "enabled")
    assert allow_unsigned_from_env() is False


def test_run_auto_update_decides_through_ts_core(ts_core):
    from src.upgrade.autoupdate import run_auto_update
    from src.upgrade.models import CheckResult, CheckStatus, ReleaseInfo

    class Manager:
        class config:
            channel = "stable"

        def check(self, trigger=""):
            return CheckResult(
                status=CheckStatus.UPDATE_AVAILABLE, message="有新版",
                current_version="2.0.0",
                release=ReleaseInfo(
                    version="2.1.0", artifact="a.zip", sha256="0" * 64))

    result = run_auto_update(Manager(), policy="notify")
    assert result["action"] == "notify"
    result = run_auto_update(Manager(), policy="off")
    assert result["stages"] == [{"stage": "check", "status": "skipped_off"}]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.update_policy as contract
    from src.upgrade.autoupdate import normalize_policy

    class Down:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError, match="sidecar down"):
        normalize_policy("auto")


def test_space_envelope_guard(ts_core):
    from src.dual_engine.update_policy import UpdatePolicyRefusalError

    with pytest.raises(UpdatePolicyRefusalError) as exc:
        ts_core.call("normalize", "global_legacy", {
            "value": {"kind": "str", "value": "auto"},
            "update_policy_space_id": "other-space",
        })
    assert exc.value.reason == "space_mismatch"
