"""自研面清查分片 A 三面真替换等价/负测（2026-12-19）。

① 拓扑排序/环判定：goal_task_graph 手写 Kahn + 递归 DFS、
   pipelines 手写 Kahn×2 → 标准库 graphlib.TopologicalSorter
   单出口 src/common/topo_sort.py。探针旧缺陷：3000 深链
   has_cycle RecursionError；环时 remaining 为 set 非确定序；
   pipelines topological_order 环时静默返部分序。
② RFC 8288 Link 头：shopify 手写 split(",") + rel="next" 子串
   → requests.utils.parse_header_links（Apache-2.0，锁 2.34.2
   已直接声明）单出口 src/common/link_header.py。探针旧缺陷：
   URL 含逗号 / unquoted rel / 多值 rel 三式全漏检返 None。
③ 严格 semver：upgrade/release_record 手写正则 → packaging.Version
   （Apache-2.0 OR BSD-2-Clause，锁 26.3 已直接声明）单出口
   src/common/semver.py，规范形等值门保 MAJOR.MINOR.PATCH
   无前导零契约（packaging 裸用会放行 01.2.3/v1.2.3/1.2/rc）。
"""

from __future__ import annotations

import random
from pathlib import Path

import pytest

from src.common.link_header import (
    LinkHeaderError,
    link_query_param,
    link_url_for_rel,
    parse_link_header,
)
from src.common.semver import SemverError, parse_semver
from src.common.topo_sort import (
    TopoCycleError,
    has_cycle,
    topological_order,
    topological_order_best_effort,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _src(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------------- ① topo


def test_graphlib_is_sole_topo_authority() -> None:
    common = _src("src/common/topo_sort.py")
    assert "graphlib" in common and "TopologicalSorter" in common
    goal = _src("src/ai/goal_task_graph.py")
    assert "src.common.topo_sort" in goal
    assert "def dfs" not in goal and "in_degree" not in goal
    pipe = _src("src/pipelines/base.py")
    assert "src.common.topo_sort" in pipe
    assert "in_degree" not in pipe


def test_topo_order_respects_dependencies_random_dags() -> None:
    rng = random.Random(20261219)
    for _ in range(60):
        n = rng.randint(0, 40)
        nodes = [f"n{i}" for i in range(n)]
        preds = {
            node: [f"n{j}" for j in range(i) if rng.random() < 0.15]
            for i, node in enumerate(nodes)
        }
        shuffled = nodes[:]
        rng.shuffle(shuffled)
        order = topological_order(shuffled, preds)
        assert sorted(order) == sorted(nodes)
        pos = {node: i for i, node in enumerate(order)}
        for node, deps in preds.items():
            for dep in deps:
                assert pos[dep] < pos[node]
        assert has_cycle(shuffled, preds) is False
        # 确定性：同输入同输出
        assert topological_order(shuffled, preds) == order


def test_topo_cycle_fail_closed_and_best_effort() -> None:
    preds = {"a": ["b"], "b": ["a"], "c": ["a"], "d": []}
    assert has_cycle(["a", "b", "c", "d"], preds) is True
    with pytest.raises(TopoCycleError):
        topological_order(["a", "b", "c", "d"], preds)
    # best-effort：无环前缀在前，环+依赖环者在后且按输入序确定
    assert topological_order_best_effort(["a", "b", "c", "d"], preds) == [
        "d",
        "a",
        "b",
        "c",
    ]
    assert has_cycle(["a"], {"a": ["a"]}) is True  # 自环


def test_topo_deep_chain_no_recursion() -> None:
    nodes = [f"t{i}" for i in range(3000)]
    preds = {nodes[i]: [nodes[i - 1]] if i else [] for i in range(3000)}
    assert has_cycle(nodes, preds) is False
    assert topological_order(nodes, preds) == nodes


def test_topo_shape_fail_closed() -> None:
    # 同节点重复且依赖一致按同一节点收敛（goal 旧契约）
    assert topological_order(["a", "a"], {"a": []}) == ["a"]
    with pytest.raises(ValueError):
        topological_order([1], {})  # 非 str 节点
    # 外部依赖（不在节点集）按 goal 旧契约忽略
    assert topological_order(["a"], {"a": ["external"]}) == ["a"]
    assert topological_order([], {}) == []


def test_goal_and_pipeline_faces_delegate() -> None:
    from src.ai.goal_task_graph import GoalTaskGraph, TaskNode

    graph = GoalTaskGraph.__new__(GoalTaskGraph)
    graph.tasks = {}
    tasks = [
        TaskNode(id=f"t{i}", description="x", depends_on=[f"t{i-1}"] if i else [])
        for i in range(3000)
    ]
    for task in tasks:
        graph.tasks[task.id] = task
    assert graph.has_cycle(tasks) is False  # 旧面此处 RecursionError
    assert [t.id for t in graph.get_execution_order(tasks)] == [
        t.id for t in tasks
    ]

    from src.pipelines.base import Pipeline, PipelineStage

    class NoOp(PipelineStage):
        def process(self, data, context):
            return data

    pipe = Pipeline(name="topo")
    pipe.add_stage(NoOp(name="a"))
    pipe.add_stage(NoOp(name="b"), after=["a"])
    pipe.add_stage(NoOp(name="c"), after=["a"])
    pipe.add_stage(NoOp(name="d"), after=["b", "c"])
    order = pipe.topological_order()
    assert order.index("a") < order.index("b") < order.index("d")
    assert order.index("c") < order.index("d")
    with pytest.raises(ValueError, match="Cycle"):
        pipe.connect("d", "a")


# ---------------------------------------------------------------- ② Link


def test_httpx_is_sole_link_header_authority() -> None:
    common = _src("src/common/link_header.py")
    assert "httpx.Response" in common
    assert "from requests" not in common
    shopify = _src("src/integrations/shopify_adapter.py")
    assert "src.common.link_header" in shopify
    assert 'rel="next"\' in part' not in shopify
    assert 'split(",")' not in shopify.split("_parse_link_header")[1][:600]


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        # 旧面已覆盖式（等价不回退）
        ('<https://x.test/p?page_info=abc>; rel="next"', "abc"),
        (
            '<https://x.test/p?page_info=abc>; rel="next", '
            '<https://x.test/p?page_info=zzz>; rel="previous"',
            "abc",
        ),
        ('<https://x.test/p?page_info=zzz>; rel="previous"', None),
        ("", None),
        # 旧面漏检式（探针实测返 None）
        ('<https://x.test/p?page_info=abc,def>; rel="next"', "abc,def"),
        ("<https://x.test/p?page_info=abc>; rel=next", "abc"),
        ('<https://x.test/p?page_info=abc>; rel="next previous"', "abc"),
        ('<https://x.test/p?page_info=abc>; rel="NEXT"', "abc"),
    ],
)
def test_link_query_param(header, expected) -> None:
    assert link_query_param(header, "next", "page_info") == expected


