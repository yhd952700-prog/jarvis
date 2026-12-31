"""ci-check-cluster-a25: cyclic/deep/huge shapes refuse, never
hang or crash the judgement (excerpt/wordpress clean_extra,
jsonl dump, rbac attr)."""
from src.common.excerpt_value import clean_extra as excerpt_clean
from src.common.jsonl_codec import dump_jsonl
from src.common.rbac_value import attr_value_or_none, condition_holds
from src.common.wordpress_value import clean_extra as wp_clean


def _cyclic():
    out = {"a": 1, "token": "x"}
    out["self"] = out
    return out


def _deep_dict(depth=3000):
    root = cur = {}
    for _ in range(depth):
        nxt = {}
        cur["a"] = nxt
        cur = nxt
    return root


def _deep_list(depth=3000):
    root = cur = []
    for _ in range(depth):
        nxt = []
        cur.append(nxt)
        cur = nxt
    return root


def test_clean_extra_cycle_refuses_not_hangs():
    assert excerpt_clean(_cyclic()) == {}
    assert wp_clean(_cyclic()) == {}
    shared = {"token": "x", "keep": 1}
    dag = {"x": shared, "y": shared}
    assert excerpt_clean(dag) == {"x": {"keep": 1},
                                   "y": {"keep": 1}}
    assert wp_clean({"u": "javascript:alert(1)", "ok": "hi"}) == {
        "u": "", "ok": "hi"}
    assert excerpt_clean({"nested": {"api_key": "k", "v": 2}}) == {
        "nested": {"v": 2}}


def test_dump_jsonl_deep_cyclic_dag_refuse_not_crash():
    assert dump_jsonl([_deep_list()]) is None
    cyc = []
    cyc.append(cyc)
    assert dump_jsonl([cyc]) is None
    node = {"v": 1}
    for _ in range(25):  # doubling DAG: expanded visits bounded
        node = {"l": node, "r": node}
    assert dump_jsonl([node]) is None
    assert dump_jsonl([{"x": float("inf")}]) is None
    try:
        import jsonlines  # noqa: F401
    except Exception:
        pass  # lib absent in scratch: benign path unverified here
    else:
        assert dump_jsonl([{"a": 1}, "s"]) == '{"a": 1}\n"s"\n'


def test_attr_huge_int_and_deep_list_refuse_not_crash():
    assert attr_value_or_none(10 ** 400) is None
    assert attr_value_or_none(-(10 ** 400)) is None
    assert attr_value_or_none(_deep_list()) is None
    assert attr_value_or_none([1, "a", True]) == [1, "a", True]
    assert attr_value_or_none(3) == 3
    assert attr_value_or_none(0.5) == 0.5
    assert condition_holds(10 ** 400, "eq", 10 ** 400) is False
    assert condition_holds(10 ** 400, "gt", 1) is False
    assert condition_holds(2, "gt", 1) is True
