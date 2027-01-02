"""Lint/Security cluster37 guard (CI 52920303145).

Linting flake8 src E/F/W and Security Scan gitleaks (13 findings) were
the two named reds. The gitleaks findings were clearly-fake fixtures
whose line-based baseline fingerprints had drifted; they are now
exact-value anchored allowlist entries. This guard pins that those
entries stay anchored (a broad regex would silently swallow real
leaks) and that the named flake8 files keep PEP8 blank-line shape.
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NAMED = [
    "src/gateway/space_guard.py",
    "src/intelligence/_common.py",
    "src/intelligence/decision.py",
    "src/intelligence/evaluate_plan.py",
    "src/intelligence/recommend_intent.py",
]


def test_gitleaks_cluster37_allowlist_entries_are_exact_anchored():
    toml = (ROOT / ".gitleaks.toml").read_text(encoding="utf-8")
    marker = "ci-lint-security-cluster37"
    assert marker in toml
    block = toml.split(marker, 1)[1]
    # CI 53233898245: an entry containing "]" (AK[I]A...) truncated the
    # old split("]") parse to 1 entry; the array closes with "]" at
    # line start, entries never contain a newline.
    entries = re.findall(r"'''([^']+)'''", block.split("\n]", 1)[0])
    assert len(entries) >= 12, entries
    for entry in entries:
        assert entry.startswith("^") and entry.endswith("$"), entry
        assert ".*" not in entry and ".+" not in entry, entry


def test_named_flake8_files_blank_line_shape():
    for rel in NAMED:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "\n\n\n\n" not in text, rel
        lines = text.split("\n")
        tree = ast.parse(text)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef)) and node.lineno > 2:
                start = min([d.lineno for d in node.decorator_list]
                            + [node.lineno])
                assert lines[start - 2] == "" and lines[start - 3] == "", \
                    (rel, start)
