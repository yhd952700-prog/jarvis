"""F-04 guard: console theme overlay source of truth is console-src/theme/.

console/theme/ is a generated copy (sync-theme.mjs); stage.mjs must copy
from source, never back from the old dist. MutationObserver construction
is confined to the shared registry in jarvis-theme.js.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "console-src" / "theme"
DST = ROOT / "console" / "theme"

THEME_FILES = [
    "jarvis-theme.css",
    "jarvis-theme.js",
    "jarvis-future-theme.css",
    "jarvis-future-theme.js",
    "jarvis-i18n.js",
    "assets/holo-mascot.webp",
]


def _md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def test_theme_source_files_exist() -> None:
    for rel in THEME_FILES:
        assert (SRC / rel).is_file(), f"missing theme source {rel}"


def test_theme_dist_copy_matches_source() -> None:
    for rel in THEME_FILES:
        assert (DST / rel).is_file(), f"missing theme dist copy {rel}"
        assert _md5(SRC / rel) == _md5(DST / rel), (
            f"console/theme/{rel} drifted from console-src/theme/{rel}; "
            "edit source then run node console-src/scripts/sync-theme.mjs"
        )


def test_stage_copies_theme_from_source_not_dist() -> None:
    stage = (ROOT / "console-src" / "scripts" / "stage.mjs").read_text(encoding="utf-8")
    assert "console-src/theme" in stage
    assert "cons+'/theme'" not in stage and 'cons+"/theme"' not in stage


def test_mutation_observer_single_construction_site() -> None:
    counts = {
        name: (SRC / name).read_text(encoding="utf-8").count("new MutationObserver")
        for name in ("jarvis-theme.js", "jarvis-future-theme.js", "jarvis-i18n.js")
    }
    assert counts == {
        "jarvis-theme.js": 1,
        "jarvis-future-theme.js": 0,
        "jarvis-i18n.js": 0,
    }, counts
    theme_js = (SRC / "jarvis-theme.js").read_text(encoding="utf-8")
    assert "window.__jarvisObserve" in theme_js
