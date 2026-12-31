"""Guard: HTTP(S) scheme pair lives once, whole src tree (cluster42).

Cluster38 consolidated the ("http", "https") literal inside
src/common (45 judgement faces), but twenty-two copies in
nineteen faces outside src/common kept spelling the pair inline
(net_guard, providers, gateway models, SSRF/phishing/platform
gates, allowed_schemes callers; two reversed, one list form).
One copy drifting (ws/ftp creeping in, https dropped) would
judge the same URL web-safe in one slice and refused in the
next. Faces reference policy_value.HTTP_SCHEMES instead; the
("http://", "https://") prefix pair is a different judgement
and stays separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGET = ("http", "https")
FACES = {
    "src/ai/net_guard.py",
    "src/ai/providers.py",
    "src/ai/rss_monitor.py",
    "src/ai/sensitive_routing.py",
    "src/ai/tools/browser_tools.py",
    "src/ai/tools/oss_tools.py",
    "src/documents/har_job.py",
    "src/documents/shortcut_job.py",
    "src/gateway/models.py",
    "src/integrations/base_adapter.py",
    "src/integrations/enterprise_apps.py",
    "src/kernels/audit/trusted_timestamp.py",
    "src/model_hub/oauth.py",
    "src/model_hub/weights.py",
    "src/security/input_sanitizer.py",
    "src/security/phishing.py",
    "src/security/platform20.py",
    "src/sync/service.py",
    "src/tech_ops/api_debug.py",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts) == 2
                    and sorted(vals) == sorted(TARGET)):
                hits.append(node.lineno)
    return hits


def test_no_literal_http_scheme_copies_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        if path == SRC / "common" / "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(
                f"{path.relative_to(ROOT)}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 19
    for name in sorted(FACES):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert "HTTP_SCHEMES" in src, name


def test_authority_value():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    for node in tree.body:
        if (isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name)
                        and t.id == "HTTP_SCHEMES"
                        for t in node.targets)):
            assert ast.literal_eval(node.value) == TARGET
            return
    raise AssertionError("HTTP_SCHEMES missing")
