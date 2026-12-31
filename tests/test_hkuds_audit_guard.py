"""HKUDS audit guard: verdicts registered, no silent adoption.

Adopting nanobot/LightRAG (dependency or copied code) must first
update docs/HKUDS-AUDIT-20261226.md in the same batch; this guard
fails if a dependency appears while the register still says no.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "HKUDS-AUDIT-20261226.md"


def test_hkuds_register_present_with_verdicts():
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        "nanobot",
        "LightRAG",
        "MIT",
        "never whole core",
        "trigger-gated",
        "50k chunks",
        "Zero new dependencies",
    ):
        assert needle in text, needle


def test_no_hkuds_dependency_silently_added():
    banned = ("nanobot", "lightrag", "nano-vectordb", "nano_vectordb")
    for name in ("pyproject.toml", "requirements.txt", "uv.lock"):
        path = ROOT / name
        if not path.exists():
            continue
        lowered = path.read_text(encoding="utf-8", errors="ignore").lower()
        for needle in banned:
            assert needle not in lowered, (name, needle)
