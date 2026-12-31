"""Repay item 4 next: legacy src.storage overlap face truly deleted.

Authoritative storage judgement/write lives in src.common.storage_value
+ src.common.atomic_write. src.storage.backends was a zero-caller old
backend face (whole-repo grep zero runtime references). Legacy HTTP
surfaces /v1/spaces, /v1/team, /v1/employees still have live callers
and are NOT hard-deleted here.
"""
import importlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_legacy_storage_package_deleted():
    assert not (ROOT / "src" / "storage").exists()
    try:
        importlib.import_module("src.storage.backends")
    except ModuleNotFoundError:
        pass
    else:  # pragma: no cover
        raise AssertionError("src.storage.backends still importable")


def test_no_runtime_references_to_legacy_storage():
    hits = []
    for base in ("src", "scripts"):
        base_path = ROOT / base
        if not base_path.exists():
            continue
        for path in base_path.rglob("*.py"):
            text = path.read_text(errors="ignore")
            if "from src.storage" in text or "import src.storage" in text:
                hits.append(str(path.relative_to(ROOT)))
    assert hits == [], hits


def test_authoritative_storage_value_still_importable():
    module = importlib.import_module("src.common.storage_value")
    assert module is not None


def test_legacy_http_surfaces_not_hard_deleted():
    # Live callers remain; deleting these would be hard-delete debt.
    assert (ROOT / "src" / "gateway" / "spaces.py").exists()
    assert (ROOT / "src" / "gateway" / "team.py").exists()
