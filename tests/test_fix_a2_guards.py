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
    # Hughes 2026-12-27 supersedes the offline-disabled form:
    # built-in categories are installed and default ON (green),
    # the switch is the owner's preference persisted on this
    # device even before the backend connects; the one section
    # note says exactly that, no per-card 未连接后端 claim.
    assert "还没连接后端，开关先存这台设备，刷新不丢。" in SKILLS  # ci22 shorter honest note
    assert '{it.on ? it.onLabel : "已停用"}' in SKILLS
    assert '<FormSwitch className="jc-switch" checked={it.on}' in SKILLS  # ci22 switch replaces dot
    assert '<span className="chip">{!live ? "未启用"' not in SKILLS
    assert "disabled={!live}" not in SKILLS
