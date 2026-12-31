"""Backend A17 guard: integration adapter response reads are capped.

A16 capped backend ``src`` and excluded ``src/integrations`` as its own
batch; that batch found 33 unbounded reads in 14 adapter files (not the
17 estimated), while sibling adapters already cap (base_adapter 32 MiB,
discord/github 16 MiB, error bodies 1 MiB, token/webhook bodies 64 KiB).
A hostile or broken provider endpoint could stream an arbitrary body
into memory: socket timeout bounds each recv, not total size.  Success
bodies now read at most 16 MiB + 1 (truncation fails JSON decode in the
existing handlers, never silently parses), HTTPError bodies 1 MiB, and
the Slack webhook / OAuth token bodies 64 KiB.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPPED_FILES = (
    "src/integrations/brevo_adapter.py",
    "src/integrations/confluence_adapter.py",
    "src/integrations/connection_center.py",
    "src/integrations/hubspot_adapter.py",
    "src/integrations/jira_adapter.py",
    "src/integrations/linear_adapter.py",
    "src/integrations/monday_adapter.py",
    "src/integrations/notion_adapter.py",
    "src/integrations/salesforce_adapter.py",
    "src/integrations/shopify_adapter.py",
    "src/integrations/slack_adapter.py",
    "src/integrations/stripe_adapter.py",
    "src/integrations/wordpress_adapter.py",
    "src/integrations/zendesk_adapter.py",
)
RESPONSE_NAMES = ("response", "resp", "r", "e", "exc")


def _bare_response_reads(path):
    tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    hits = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "read"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in RESPONSE_NAMES
                and not node.args and not node.keywords):
            hits.append(node.lineno)
    return hits


def test_no_unbounded_response_reads_in_integrations():
    offenders = {}
    for path in sorted((ROOT / "src" / "integrations").rglob("*.py")):
        hits = _bare_response_reads(path)
        if hits:
            offenders[path.relative_to(ROOT).as_posix()] = hits
    assert offenders == {}, offenders


def test_capped_adapter_files_keep_capped_reads():
    for rel in CAPPED_FILES:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert ".read(" in text and ("1024" in text or "65536" in text), rel
        assert _bare_response_reads(ROOT / rel) == [], rel
