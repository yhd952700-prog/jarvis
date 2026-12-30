"""repay4-next10: archived src.identity copy truly deleted, sole root remains."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_archived_identity_copy_deleted():
    assert not (ROOT / "src" / "identity").exists()


def test_sole_identity_root_declared_no_archive():
    from src.kernels.identity import (
        AUTHORITATIVE_IDENTITY_MODULE,
        NON_AUTHORITATIVE_IDENTITY_MODULES,
        identity_implementation_manifest,
    )

    assert AUTHORITATIVE_IDENTITY_MODULE == "src.kernels.identity"
    assert NON_AUTHORITATIVE_IDENTITY_MODULES == ()
    manifest = identity_implementation_manifest()
    assert manifest["non_authoritative"] == []
    assert manifest["fingerprints"]["src.kernels.identity"]["present"] is True
