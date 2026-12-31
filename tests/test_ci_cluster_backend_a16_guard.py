"""Backend A16 guard: network response bodies are read with a cap.

Sibling faces already cap (evidence_chain 2 MiB, rss_monitor 5 MiB,
preview_server 4 MiB, evaluation probe 1 MiB); nine reads in seven
backend files still called ``response.read()`` unbounded, so a hostile
or broken endpoint could stream an arbitrary body into memory (socket
timeout bounds each recv, not total size).  ``src/integrations`` was excluded here as its own batch and capped by
A17, so this guard now covers it too; ``src/common``/``src/dual_engine``
are judgement territory.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = ("src/common/", "src/dual_engine/")
CAPPED_FILES = (
    "src/knowledge/embedding.py",
    "src/ai/web_research.py",
    "src/ai/tools/oss_tools.py",
    "src/cli/status_commands.py",
    "src/ai/sensitive_routing.py",
    "src/upgrade/startup_probe.py",
)


def _bare_response_reads(path):
    tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    hits = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "read"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in ("response", "resp", "exc", "r", "e")
                and not node.args and not node.keywords):
            hits.append(node.lineno)
    return hits


def test_no_unbounded_response_reads_in_backend_src():
    offenders = {}
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(EXCLUDED):
            continue
        hits = _bare_response_reads(path)
        if hits:
            offenders[rel] = hits
    assert offenders == {}, offenders


def test_capped_files_keep_capped_reads():
    for rel in CAPPED_FILES:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert ".read(" in text and "1024" in text, rel
        assert _bare_response_reads(ROOT / rel) == [], rel
