"""repay4-next39: authority registry must not retain truly-deleted faces."""
from src.common.governance_authority import AUTHORITY_REGISTRY

DELETED = (
    "src/pipelines", "src/compliance", "src/datasets", "src/performance",
    "src/prompt_cache", "src/mlops", "src/monitoring", "src/identity",
    "src/sre", "src/feature_store", "src/experiment_tracker", "src/audit",
    "src/storage", "src/feedback", "src/errors", "src/core",
)


def test_registry_has_no_deleted_face_entries():
    offenders = [
        f"{domain}/{name}:{dead}"
        for domain, faces in AUTHORITY_REGISTRY.items()
        for name, face in faces.items()
        for dead in DELETED
        if dead in str(face)
    ]
    assert offenders == []


def test_registry_domains_still_present():
    assert AUTHORITY_REGISTRY
    for faces in AUTHORITY_REGISTRY.values():
        assert faces
