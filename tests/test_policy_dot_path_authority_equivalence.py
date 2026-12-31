"""Policy dot-path traversal delegates to the jsonpointer sole authority.

Global-expansion batch 15 shard B: ``PolicyCondition._get_nested`` was a
fourth hand-written ``split(".")`` traversal (after pipelines x2 and
workflow, converged in batch 14 onto ``src.common.dot_path`` /
jsonpointer RFC 6901). Worse, its non-dict branch used
``hasattr``/``getattr``, so a condition path like ``a.__class__`` or
``a.upper`` resolved against scalar values and ``EXISTS`` matched --
attribute leakage in a policy decision point. Contexts are typed
``Dict[str, Any]`` and every production caller passes plain dicts, so
traversal is dict-only through the single dot_path exit; object
attributes, dunders and methods fail closed as missing.

Preserved contract (probed on the old implementation): nested dict
lookup, empty segment is a literal ``""`` key, keys containing ``/`` or
``~`` match literally, present ``None`` and missing both read as
``None`` (EXISTS false), list indices do not traverse, ``$path``
references resolve the same way, and ``missing_operands`` names
unresolvable paths.
"""

from __future__ import annotations

import pytest

from src.kernels.policy import PolicyCondition, PolicyOperator as Op


def _exists(attr, ctx):
    return PolicyCondition(attr, Op.EXISTS, True).evaluate(ctx)


def _eq(attr, ctx, value):
    return PolicyCondition(attr, Op.EQ, value).evaluate(ctx)


# -- preserved equivalence -------------------------------------------------

@pytest.mark.parametrize(
    "attr,ctx,expected",
    [
        ("a", {"a": 1}, True),
        ("a.b", {"a": {"b": 1}}, True),
        ("a.b.c", {"a": {"b": {"c": 0}}}, True),  # falsy present value exists
        ("a.b", {"a": {"b": None}}, False),  # present None == missing
        ("a.b", {"a": {}}, False),
        ("a.b", {}, False),
        ("a.", {"a": {"": 5}}, True),  # empty segment is a literal key
        (".a", {"": {"a": 5}}, True),
        ("", {"": 5}, False),  # abac-check: empty attribute is
        # garbage, never satisfies (empty segment in a non-empty
        # path above still reads the literal "" key)
        ("a.b/c", {"a": {"b/c": 7}}, True),  # / in key is literal
        ("a.b~c", {"a": {"b~c": 7}}, True),  # ~ in key is literal
        ("a.0", {"a": [10, 20]}, False),  # lists do not traverse
        ("a.b", {"a": "scalar"}, False),
        ("a.b", {"a": None}, False),
    ],
)
def test_exists_equivalence(attr, ctx, expected):
    assert _exists(attr, ctx) is expected


def test_eq_and_dollar_reference_equivalence():
    ctx = {"agent": {"scope": 3}, "action": {"required_scope": 5}}
    assert _eq("agent.scope", ctx, 3)
    assert not _eq("agent.scope", ctx, 5)
    assert PolicyCondition(
        "agent.scope", Op.LT, "$action.required_scope"
    ).evaluate(ctx)
    assert not PolicyCondition(
        "agent.scope", Op.LT, "$action.missing"
    ).evaluate(ctx)


def test_missing_operands_equivalence():
    cond = PolicyCondition("a.b", Op.EQ, "$c.d")
    assert cond.missing_operands({"a": {"b": 1}, "c": {"d": 2}}) == []
    assert cond.missing_operands({}) == ["a.b", "c.d"]
    # EXISTS asserts presence; absence is its normal input, not missing.
    assert PolicyCondition("a.b", Op.EXISTS, True).missing_operands({}) == []


def test_defaultdict_missing_key_not_inserted():
    from collections import defaultdict

    ctx = {"a": defaultdict(int, {"b": 1})}
    assert not _exists("a.zzz", ctx)
    assert "zzz" not in ctx["a"]


# -- fail-closed tightening (old getattr leakage) --------------------------

@pytest.mark.parametrize(
    "attr",
    ["a.__class__", "a.upper", "a.__len__", "a.encode"],
)
def test_scalar_attributes_do_not_resolve(attr):
    assert not _exists(attr, {"a": "x"})


def test_object_attributes_do_not_resolve():
    class Holder:
        tier = "gold"

    assert not _eq("a.tier", {"a": Holder()}, "gold")
    assert not _exists("a.tier", {"a": Holder()})


def test_dunder_path_reported_missing():
    cond = PolicyCondition("a.__class__", Op.EQ, "x")
    assert cond.missing_operands({"a": "x"}) == ["a.__class__"]


def test_handwritten_traversal_deleted():
    """The policy module must delegate, not re-implement split traversal."""
    import inspect

    import src.kernels.policy as policy

    source = inspect.getsource(policy.PolicyCondition._get_nested)
    assert "resolve_dot_path" in source
    assert "getattr(" not in source
    assert ".split(" not in source
