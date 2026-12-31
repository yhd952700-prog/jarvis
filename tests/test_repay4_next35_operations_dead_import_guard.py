"""repay4-next35: user-facing operations docs must not teach dead imports.

Deleted faces (src.performance, src.audit, ...) must not be presented as
importable in docs/operations/*.md or docs/quickstart.md, and every
``from src...`` / ``import src...`` example there must resolve to a real
module/package in the tree.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "docs" / "quickstart.md"] + sorted(
    (ROOT / "docs" / "operations").glob("*.md")
)
IMPORT_RE = re.compile(r"^(?:from|import)\s+(src(?:\.[\w]+)*)", re.M)
DEAD_CLAIM_RE = re.compile(
    r"src\.(?:performance|audit|datasets|storage|feedback|errors|core|"
    r"pipelines|identity|mlops|monitoring|sre|prompt_cache|"
    r"feature_store|experiment_tracker|compliance|cost)\b[^\n]*"
    r"(?:仍可\s*import|can (?:still )?be imported|is importable)"
)


def _resolves(mod):
    parts = mod.split(".")
    p = ROOT.joinpath(*parts)
    return p.with_suffix(".py").is_file() or (p / "__init__.py").is_file()


def test_operations_docs_src_imports_resolve():
    bad = []
    for doc in DOCS:
        for mod in IMPORT_RE.findall(doc.read_text(encoding="utf-8")):
            if not _resolves(mod):
                bad.append(f"{doc.name}:{mod}")
    assert not bad, f"dead src imports in user docs: {bad}"


def test_operations_docs_do_not_claim_deleted_modules_importable():
    bad = []
    for doc in DOCS:
        for m in DEAD_CLAIM_RE.finditer(doc.read_text(encoding="utf-8")):
            bad.append(f"{doc.name}:{m.group(0)}")
    assert not bad, f"deleted modules claimed importable: {bad}"
