"""A48 guard: drift-prone SEED refs stay symbol-anchored; gate runners
cover every surface the security gate runs (zizmor added without updating
the fake runners turned main() into exit 2 in CI)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SYMBOL_ANCHORED = {
    "JARVIS_EXECUTOR_FENCE": "src/kernels/execution/fence.py::executor_fence_armed",
    "JARVIS_REQUIRE_EXECUTOR_FENCE": "docker-compose.prod.yml::api",
    "AUDIT_DB_BACKUP_PATH": "docker-compose.prod.yml::api",
    "JARVIS_EXECUTOR_FENCE_LEASE_DIR":
        "src/kernels/execution/fence.py::attach_default_executor_fence",
    "JARVIS_SANDBOX_ENFORCE":
        "src/plugins/sandbox/assurance.py::_enforce_default",
    "JARVIS_EXECUTOR_FENCE_MAX_EXECUTORS":
        "src/kernels/execution/fence.py::attach_default_executor_fence",
}


def test_seed_refs_symbol_anchored_not_line_anchored():
    text = (ROOT / "scripts/verify_deployment_gate_vars.py").read_text(
        encoding="utf-8")
    for var, ref in SYMBOL_ANCHORED.items():
        assert f'"{ref}"' in text, (var, ref)
    for stale in ("fence.py:1587", "fence.py:1481", "fence.py:1449",
                  "assurance.py:78", "docker-compose.prod.yml:120",
                  "docker-compose.prod.yml:139"):
        assert stale not in text, stale


def test_security_gate_fake_runners_cover_zizmor():
    text = (ROOT / "tests/test_security_gate.py").read_text(encoding="utf-8")
    assert text.count('"zizmor" in " ".join(cmd)') >= 2
