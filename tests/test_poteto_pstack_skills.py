"""Poteto pstack skills in Jarvis (Hughes 2026-12-30).

58 of 60 upstream skills adapted into skills/ (MIT, Lauren Tan);
tdd/teach keep the existing Matt Pocock authority, never dual-written.
Docs only: scripts/hooks/host references stripped, see skills/NOTICE.md.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PSTACK = [
    "architect", "arena", "automate-me", "benchmark-checklist",
    "blast-radius", "bro", "correct", "create-formal-verification-skill",
    "create-verification-skill", "figure-it-out", "how",
    "in-your-own-words", "interrogate", "ketchup", "ketchup-video",
    "maintain-formal-verification-skill", "maintain-verification-skill",
    "make-bot-ui", "no-comments", "no-prose", "poteto-help",
    "poteto-mode", "recall", "reflect", "reframe", "setup-pstack",
    "sharpen", "show-me-your-work", "statechart", "swarm",
    "technical-writing", "typescript-best-practices", "unslop", "why",
]
PRINCIPLES = [
    "principle-attack-the-premise", "principle-boundary-discipline",
    "principle-build-the-lever", "principle-encode-lessons-in-structure",
    "principle-exhaust-the-design-space", "principle-experience-first",
    "principle-explain-the-number", "principle-fix-root-causes",
    "principle-foundational-thinking", "principle-guard-the-context-window",
    "principle-laziness-protocol", "principle-make-operations-idempotent",
    "principle-migrate-callers-then-delete-legacy-apis",
    "principle-minimize-reader-load", "principle-model-the-domain",
    "principle-never-block-on-the-human",
    "principle-outcome-oriented-execution", "principle-prove-it-works",
    "principle-redesign-from-first-principles",
    "principle-separate-before-serializing-shared-state",
    "principle-sequence-verifiable-units", "principle-subtract-before-you-add",
    "principle-test-behavior-not-implementation",
    "principle-type-system-discipline",
]


def test_pstack_58_present_no_scripts_budget():
    assert len(PSTACK) + len(PRINCIPLES) == 58
    assert len(PRINCIPLES) == 24
    for name in PSTACK + PRINCIPLES:
        skill = ROOT / "skills" / name / "SKILL.md"
        assert skill.is_file(), name
        text = skill.read_text(encoding="utf-8")
        assert "Lauren Tan" in text, name
        assert "source_tier: third_party" in text, name
        assert len(text) <= 8000, (name, len(text))
        assert not (ROOT / "skills" / name / "scripts").exists(), name


def test_poteto_mode_playbooks_22():
    playbooks = sorted(
        (ROOT / "skills/poteto-mode/playbooks").glob("*.md"))
    assert len(playbooks) == 22
    assert (ROOT / "skills/poteto-mode/worker.md").is_file()
    assert (ROOT / "skills/poteto-mode/references").is_dir()


def test_tdd_teach_keep_existing_authority():
    for name in ("tdd", "teach"):
        text = (ROOT / "skills" / name / "SKILL.md").read_text(
            encoding="utf-8")
        assert "Matt Pocock" in text, name
        assert "Lauren Tan" not in text, name


def test_catalog_zh_notice_cover_58():
    zh = json.loads((ROOT / "scripts/skill-catalog-zh.json").read_text(
        encoding="utf-8"))
    catalog = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    data = json.loads(catalog[catalog.find("= [") + 2:
                               catalog.rfind("]") + 1])
    names = {row[0] for row in data}
    notice = (ROOT / "skills/NOTICE.md").read_text(encoding="utf-8")
    assert "Lauren Tan" in notice
    for name in PSTACK + PRINCIPLES:
        assert name in zh and zh[name][0] and zh[name][1], name
        assert name in names, name
        assert name in notice, name
