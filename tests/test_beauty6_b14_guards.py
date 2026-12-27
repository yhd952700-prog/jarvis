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


def test_b14_catalog_matches_generator():
    module = _generator()
    rendered = module.render(module.build_catalog(ROOT))
    current = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    assert current == rendered, (
        "skill catalog stale; run python3 scripts/generate_skill_catalog.py")


def test_b14_catalog_no_empty_or_folded_descriptions():
    cat = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    data = json.loads(cat[cat.find("= [") + 2:cat.rfind("]") + 1])
    assert [d[0] for d in data] == sorted(
        p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
    for name, _category, description, _zh_name, _zh_desc in data:  # b22 五元组
        assert description and description not in (">-", ">", "|-", "|"), name
