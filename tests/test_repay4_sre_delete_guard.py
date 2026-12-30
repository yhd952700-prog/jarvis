"""Repay item 4 next2: src/sre overlap face truly deleted.

src/sre (disaster/backup + scaling/scaling, 385 lines) admitted in its
own docstring it was not wired to a production caller; backup authority
is src/backup + scripts/ops/backup.py. Zero runtime callers measured
2026-12-30. Legacy /v1/spaces|team|employees still have live callers
and are NOT touched here.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sre_package_gone():
    assert not (ROOT / "src/sre").exists()


def test_sre_not_importable():
    assert importlib.util.find_spec("src.sre") is None


def test_no_runtime_references():
    hits = []
    for base in ("src", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            t = p.read_text(encoding="utf-8", errors="ignore")
            if "from src.sre" in t or "import src.sre" in t or "from sre." in t:
                hits.append(str(p.relative_to(ROOT)))
    assert hits == []


def test_backup_authority_still_present():
    assert (ROOT / "src/backup/backup_manager.py").exists()
    assert (ROOT / "scripts/ops/backup.py").exists()
