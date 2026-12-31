"""shard11 guard: self-built GDPR face deleted, no dangling imports."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_gdpr_face_deleted():
    assert not (ROOT / "src/compliance/gdpr.py").exists()
    # consent-check-c only tested the deleted GDPR ConsentManager;
    # shard11 left its helpers deleted but 2 orphan tests behind.
    assert not (ROOT / "tests/test_consent_check_c_20261227.py").exists()


def test_no_gdpr_imports_remain():
    offenders = []
    for base in ("src", "tests", "scripts"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == "test_selfbuilt_swap_shard11.py":
                continue
            if "compliance.gdpr" in path.read_text(errors="ignore") or "from .gdpr" in path.read_text(errors="ignore"):
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
