"""Orphan cluster8 guard: examples must import modules that still exist.

Six examples imported ai.specialized_agents / ai.blackboard / ai.committee
after those modules were deleted, so the README's runnable examples crashed
on import. Pin every examples/**/*.py import to stdlib, a sibling module, a
declared examples dependency, or a real file under src/ (examples insert
src/ on sys.path), and pin README example paths to real files.
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def _declared_third_party() -> set[str]:
    names: set[str] = set()
    req = EXAMPLES / "requirements.txt"
    if req.exists():
        for line in req.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            match = re.match(r"([A-Za-z0-9_.\-]+)", line)
            if match:
                dist = match.group(1).lower()
                names.add(dist.replace("-", "_"))
                if dist == "python-dotenv":
                    names.add("dotenv")
    return names


def _resolves(module: str, sibling_stems: set[str]) -> bool:
    top = module.split(".")[0]
    if top in sys.stdlib_module_names or top in sibling_stems:
        return True
    if top in _declared_third_party():
        return True
    rel = module[4:] if module.startswith("src.") else module
    path = rel.replace(".", "/")
    return (ROOT / "src" / f"{path}.py").exists() or (
        ROOT / "src" / path / "__init__.py"
    ).exists()


def test_example_imports_resolve_to_live_modules() -> None:
    dead: list[str] = []
    for example in sorted(EXAMPLES.rglob("*.py")):
        siblings = {p.stem for p in example.parent.glob("*.py")}
        tree = ast.parse(example.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules = [node.module]
            for module in modules:
                if not _resolves(module, siblings):
                    dead.append(f"{example.relative_to(ROOT)}: {module}")
    assert not dead, f"examples import deleted modules: {dead}"


def test_readme_example_paths_exist() -> None:
    readme = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    refs = set(
        re.findall(
            r"(?:quickstart|use_cases|advanced|integrations|sdk)/[\w.\-]+\.py",
            readme,
        )
    )
    missing = sorted(ref for ref in refs if not (EXAMPLES / ref).exists())
    assert not missing, f"README lists deleted examples: {missing}"
