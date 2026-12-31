"""cluster41: private-name imports of the vault mirrors stay a closed set.

Static census (no probe construction): 30 modules import the private
judgements ``_is_secret_key`` / ``_is_pii_key`` from redaction, so they
are de-facto public API.  They now have public aliases in ``__all__``;
this guard pins that no *other* private name leaks out of either mirror
module into src importers, and that the aliases are the same objects.
"""
import ast
from pathlib import Path

from src.common import leak_scan, redaction

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_PRIVATE = {"_is_secret_key", "_is_pii_key"}


def _private_imports():
    found = set()
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "redaction" not in text and "leak_scan" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ImportFrom) and node.module and (
                node.module.endswith("redaction")
                or node.module.endswith("leak_scan")
            ):
                found.update(
                    a.name for a in node.names if a.name.startswith("_")
                )
    return found


def test_private_imports_are_closed_set():
    assert _private_imports() <= ALLOWED_PRIVATE


def test_public_aliases_are_same_objects_and_exported():
    assert redaction.is_secret_key is redaction._is_secret_key
    assert redaction.is_pii_key is redaction._is_pii_key
    assert "is_secret_key" in redaction.__all__
    assert "is_pii_key" in redaction.__all__
    assert len(redaction.__all__) >= 35
    assert len(leak_scan.__all__) >= 19


def test_version_pin():
    assert redaction.REDACTION_VERSION == "58"
