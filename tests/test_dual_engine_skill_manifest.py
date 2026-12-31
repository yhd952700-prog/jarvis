"""Dual-engine 103A: skill permission manifest TS sole authority."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_normalize_through_ts_core_aliases_and_high_risk():
    from src.gateway.skill_manifest import normalize_permission_manifest

    manifest = normalize_permission_manifest({
        "actions": ["filesystem.read", "computer_terminal.run_script"],
        "files": [{"access": "write", "paths": [" workspace/out/** "]},
                  {"access": "read", "paths": []}],
        "accounts": [{"provider": " GitHub ", "access": "use_account"}],
        "network": [{"host": "API.GitHub.com", "access": "network"}],
    })
    assert manifest["permissions"] == [
        "browser_network.scoped_network",
        "computer_terminal.run_script",
        "external_mcp.use_authorized_account",
        "filesystem.edit",
        "filesystem.read",
    ]
    assert manifest["requires_approval"] == [
        "computer_terminal.run_script",
        "external_mcp.use_authorized_account",
    ]
    assert manifest["files"] == [
        {"access": "write", "paths": ["workspace/out/**"]},
        {"access": "read", "paths": []}]
    assert manifest["accounts"] == [
        {"provider": "GitHub", "access": "use_account"}]
    assert manifest["network"] == [
        {"host": "api.github.com", "access": "network"}]
    assert manifest["labels"][0].endswith("·scoped_network")


def test_normalize_rejections_keep_old_messages_and_order():
    from src.gateway.skill_manifest import (
        SkillManifestError,
        normalize_permission_manifest,
    )

    with pytest.raises(SkillManifestError) as unknown:
        normalize_permission_manifest(
            ["filesystem.read", "root.everything"])
    assert "root.everything" in str(unknown.value)
    # Unknown action beats a bad file path (old judgement order).
    with pytest.raises(SkillManifestError) as first:
        normalize_permission_manifest({
            "actions": ["root.everything"],
            "files": [{"access": "read", "paths": ["/etc/passwd"]}],
        })
    assert "root.everything" in str(first.value)
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest(
            {"files": [{"access": "read", "paths": ["a/../b"]}]})
    with pytest.raises(SkillManifestError) as host:
        normalize_permission_manifest(
            {"network": [{"host": "https://x.com/a"}]})
    # manifest-check-c: host errors never echo the declared value.
    assert "https://x.com/a" not in str(host.value)
    assert "主机名" in str(host.value)
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest({"bogus": []})
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest("filesystem.read")
    assert normalize_permission_manifest(None)["permissions"] == []
    assert normalize_permission_manifest([])["permissions"] == []


def test_declared_legacy_and_approval_gate_through_ts_core():
    from src.gateway.skill_manifest import (
        approval_problems,
        manifest_from_declared,
        normalize_permission_manifest,
    )

    legacy = manifest_from_declared(
        ["zeta.custom", "filesystem.read", "zeta.custom"])
    assert legacy["unverified_legacy"] is True
    assert legacy["permissions"] == ["filesystem.read", "zeta.custom"]
    assert legacy["requires_approval"] == legacy["permissions"]
    known = manifest_from_declared(["filesystem.read"])
    assert "unverified_legacy" not in known

    high = normalize_permission_manifest(["filesystem.delete"])
    assert approval_problems(high, confirmed=False)
    assert approval_problems(high, confirmed=True) == []
    low = normalize_permission_manifest(["filesystem.read"])
    assert approval_problems(low, confirmed=False) == []
    # manifest-check-c: a missing manifest fails closed at install.
    assert approval_problems(None, confirmed=False)


def test_core_unavailable_fails_closed_not_legacy(monkeypatch):
    import src.dual_engine.skill_manifest as contract
    from src.gateway.skill_manifest import (
        manifest_from_declared,
        normalize_permission_manifest,
    )

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        normalize_permission_manifest(["filesystem.read"])
    # Core down must not fabricate the unverified-legacy fallback.
    with pytest.raises(RuntimeError):
        manifest_from_declared(["filesystem.read"])


def test_ts_vocab_mirror_pinned_to_permission_center():
    from src.permission_center.service import CATEGORIES

    ts = (ROOT / "sidecar/src/skill-manifest.ts").read_text(
        encoding="utf-8")
    block = re.search(
        r"PERMISSION_VOCAB[^=]*=\s*\[(.*?)\]\s*as const",
        ts, re.S).group(1)
    vocab = set(re.findall(r'"([a-z_]+\.[a-z_]+)"', block))
    expected = {
        f"{category}.{action}"
        for category, actions in CATEGORIES.items()
        for action in actions
    }
    assert vocab == expected
