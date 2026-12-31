"""ci-other-cluster-a10 guard: Space read/write gates single authority.

Six gateway *_api modules each copied _read_gate/_write_gate; a copy
that dropped SPACE_WRITE_ROLES would silently let viewers write.
Gates now live once in space_guard; the six faces bind them via
space_read_gate_for/space_write_gate_for to their own
require_space_context seam (ci-other-cluster-a29: alias-imported
gates bypassed that seam and 404'd valid spaces).
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APIS = ("biz_api", "data_api", "intelligence_api", "life_api",
        "office_api", "tech_cluster_api")


def _tree(rel):
    return ast.parse((ROOT / rel).read_text(encoding="utf-8"))


def test_no_gate_copies_in_api_faces():
    for name in APIS:
        tree = _tree(f"src/gateway/{name}.py")
        defs = {n.name for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert "_read_gate" not in defs, name
        assert "_write_gate" not in defs, name
        aliases = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "space_guard":
                for a in node.names:
                    aliases[a.asname or a.name] = a.name
        assert aliases.get("space_read_gate_for") == \
            "space_read_gate_for", name
        assert aliases.get("space_write_gate_for") == \
            "space_write_gate_for", name
        assert aliases.get("require_space_context") == \
            "require_space_context", name


def test_gate_behavior_write_requires_write_roles(monkeypatch):
    from src.company_space.roles import SPACE_WRITE_ROLES
    from src.gateway import space_guard

    calls = []
    monkeypatch.setattr(
        space_guard, "require_space_context",
        lambda ctx, space_id, roles=None: calls.append((ctx, space_id, roles)))
    ctx = object()
    assert space_guard.space_read_gate(ctx, "sp-1") == "sp-1"
    assert space_guard.space_write_gate(ctx, "sp-1") == "sp-1"
    assert calls == [(ctx, "sp-1", None), (ctx, "sp-1", SPACE_WRITE_ROLES)]
    assert "viewer" not in SPACE_WRITE_ROLES
