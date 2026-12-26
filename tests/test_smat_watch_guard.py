"""SMAT watch guard: announced-not-released, no silent adoption.

Adopting SMAT/Agensh (dependency or copied code) must first
update docs/SMAT-WATCH-20261226.md in the same batch after the
trigger audit; this guard fails if a dependency appears while
the register still says not released.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "SMAT-WATCH-20261226.md"


def test_smat_register_present_with_watch():
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        "2612.34628",
        "microsoft/SMAT",
        "NOT released",
        "404",
        "Trigger",
        "handover",
        "Zero new dependencies",
    ):
        assert needle in text, needle


def test_no_smat_dependency_silently_added():
    banned = ("microsoft-smat", "smat-agent", "agensh")
    for name in ("pyproject.toml", "requirements.txt", "uv.lock"):
        path = ROOT / name
        if not path.exists():
            continue
        lowered = path.read_text(encoding="utf-8", errors="ignore").lower()
        for needle in banned:
            assert needle not in lowered, (name, needle)
