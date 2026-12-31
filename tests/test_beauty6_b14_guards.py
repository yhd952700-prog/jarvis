"""Beauty6 b14: skill catalog auto catch-up guard + audit residuals."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _generator():
    spec = importlib.util.spec_from_file_location(
        "generate_skill_catalog", ROOT / "scripts/generate_skill_catalog.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Public snapshot deliberately excludes the trade skill trio
# (see tests/test_trade_skills.py snapshot skip); catalog keeps them.
SNAPSHOT_EXCLUDED = {"trade-social", "trade-sourcing", "trade-website"}


def _snapshot_shape() -> bool:
    skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    return SNAPSHOT_EXCLUDED.isdisjoint(skills)


def test_b14_catalog_matches_generator():
    module = _generator()
    entries = module.build_catalog(ROOT)
    current = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    if _snapshot_shape():
        # Snapshot shape: generator output must equal the catalog with
        # exactly the excluded trio removed, entry for entry.
        data = json.loads(current[current.find("= [") + 2:current.rfind("]") + 1])
        assert entries == [d for d in data if d[0] not in SNAPSHOT_EXCLUDED], (
            "skill catalog stale; run python3 scripts/generate_skill_catalog.py")
        assert SNAPSHOT_EXCLUDED <= {d[0] for d in data}
    else:
        assert current == module.render(entries), (
            "skill catalog stale; run python3 scripts/generate_skill_catalog.py")


def test_b14_catalog_no_empty_or_folded_descriptions():
    cat = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    data = json.loads(cat[cat.find("= [") + 2:cat.rfind("]") + 1])
    names = [d[0] for d in data]
    skills = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
    if SNAPSHOT_EXCLUDED.isdisjoint(skills):
        assert [n for n in names if n not in SNAPSHOT_EXCLUDED] == skills
        assert SNAPSHOT_EXCLUDED <= set(names)
    else:
        assert names == skills
    for name, _category, description, _zh_name, _zh_desc in data:  # b22 五元组
        assert description and description not in (">-", ">", "|-", "|"), name
