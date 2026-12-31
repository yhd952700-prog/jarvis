"""Guard: HTTP(S) scheme prefixes live once, whole src tree (45).

Cluster38/42 aliased the ("http", "https") scheme pair to
policy_value.HTTP_SCHEMES, but fifteen faces kept spelling the
startswith prefix pair ("http://", "https://") inline (four
reversed: confluence/crm/wordpress/zendesk). One copy drifting
(ws:// creeping in, https:// dropped) would judge the same URL
web-safe in one slice and refuse it in the next. Faces reference
policy_value.HTTP_SCHEME_PREFIXES directly; startswith semantics
unchanged. Superset tuples carrying extra schemes (//, data:,
mailto:, javascript:) are different judgements and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGET = ("http://", "https://")
FACES = {
    "src/ai/model_config.py",
    "src/ai/net_guard.py",
    "src/common/confluence_value.py",
    "src/common/crm_value.py",
    "src/common/device_value.py",
    "src/common/embedding_value.py",
    "src/common/output_value.py",
    "src/common/schema_value.py",
    "src/common/wordpress_value.py",
    "src/common/zendesk_value.py",
    "src/gateway/a3s.py",
    "src/integrations/connection_center.py",
    "src/kernels/retention/archival.py",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and tuple(sorted(vals)) == tuple(sorted(TARGET))):
                hits.append(node.lineno)
    return hits


def test_no_literal_http_prefix_copies_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        if rel == "src/common/policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{rel}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 13
    for name in sorted(FACES):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert "HTTP_SCHEME_PREFIXES" in src, name
        assert "policy_value import" in src, name


def test_authority_value():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    found = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id == "HTTP_SCHEME_PREFIXES":
            found = ast.literal_eval(node.value)
    assert tuple(found) == TARGET
    # startswith semantics the faces relied on, both orders same
    assert "https://example.com".startswith(found)
    assert "http://example.com".startswith(found)
    assert not "ws://example.com".startswith(found)
    assert not "https:example.com".startswith(found)
