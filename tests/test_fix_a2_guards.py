"""Fix batch A2 guards (34-item 22+28, 2026-12-26).

22: built-in tool/skill cards must not claim enabled while the
backend is unconnected. 28: create identity is two small cards
(title + duty + selected outline/check), reporting line follows.
Create-bot 7 findings already landed in d188f1829 (own guards).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREATE = (ROOT / "frontend/src/workbench/create-island.tsx").read_text(
    encoding="utf-8")
SKILLS = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_28_identity_two_small_cards():
    assert "jc-identity-cards" in CREATE
    assert "jc-identity-card" in CREATE
    assert "jc-identity-seg" not in CREATE
    # title + duty as separate lines, selected check mark
    assert '"管空间、派活"' in CREATE
    assert '"干活、汇报"' in CREATE
    assert "jc-identity-check" in CREATE
    # reporting hint still follows selection
    assert "IDENTITY_HINT[adv.identity]" in CREATE
    # card styles live in the single ui2 stylesheet
    assert ".jc-identity-cards{" in HOST
    assert ".jc-identity-card.sel{" in HOST


def test_22_builtin_cards_honest_when_unconnected():
    # island receives live state and never claims enabled offline
    assert "live={snap.live}" in SKILLS
    # fix J (32) section note; beauty6 b6 noise cut: unconnected
    # cards show no status chip at all (never claim enabled)
    assert "连接后端后可开关；现在只看常用能力目录，连接后才能开关。" in SKILLS
    assert ('{live ? <span className={"chip " + (it.on ? "chip-ok" : "chip-off")}>'
            '{it.on ? it.onLabel : "已停用"}</span> : '
            '<span className="chip chip-warn">未连接后端</span>}') in SKILLS
    assert '<span className="chip">{!live ? "未启用"' not in SKILLS
    assert "disabled={!live}" in SKILLS
