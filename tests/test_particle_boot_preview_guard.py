"""Particle boot preview guard: preview-only, no silent adoption."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "PARTICLE-BOOT-PREVIEW-20261226.md"


def test_preview_register_present():
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        "14 mascot family",
        "preview only",
        "Formal boot animation unchanged",
        "Hughes approval",
        "Zero new dependencies",
        "prefers-reduced-motion",
    ):
        assert needle in text, needle


def test_no_particle_dependency_silently_added():
    banned = ("three-particles", "dsh-deepsea-intro", "danlex")
    for name in ("pyproject.toml", "requirements.txt", "uv.lock", "package.json"):
        path = ROOT / name
        if not path.exists():
            continue
        lowered = path.read_text(encoding="utf-8", errors="ignore").lower()
        for needle in banned:
            assert needle not in lowered, (name, needle)


def test_second_version_register_present():
    text = DOC.read_text(encoding="utf-8")
    for needle in ("Second version preview", "staggered", "own work",
                   "choreography only", "f83d8863"):
        assert needle in text, needle


def test_third_version_register_present():
    text = DOC.read_text(encoding="utf-8")
    for needle in ("Third version preview", "3D office", "camera push-in",
                   "Day/night follows local time", "4fc29d7c"):
        assert needle in text, needle


def test_fourth_version_register_present():
    text = DOC.read_text(encoding="utf-8")
    for needle in ("Fourth version preview", "status chips",
                   "CEO report bubble", "demo data",
                   "bind real task", "81c4526e"):
        assert needle in text, needle


def test_fifth_version_register_present():
    text = DOC.read_text(encoding="utf-8")
    for needle in ("Fifth version preview", "warm choreography only",
                   "reassemble from", "vignette bands",
                   "No blocky 3D office", "f41d5a66"):
        assert needle in text, needle


def test_comparison_page_register_present():
    text = DOC.read_text(encoding="utf-8")
    for needle in ("Five-version comparison page", "srcdoc iframes",
                   "Recommendation recorded", "e47d7982"):
        assert needle in text, needle
