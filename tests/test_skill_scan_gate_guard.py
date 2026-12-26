"""SkillSpector dev-only skill-scan gate guards, 2026-12-25 (C slice).

Pin + registry + harness discipline. No network and no scanner run:
the harness must be importable without the dev extra, refuse remote
targets, strip provider keys from the child env, and the queue doc
must record the Cisco rejection and the C-slice rechecks.
"""
import importlib.util
import re
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load_gate():
    spec = importlib.util.spec_from_file_location(
        "skill_scan_gate", ROOT / "scripts" / "skill_scan_gate.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_skillspector_dev_only_pin_registered():
    py = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    reg = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert '"skillspector==2.14.0"' in py
    assert reg.count("- name: skillspector") == 1
    entry = reg.split("- name: skillspector", 1)[1].split("- name:", 1)[0]
    assert "license: Apache-2.0" in entry
    assert "shipped: false" in entry
    runtime = py.split("[project.optional-dependencies]")[0]
    assert "skillspector" not in runtime
    # The rejected alternative is registered as rejected, not pinned.
    assert "cisco-ai-skill-scanner" not in py
    assert reg.count("- name: cisco-skill-scanner") == 1
    cisco = reg.split("- name: cisco-skill-scanner", 1)[1].split(
        "- name:", 1
    )[0]
    assert "shipped: false" in cisco
    assert "REJECTED" in cisco


def test_gate_importable_without_scanner_and_pin_matches():
    gate = _load_gate()
    assert gate.PINNED_VERSION == "2.14.0"
    report = gate.preflight(ROOT)
    assert report["pinned_version"] == "2.14.0"
    # pin_ok is only true for the exact pinned build; absence is
    # reported honestly, never treated as a passed scan.
    assert report["pin_ok"] is (report["installed_version"] == "2.14.0")


def test_gate_refuses_remote_and_missing_targets(tmp_path):
    gate = _load_gate()
    for bad in ("https://example.com/skill.zip", "git@github.com:x/y"):
        with pytest.raises(ValueError, match="remote"):
            gate.check_target(bad)
    with pytest.raises(ValueError, match="does not exist"):
        gate.check_target(str(tmp_path / "nope"))
    assert gate.check_target(str(tmp_path)) == tmp_path


def test_gate_strips_provider_keys_from_child_env():
    gate = _load_gate()
    env = gate.child_env(
        {"OPENAI_API_KEY": "x", "ANTHROPIC_API_KEY": "y", "PATH": "/bin"}
    )
    assert "OPENAI_API_KEY" not in env
    assert "ANTHROPIC_API_KEY" not in env
    assert env["PATH"] == "/bin"


def test_gate_inventory_counts_skill_dirs(tmp_path):
    gate = _load_gate()
    (tmp_path / "skills" / "alpha").mkdir(parents=True)
    (tmp_path / "skills" / "beta").mkdir()
    (tmp_path / "skills" / "NOTICE.md").write_text("x", encoding="utf-8")
    assert gate.inventory_skills(tmp_path) == ["alpha", "beta"]


def test_queue_doc_records_c_slice():
    doc = (ROOT / "docs" / "OSS-QUEUE-B-20261225.md").read_text(
        encoding="utf-8"
    )
    assert "C slice" in doc
    for token in (
        "SkillSpector",
        "Cisco",
        "Cloudflare",
        "impeccable",
        "ui-ux-pro-max",
        "ds4",
        "vouch",
        "nanochat",
        "skill-stocktake",
        "Parakeet",
        "OpenShell",
    ):
        assert token in doc, token


def test_per_skill_baselines_ab_only_with_reason_and_expiry():
    """2026-12-26 C-hygiene batch: A/B suppressions only,逐条理由+过期.

    54 fingerprint entries across 31 skills suppress 55 A/B findings
    (one docker-patterns duplicate shares a fingerprint). C findings
    were pruned from the generated baselines and stay active; the
    gate stays non-blocking.
    """
    files = sorted((ROOT / "scripts" / "skillspector-baselines").glob("*.yaml"))
    assert len(files) == 31
    entries = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "scanner_version: 2.14.0" in text, path
        assert "PLACEHOLDER" not in text, path
        reasons = re.findall(r"reason: '([^']+)'", text, flags=re.S)
        reasons += re.findall(r'reason: "([^"]+)"', text, flags=re.S)
        hashes = re.findall(r"- hash: sha256:[0-9a-f]{64}", text)
        assert len(reasons) == len(hashes), path
        entries += len(hashes)
        for reason in reasons:
            flat = " ".join(reason.split())
            assert re.search(r"class [AB] #\d+ ", flat), (path, flat)
            assert "class C" not in flat, (path, flat)
            match = re.search(r"expires (\d{4}-\d{2}-\d{2})", flat)
            assert match, (path, flat)
            assert date.fromisoformat(match.group(1)) > date(2026, 12, 26)
    assert entries == 54


def test_c_hygiene_batch_fixes_stay_fixed():
    """RP1/LP3/TR2/E2 fixes from CLASSIFY-106 must not regress."""
    skills = ROOT / "skills"
    # RP1: local devDep examples resolve from the lockfile, no fetch.
    for rel in (
        "codebase-onboarding/SKILL.md",
        "database-migrations/references/overflow.md",
        "deployment-patterns/references/overflow.md",
        "typescript-patterns/references/overflow.md",
    ):
        text = (skills / rel).read_text(encoding="utf-8")
        assert not re.search(
            r"\bnpx (prisma|drizzle-kit|tsc|vitest|eslint|prettier)\b", text
        ), rel
        assert "npx --no-install" in text, rel
    config = (skills / "config-health/references/overflow.md").read_text(
        encoding="utf-8"
    )
    assert "npx ecc-universal" not in config
    assert "exact reviewed version pin" in config
    # LP3: tool scope declared, env whitelist named.
    for name in (
        "general-mail-triage", "general-meeting-notes",
        "general-reminder-tasks", "general-search", "general-secretary",
        "general-task-sync", "general-translate", "trade-social",
        "trade-sourcing", "trade-website", "systematic-code-development",
    ):
        if not (skills / name / "SKILL.md").exists():
            continue  # public snapshot excludes trade skills
        head = (skills / name / "SKILL.md").read_text(
            encoding="utf-8"
        ).split("---")[1]
        assert "allowed-tools:" in head, name
        assert "permissions:" in head, name
        assert "network: false" in head, name
    # TR2: descriptions no longer shadow built-in commands.
    hardening = (skills / "agent-security-hardening/SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "write workspace files" not in hardening
    guard = (skills / "safety-guard/SKILL.md").read_text(encoding="utf-8")
    assert "git push --force" not in guard.split("---")[1]
    # E2: sandbox env is a whitelist, never a full copy.
    e2e = (skills / "windows-desktop-e2e/references/overflow.md").read_text(
        encoding="utf-8"
    )
    assert "os.environ.copy()" not in e2e
    assert "_ENV_ALLOW" in e2e
