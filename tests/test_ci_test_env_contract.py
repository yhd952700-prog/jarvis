"""CI test-environment contract (2026-12-31, route C/F root causes).

Pins the single authorities so the failures cannot silently return:
plugins package declaration (no temporary PYTHONPATH), unified
bootstrap, and 32-shard timeout arithmetic across the three shard
workflows. See docs/testing/CI-TEST-ENVIRONMENT.md.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARD_WORKFLOWS = ("ci.yml", "ci-cd.yml", "release-readiness.yml")


def test_plugins_subpackages_explicitly_declared():
    missing = [d.name for d in sorted((ROOT / "plugins").iterdir())
               if d.is_dir() and not d.name.startswith("_")
               and not (d / "__init__.py").exists()]
    assert missing == [], f"plugins subpackages without __init__.py: {missing}"
    assert (ROOT / "plugins" / "regex" / "__init__.py").exists()
    bridge = (ROOT / "src" / "plugins" / "__init__.py").read_text()
    assert "__path__.append" in bridge  # src/plugins vs root plugins collision


def test_pytest_pythonpath_single_authority_no_temp_pythonpath():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert 'pythonpath = ["."]' in pyproject
    for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
        assert "PYTHONPATH" not in wf.read_text(), wf.name
    bootstrap = (ROOT / "scripts" / "ci" / "bootstrap-test-env.sh").read_text()
    assert "export PYTHONPATH" not in bootstrap


def test_unified_bootstrap_wired_into_shard_jobs():
    script = ROOT / "scripts" / "ci" / "bootstrap-test-env.sh"
    assert script.exists()
    body = script.read_text()
    assert "uv sync --frozen --no-dev --extra tests --extra migrations" in body
    assert "import plugins.regex.regex_plugin" in body
    for name in SHARD_WORKFLOWS:
        text = (ROOT / ".github" / "workflows" / name).read_text()
        assert "scripts/ci/bootstrap-test-env.sh" in text, name
    doc = (ROOT / "docs" / "testing" / "CI-TEST-ENVIRONMENT.md").read_text()
    assert "bootstrap-test-env.sh" in doc and "PYTHONPATH" in doc


def test_shard_timeout_arithmetic_matches_workflows():
    shard = (ROOT / "scripts" / "ci_pytest_shard.py").read_text()
    caps = {k: int(v) for k, v in re.findall(
        r"^(COLLECT_TIMEOUT_S|SHARD_RUN_TIMEOUT_S|JOB_OVERHEAD_BUDGET_S"
        r"|JOB_TIMEOUT_MINUTES) = (\d+)$", shard, re.M)}
    assert caps["COLLECT_TIMEOUT_S"] + caps["SHARD_RUN_TIMEOUT_S"] \
        + caps["JOB_OVERHEAD_BUDGET_S"] == caps["JOB_TIMEOUT_MINUTES"] * 60
    for name in SHARD_WORKFLOWS:
        text = (ROOT / ".github" / "workflows" / name).read_text()
        assert f"timeout-minutes: {caps['JOB_TIMEOUT_MINUTES']}" in text, name
