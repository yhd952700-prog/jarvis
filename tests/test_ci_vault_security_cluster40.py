"""vault/security cluster40: __all__ == public surface census guard.

Static counting audit (2026-12-31): leak_scan's __all__ already equals
its full public top-level surface (19 names), but redaction's listed
only 16 of 33 public names. The 17 missing included four functions with
live external callers (find_labelled_pii_spans and normalize_pii_text
from src/knowledge/pii.py, judgement_scope and memoised_judgement from
the *_value judgement faces) plus 13 placeholder constants, while two
sibling placeholders (EMAIL_PLACEHOLDER, POLICY_ID_PLACEHOLDER) were
exported -- exported-if-used for some, silent omission for others, so
star imports, re-exports and API listings understated the real surface.
This guard pins __all__ to the measured public surface of both mirror
modules generically (no name list), with census floors so deleting
public names cannot shrink it green.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Census floors measured 2026-12-31.
MIN_PUBLIC = {"redaction": 33, "leak_scan": 19}


def _surface(module):
    tree = ast.parse((ROOT / "src" / "common" / f"{module}.py").read_text())
    public, exported, version = set(), None, None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                public.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if not isinstance(target, ast.Name):
                    continue
                if target.id == "__all__":
                    exported = ast.literal_eval(node.value)
                elif not target.id.startswith("_"):
                    public.add(target.id)
                    if target.id == "REDACTION_VERSION":
                        version = ast.literal_eval(node.value)
    return public, exported, version


def test_all_equals_public_surface():
    for module, floor in MIN_PUBLIC.items():
        public, exported, _ = _surface(module)
        assert exported is not None, module
        assert len(exported) == len(set(exported)), (module, "duplicate __all__")
        assert len(public) >= floor, (module, sorted(public))
        assert set(exported) == public, (
            module,
            "missing from __all__",
            sorted(public - set(exported)),
            "not defined",
            sorted(set(exported) - public),
        )


def test_redaction_version_pin():
    _, _, version = _surface("redaction")
    assert version == "58"
