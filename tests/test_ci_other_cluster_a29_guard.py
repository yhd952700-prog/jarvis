"""ci-other-cluster-a29 guard: three CI shard root causes.

1. election token judgement exact-type-rejected the canonical
   FencingToken (int subclass): no leader could ever be crowned
   (election/leader guard files, 15 CI failures).
2. exact_str_items rejected dict_keys, so image_format's known
   set read empty and every real format was "unknown" (ocr
   check file, 5 CI failures; fixed by ci-orphan-cluster38,
   pinned here so it cannot regress).
3. Six gateway faces alias-imported space gates, bypassing each
   face's require_space_context seam; valid spaces 404'd
   (life/tech-cluster gateway files).
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APIS = ("biz_api", "data_api", "intelligence_api", "life_api",
        "office_api", "tech_cluster_api")


def test_fencing_token_counts_as_token():
    from src.common.election_value import (
        acquire_verdict_or_none, token_int_or_none)
    from src.distribution.coordination import FencingToken

    assert token_int_or_none(FencingToken(7)) == 7
    assert token_int_or_none(7) == 7
    assert token_int_or_none(FencingToken(0)) is None
    assert token_int_or_none(True) is None
    assert token_int_or_none("7") is None
    assert acquire_verdict_or_none((True, FencingToken(7))) == (True, 7)


def test_exact_str_items_accepts_dict_keys():
    from src.common.policy_value import exact_str_items, exact_str_member
    from src.common.vision_value import allowed_formats_judged

    known = {"PNG": 1, "JPEG": 2}
    assert exact_str_items(known.keys()) == ("PNG", "JPEG")
    assert exact_str_member("PNG", known.keys()) is True
    allowed, unknown = allowed_formats_judged(
        {"PNG", "JPEG"}, known.keys())
    assert allowed == frozenset({"PNG", "JPEG"})
    assert unknown == []


def test_gateway_faces_bind_gates_to_own_require_seam():
    for name in APIS:
        src = (ROOT / f"src/gateway/{name}.py").read_text(
            encoding="utf-8")
        tree = ast.parse(src)
        assigns = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name):
                assigns[node.targets[0].id] = ast.dump(node.value)
        for gate, factory in (("_read_gate", "space_read_gate_for"),
                              ("_write_gate", "space_write_gate_for")):
            assert factory in assigns.get(gate, ""), (name, gate)
            assert "require_space_context" in assigns[gate], (name, gate)


def test_gate_factory_uses_bound_require(monkeypatch):
    from src.company_space.roles import SPACE_WRITE_ROLES
    from src.gateway import space_guard

    calls = []
    fake = lambda ctx, space_id, roles=None: calls.append(  # noqa: E731
        (ctx, space_id, roles))
    read = space_guard.space_read_gate_for(lambda: fake)
    write = space_guard.space_write_gate_for(lambda: fake)
    ctx = object()
    assert read(ctx, "s1") == "s1"
    assert write(ctx, "s1") == "s1"
    assert calls == [(ctx, "s1", None), (ctx, "s1", SPACE_WRITE_ROLES)]
