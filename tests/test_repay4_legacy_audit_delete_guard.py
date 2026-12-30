"""Repay item 4: legacy src.audit overlap face truly deleted.

The authoritative audit chain is src.kernels.audit (SQLite + hash
chain). src.audit was a deprecated JSON-file compatibility shim with
zero runtime callers -- overlap debt. Deletion, not judgement, is
repayment. Remaining legacy surfaces (/v1/spaces, /v1/team,
/v1/employees) still have live callers and are NOT deleted here.
"""
import importlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_legacy_audit_package_deleted():
    assert not (ROOT / "src" / "audit").exists()
    try:
        importlib.import_module("src.audit")
    except ModuleNotFoundError:
        pass
    else:  # pragma: no cover
        raise AssertionError("src.audit still importable")


def test_no_runtime_references_to_legacy_audit():
    hits = []
    for base in ("src", "scripts"):
        for path in (ROOT / base).rglob("*.py"):
            text = path.read_text(errors="ignore")
            if "from src.audit" in text or "import src.audit" in text or "LegacyJsonAuditStore" in text:
                hits.append(str(path.relative_to(ROOT)))
    assert hits == [], hits


def test_authoritative_audit_chain_still_importable():
    module = importlib.import_module("src.kernels.audit")
    assert module is not None