def test_link_header_fail_closed() -> None:
    with pytest.raises(LinkHeaderError):
        parse_link_header("garbage")  # 非 <url> 形不猜
    with pytest.raises(LinkHeaderError):
        parse_link_header(None)
    with pytest.raises(LinkHeaderError):
        parse_link_header("<https://x.test/>; rel=\"next\"\r\nInjected: 1")
    with pytest.raises(LinkHeaderError):
        parse_link_header("<https://x.test/" + "a" * 9000 + '>; rel="next"')
    assert parse_link_header("") == []
    assert link_url_for_rel('<https://x.test/p>; rel="next"', "next") == (
        "https://x.test/p"
    )


def test_shopify_face_delegates() -> None:
    from src.integrations.shopify_adapter import ShopifyAdapter

    parse = ShopifyAdapter._parse_link_header
    assert parse(None, '<https://x/p?page_info=abc,def>; rel="next"') == "abc,def"
    assert parse(None, "garbage") is None  # 坏头回既有 None 契约
    assert parse(None, "") is None


# ---------------------------------------------------------------- ③ semver


def test_packaging_is_sole_semver_authority() -> None:
    common = _src("src/common/semver.py")
    assert "packaging.version" in common
    record = _src("src/upgrade/release_record.py")
    assert "src.common.semver" in record
    assert "_SEMVER" not in record


@pytest.mark.parametrize(
    ("text", "expected"),
    [("2.0.0", (2, 0, 0)), ("0.0.1", (0, 0, 1)), ("10.20.30", (10, 20, 30)),
     (" 1.2.3 ", (1, 2, 3))],
)
def test_parse_semver_accepts(text, expected) -> None:
    assert parse_semver(text) == expected


@pytest.mark.parametrize(
    "text",
    ["01.2.3", "v1.2.3", "1.2", "1.2.3.4", "1.2.3rc1", "1!1.2.3",
     "1.2.3+local", "1.2.x", "", "1.2.3-", "１.2.3"],
)
def test_parse_semver_rejects_noncanonical(text) -> None:
    with pytest.raises(SemverError):
        parse_semver(text)


def test_release_record_face_keeps_contract() -> None:
    from src.upgrade.release_record import (
        ReleaseRecordError,
        bump_kind,
        parse_semver as record_parse,
    )

    assert record_parse("2.0.1") == (2, 0, 1)
    assert bump_kind("2.0.0", "2.0.1") == "PATCH"
    assert bump_kind("2.0.1", "2.1.0") == "MINOR"
    assert bump_kind("2.1.0", "3.0.0") == "MAJOR"
    with pytest.raises(ReleaseRecordError):
        bump_kind("2.0.0", "2.0.0")
    with pytest.raises(ReleaseRecordError):
        record_parse("01.2.3")
