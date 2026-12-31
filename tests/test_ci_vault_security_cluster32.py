"""cluster32: three-mirror structural audit.

The evasion tables are deliberately duplicated between redaction and
leak_scan (independent implementations), so drift is silent: leak_scan's
_CONFUSABLES lacked the 13 Greek capitals redaction folds, and a stale
REDACTION_VERSION pin ("33") survived twenty version bumps. Pin the
mirrors equal by AST and every version pin in tests/ to the live value.
"""
import ast
import re
from pathlib import Path

from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

ROOT = Path(__file__).resolve().parents[1]
V = "Ab3dEf7Gh9Jk2Mn5"


def _literal_consts(path):
    out = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except Exception:
                pass
    return out


def test_mirrored_evasion_tables_identical():
    red = _literal_consts(ROOT / "src/common/redaction.py")
    leak = _literal_consts(ROOT / "src/common/leak_scan.py")
    for name in ("_CONFUSABLES", "_CRED_LABEL_CANON", "_LEET"):
        assert red[name] == leak[name], name


def test_greek_capital_evasion_seen_by_all_faces():
    for s in (f"P\u0391SSWORD: {V}", f"T\u039fKEN: {V}",
              f"S\u0395CRET={V}"):
        assert V not in redact_text(s), s
        assert leak_violations(s), s
        assert total_hits(scan_text(s)), s


def test_every_version_pin_matches_live_version():
    pins = {}
    for path in (ROOT / "tests").rglob("test_*.py"):
        for m in re.finditer(r'REDACTION_VERSION == "(\d+)"',
                             path.read_text(encoding="utf-8",
                                            errors="ignore")):
            pins.setdefault(m.group(1), []).append(path.name)
    assert set(pins) == {REDACTION_VERSION}, pins
