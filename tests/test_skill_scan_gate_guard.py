"""SkillSpector dev-only skill-scan gate guards, 2026-12-25 (C slice).

Pin + registry + harness discipline. No network and no scanner run:
the harness must be importable without the dev extra, refuse remote
targets, strip provider keys from the child env, and the queue doc
must record the Cisco rejection and the C-slice rechecks.
"""
import importlib.util
import re
import tomllib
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
    # Dev-only: pin lives in an optional extra, never runtime deps.
    # Parse TOML (a comment mentioning the scanner is not a dependency).
    project = tomllib.loads(py)["project"]
    runtime = project.get("dependencies", [])
    assert not any(
        re.split(r"[<>=!~\[; ]", dep, 1)[0].strip().lower()
        == "skillspector"
        for dep in runtime
    )
    extras = project.get("optional-dependencies", {})
    assert any(
        "skillspector==2.14.0" in dep
        for deps in extras.values() for dep in deps
    )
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
    """2026-12-26 C batches: A/B + design-accepted C,逐条理由+过期.

    71 fingerprint entries across 36 skills suppress 72 findings
    (one docker-patterns duplicate shares a fingerprint): 55 A/B
    plus 17 design-accepted C from the remaining-18 batch (the 18th,
    verify-imports AST3, was fixed in code and no longer fires).
    Every C entry must say design-accepted; the gate stays
    non-blocking until a per-skill baseline sweep is wired in.
    """
    files = sorted((ROOT / "scripts" / "skillspector-baselines").glob("*.yaml"))
    assert len(files) == 36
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
            assert re.search(r"class [ABC] #\d+ ", flat), (path, flat)
            if "class C" in flat:
                assert "design-accepted" in flat, (path, flat)
            match = re.search(r"expires (\d{4}-\d{2}-\d{2})", flat)
            assert match, (path, flat)
            assert date.fromisoformat(match.group(1)) > date.today()
    assert entries == 71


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


def test_c_design_ast_batch_fixes_stay_fixed():
    """Remaining-18 batch: consent/confirmation/read-only wording and
    AST hardening must not regress (CLASSIFY-106 #21/#22/#41/#44/
    #51/#59/#60/#71/#77/#78/#83/#84/#88/#89/#100/#103-#105)."""
    skills = ROOT / "skills"
    checks = {
        "delivery-gate/SKILL.md": ("explicit consent", "Revoke at any time"),
        "knowledge-ops/SKILL.md": ("explicit", "revoke by deleting"),
        "prompt-optimizer/references/overflow.md": (
            "explicit consent", "revoked by deleting"),
        "git-workflow/SKILL.md": ("explicit user confirmation",),
        "git-workflow/references/overflow.md": (
            "explicit user confirmation",),
        "opensource-pipeline/SKILL.md": ("Read-only boundary",),
        "search-first/SKILL.md": (
            "read-only listing of names only",
            "never read credential"),
        "skill-stocktake/references/overflow.md": (
            "read-only and scoped", "never read"),
        "web-perimeter-owasp-2025-audit/SKILL.md": (
            "Authorization first", "Rate-limit every probe",
            "boolean signals only"),
    }
    for rel, needles in checks.items():
        text = (skills / rel).read_text(encoding="utf-8")
        for needle in needles:
            assert needle in text, (rel, needle)
    # AST4: fixed argv, shell=False, ignore dirs validated.
    phase = (skills / "systematic-code-development/scripts/"
             "check-phase-completion.py").read_text(encoding="utf-8")
    assert "shell=False" in phase
    assert "unsafe ignore dir" in phase
    # AST3 #84 fixed in code: no __import__, roots constrained.
    verify = (skills / "systematic-code-development/scripts/"
              "verify-imports.py").read_text(encoding="utf-8")
    assert "__import__" not in verify
    assert "outside src/tests roots" in verify
    assert "importlib.import_module" in verify
    # AST3 #88/#89: fixed same-directory quote.py only.
    # Public snapshot excludes trade skills entirely; where the skill
    # ships (local integration) the hardening must stay fixed.
    pricing_path = skills / "trade-sourcing/scripts/request_pricing.py"
    if pricing_path.exists():
        pricing = pricing_path.read_text(encoding="utf-8")
        assert "same-directory module" in pricing
        assert "path.parent != here" in pricing


def test_sweep_fails_on_active_high_and_expired(tmp_path):
    """--sweep: active>0 / unsuppressed HIGH / expired baseline /
    scanner error all fail; clean sweep passes. Mock runner, no
    scanner process (gate must stay testable without dev extra)."""
    gate = _load_gate()
    for name in ("alpha", "beta", "gamma"):
        (tmp_path / "skills" / name).mkdir(parents=True)
    base = tmp_path / "scripts" / "skillspector-baselines"
    base.mkdir(parents=True)
    (base / "alpha.yaml").write_text(
        "reason: 'class A #1 x; expires 2027-06-26'\n", encoding="utf-8")
    (base / "gamma.yaml").write_text(
        "reason: 'class B #2 y; expires 2020-01-01'\n", encoding="utf-8")

    def clean(cmd, output):
        assert "--no-llm" in cmd and "--format" in cmd
        return {"issues": [], "suppressed_count": 1}

    rc, summary = gate.sweep(tmp_path, runner=clean,
                             today=date(2026, 12, 26))
    assert rc == 1  # gamma baseline expired
    assert summary["failures"] == ["gamma"]
    assert summary["suppressed_total"] == 3

    (base / "gamma.yaml").write_text(
        "reason: 'class B #2 y; expires 2027-03-26'\n", encoding="utf-8")
    rc, summary = gate.sweep(tmp_path, runner=clean,
                             today=date(2026, 12, 26))
    assert rc == 0 and summary["failures"] == []

    def dirty(cmd, output):
        if "beta" in cmd[1]:
            return {"issues": [{"severity": "HIGH"}], "suppressed_count": 0}
        return {"issues": [], "suppressed_count": 0}

    rc, summary = gate.sweep(tmp_path, runner=dirty,
                             today=date(2026, 12, 26))
    assert rc == 1 and summary["high_total"] == 1
    assert summary["failures"] == ["beta"]
    # beta has no baseline file: command must not invent one.
    assert gate.baseline_path(tmp_path, "beta") is None
    assert "--baseline" not in gate.sweep_command(
        tmp_path, "beta", tmp_path / "o.json")
    assert "--baseline" in gate.sweep_command(
        tmp_path, "alpha", tmp_path / "o.json")

    def broken(cmd, output):
        raise RuntimeError("no report")

    rc, summary = gate.sweep(tmp_path, runner=broken,
                             today=date(2026, 12, 26))
    assert rc == 1 and len(summary["failures"]) == 3


def test_skillspector_ci_job_non_blocking_sweep():
    """CI job wired non-blocking first; flipping to blocking is a
    deliberate batch after a green run proves active=0 there."""
    wf = (ROOT / ".github" / "workflows" / "skillspector.yml").read_text(
        encoding="utf-8")
    assert "continue-on-error: true" in wf
    assert "skill_scan_gate.py --sweep" in wf
    assert "persist-credentials: false" in wf
    assert "enable-cache: false" in wf
    # Locked install only: no bare pip install of the scanner.
    assert "uv sync --frozen" in wf
    assert "pip install" not in wf
