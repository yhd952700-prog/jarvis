"""beauty6-b57 guards: Enter-to-submit in text inputs must not fire
while IME composing (b54-b56 residual: shortcuts/Escape guarded,
input Enter not).

Hughes uses Chinese IME daily: pressing Enter to confirm a
composition candidate in a rename/search/send/terminal input must
not also submit the half-composed text. org-stage sendMsg already
guards isComposing+keyCode 229; the other text inputs did not.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"

# (file, submit marker that must sit behind an isComposing guard)
SITES = [
    ("cards-island.tsx", "rrUpdateReminder"),
    ("cards-island.tsx", "fileRename"),
    ("cards-island.tsx", "bridge.onFileSearch(); }}"),
    ("settings-island.tsx", 'onPair("claim"'),
    ("create-island.tsx", "void confirm()"),
    ("room-island.tsx", "onSend(draft.trim())"),
    ("session-island.tsx", "onSearch(query.trim())"),
    ("terminal-island.tsx", "onSubmit(cmd)"),
]


def _src(name):
    return (WB / name).read_text(encoding="utf-8")


def test_enter_submit_skips_composing():
    bad = []
    for name, marker in SITES:
        src = _src(name)
        i = src.find(marker)
        assert i >= 0, f"{marker} not found in {name}"
        window = src[max(0, i - 420):i]
        if "isComposing" not in window:
            bad.append(f"{name}:{marker}")
    assert not bad, f"unguarded Enter submit in {bad}"


def test_enter_submit_keeps_normal_enter():
    # Guard must be composing-only: plain Enter still submits.
    for name, marker in SITES:
        src = _src(name)
        i = src.find(marker)
        window = src[max(0, i - 420):i]
        assert '"Enter"' in window, f"{name}:{marker} lost Enter submit"


def test_both_entries_in_sync():
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
