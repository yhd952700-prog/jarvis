"""Root status yamls must have a live consumer, not just stale claims.

Seven Phase-2/3 status files (workstreams/phase-state/execution-state/
dependency-graph/blueprint-requirements/l10k-baseline and the self-declared
UNRELIABLE implementation-status) sat at repo root with zero code, workflow,
packaging or test consumers -- only docs pointers, one of which warns that
workstreams.yaml "completed: 100" means scaffold, not done. Pin the root
yaml set to files with a real consumer so stale status cannot regrow.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_ROOT_YAMLS = {
    ".pre-commit-config.yaml",  # pre-commit framework local hooks
    "blueprint-traceability.yaml",  # tests/test_repay4_next40_* guard
    "capability-registry.yaml",  # payload ROOT_FILES + src consumers
    "docker-compose.infra.yml",  # README optional-infra entry
    "docker-compose.observability.yml",  # observability consumers
    "docker-compose.prod.yml",  # deployed-stack workflow
    "docker-compose.yml",  # CI / deployed-stack workflow
    "openapi.yaml",  # API consumers
    "orphan-registry.yaml",  # scripts/verify_no_undocumented_orphans.py
    "oss-registry.yaml",  # payload ROOT_METADATA_FILES
}

DELETED_STALE_STATUS = {
    "blueprint-requirements.yaml",
    "dependency-graph.yaml",
    "execution-state.yaml",
    "implementation-status.UNRELIABLE.yaml",
    "l10k-baseline.yaml",
    "phase-state.yaml",
    "workstreams.yaml",
}


def test_deleted_stale_status_yamls_stay_deleted():
    present = sorted(name for name in DELETED_STALE_STATUS if (ROOT / name).exists())
    assert present == [], f"stale status yamls regrew at root: {present}"


def test_root_yaml_set_is_exactly_the_consumed_set():
    actual = {p.name for p in ROOT.glob("*.yaml")} | {p.name for p in ROOT.glob("*.yml")}
    assert actual == EXPECTED_ROOT_YAMLS, (
        f"root yaml drift: extra={sorted(actual - EXPECTED_ROOT_YAMLS)} "
        f"missing={sorted(EXPECTED_ROOT_YAMLS - actual)}; a new root yaml needs "
        "a live consumer and a guard entry in the same batch"
    )
