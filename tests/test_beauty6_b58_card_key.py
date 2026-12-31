"""beauty6-b58 guards: island tap-card keyboard activation must not
fire on auto-repeat or bubble from nested controls (b54 residual:
host tap-card guarded, island cards not).

Long-pressing Enter/Space on a skill/tool/space card or the computer
screen re-fired open/expand every repeat tick (expand flickers), and
pressing Enter/Space on a switch/button/select nested inside a card
bubbled up and also opened the card detail.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"

# (file, activation marker, occurrences)
SITES = [
    ("skills-island.tsx", "bridge.onBuiltinDetail?.(it.kind, it.name); }", 1),
    ("skills-island.tsx", "bridge.onSkillDetail(k.name); }", 1),
    ("skills-island.tsx", "bridge.onSkillDetail(s.name); }", 1),
    ("skills-island.tsx", "bridge.onToolDetail(t.name); }", 1),
    ("computer-island.tsx", "bridge.onExpand();", 1),
    ("org-stage-island.tsx", "bridge.onOpen(c.id); }}>\n              <h3>", 1),
]


def _src(name):
    return (WB / name).read_text(encoding="utf-8")


def test_card_key_skips_repeat_and_nested():
    bad = []
    for name, marker, _n in SITES:
        src = _src(name)
        i = src.rfind(marker)
        assert i >= 0, f"{marker} not found in {name}"
        window = src[max(0, i - 320):i]
        if "repeat" not in window or "currentTarget" not in window:
            bad.append(f"{name}:{marker}")
    assert not bad, f"unguarded card key activation in {bad}"


def test_card_key_keeps_normal_activation():
    for name, marker, _n in SITES:
        src = _src(name)
        i = src.rfind(marker)
        window = src[max(0, i - 320):i]
        assert '"Enter"' in window, f"{name}:{marker} lost Enter activation"


def test_both_entries_in_sync():
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
