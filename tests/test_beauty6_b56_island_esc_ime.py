"""beauty6-b56 guards: island Escape handlers must not fire while
IME composing (b55 residual: host guarded, React islands not).

Hughes uses Chinese IME daily: Escape cancelling a composition
candidate inside a dialog/menu/palette/composer must not also close
the island and lose the input context. Auto-repeat Escape likewise
must not re-fire close intents.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"


def _src(name):
    return (WB / name).read_text(encoding="utf-8")


def _esc_windows(src):
    out, i = [], 0
    while True:
        i = src.find('"Escape"', i)
        if i < 0:
            return out
        # aria-keyshortcuts="Escape" declares the shortcut for AT;
        # it is not a key handler and cannot fire on composing.
        if not src[max(0, i - 20):i].endswith("aria-keyshortcuts="):
            out.append(src[max(0, i - 420):i + 120])
        i += 1


def test_island_escape_handlers_skip_composing():
    files = [
        "a11y.tsx", "command-palette-island.tsx", "composer-island.tsx",
        "islands.tsx", "mobile-island.tsx", "modal-island.tsx",
        "split-print-island.tsx",
    ]
    bad = []
    for name in files:
        for w in _esc_windows(_src(name)):
            if "isComposing" not in w:
                bad.append(name)
    assert not bad, f"unguarded island Escape in {bad}"


def test_island_escape_handlers_skip_repeat():
    files = [
        "a11y.tsx", "command-palette-island.tsx", "composer-island.tsx",
        "islands.tsx", "mobile-island.tsx", "modal-island.tsx",
        "split-print-island.tsx",
    ]
    bad = []
    for name in files:
        for w in _esc_windows(_src(name)):
            if ".repeat" not in w:
                bad.append(name)
    assert not bad, f"repeat-unguarded island Escape in {bad}"


def test_both_entries_in_sync():
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
