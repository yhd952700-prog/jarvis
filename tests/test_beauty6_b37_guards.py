"""Beauty6 b37: per-page audit batch 12 (skills page explanation +
tools/apps/channels re-audit), design-spec horizontal compare,
shape unchanged.

Hughes asked how "全部技能" is used / whether he must click each
one: the page top only said "技能管本事：员工会什么在这里开关",
which never explains usage. Fix: human sentence at skills page top
(skills are the employee work manual, already installed, auto-called
when dispatching, no need to click each; 常用能力 is the switch,
全部技能 is the directory) and directory sub clarifies no per-item
enabling. Measured before (desktop+mobile true-click 应用 menu ->
技能/工具/连接应用/聊天渠道): h2 fs-24/20, sub fs-15, sec-h fs-17,
search 44/fs-14, chips 44/fs-13 aligned. Asymmetries: app-card body
text inherits fs-16 on skills/tools/channels cards vs apps row name
fs-14/desc fs-12; skill-card category chip min-height 28px vs label
chips 44px ctl tier on tools/channels.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
SKILLS = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
    encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b37_audit_batch_recorded():
    for marker in ("b37", "技能页说明", "全部技能"):
        assert marker in CHECKLIST, marker


def test_b37_skills_usage_explained_in_human_words():
    # b73/b75 taste: explanations once, repeated long copy removed
    assert "技能是员工的工作手册，已经装好" not in SKILLS
    assert "派活时员工会自动调用，不用逐个点" not in SKILLS
    assert "常用能力" in SKILLS and "全部技能" in SKILLS


def test_b37_card_body_and_skill_chip_tiers():
    assert ".app-card{font-size:var(--fs-14)}" in INDEX
    assert ".jc-skill-card .chip{min-height:var(--ctl)}" in INDEX
