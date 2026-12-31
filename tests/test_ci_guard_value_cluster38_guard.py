"""Guard: HTTP(S) schemes live once (cluster38).

Forty-five judgement faces spelled ("http", "https") inline
beside policy_value (one reversed); a scheme judged web-safe
in one slice could drift in the next if one copy changed.
Faces reference policy_value.HTTP_SCHEMES instead of
re-spelling the tuple. List/set spellings are copies too.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGET = ("http", "https")
FACES = {
    'airtable_value.py', 'asana_value.py', 'browser_value.py',
    'calendar_value.py', 'callback_value.py', 'catalog_value.py',
    'cli_value.py', 'cors_value.py', 'credential_value.py',
    'crm_value.py', 'diagnostics_value.py', 'download_value.py',
    'evidence_value.py', 'gitlab_value.py', 'http_value.py',
    'hub_value.py', 'installer_value.py', 'integration_value.py',
    'jira_value.py', 'link_header.py', 'mcp_value.py',
    'meta_value.py', 'minio_endpoint.py', 'monitor_value.py',
    'navigation_value.py', 'network_value.py', 'notice_value.py',
    'notion_value.py', 'open_value.py', 'origin_value.py',
    'pairing_value.py', 'pkce_value.py', 'preview_value.py',
    'probe_value.py', 'provider_value.py', 'proxy_value.py',
    'receipt_value.py', 'redirect_guard.py', 'research_value.py',
    'rss_value.py', 'social_value.py', 'tracing_value.py',
    'welcome_value.py', 'wordpress_value.py', 'zendesk_value.py',
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and sorted(vals) == sorted(TARGET)):
                hits.append(node.lineno)
    return hits


def test_no_literal_http_schemes_copies():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 45
    for name in sorted(FACES):
        text = (COMMON / name).read_text(encoding="utf-8")
        assert "HTTP_SCHEMES" in text, name
    policy = (COMMON / "policy_value.py").read_text(encoding="utf-8")
    tree = ast.parse(policy)
    values = [node.value for node in tree.body
              if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name)
                      and t.id == "HTTP_SCHEMES"
                      for t in node.targets)]
    assert len(values) == 1
    assert ast.literal_eval(values[0]) == TARGET
