"""排序判定扫查（2026-12-26）：真缺陷先红后绿。

1. WebView2 版本目录字典序：99.x 排在 120.x 后面，误报旧版；
   非版本目录名（如 Setup）也会被当版本返回。
2. embedding provider index 重复/越界：向量与输入文本静默错位落库。
3. tool_calls delta index 混型（"1" 与 0）：sorted 混型 TypeError
   崩流；bool/float index 与 int 槽位别名合并。
4. 分页 ORDER BY 无唯一 tiebreaker：同时间戳行跨页顺序不确定，
   可重复/漏行（routines/workflow 四表/长期记忆）。
5. 通知 created_at 混型（存量数值 vs ISO 串）：sorted 崩。
6. episodic importance NaN：分数 NaN 占 top-k 槽位挤掉有效结果，
   lessons 排序任意。
"""

import math

import pytest


# ---------------------------------------------------------- native window
def test_webview2_version_numeric_order():
    from src.desktop.native_window import _latest_version_name

    assert _latest_version_name(
        ["99.0.1150.55", "120.0.2210.91", "Setup"]) == "120.0.2210.91"
    assert _latest_version_name(["Setup"]) is None
    assert _latest_version_name([]) is None


# -------------------------------------------------------------- embedding
def _embedder(monkeypatch, payload):
    from src.knowledge import embedding

    monkeypatch.setattr(embedding, "_post_json", lambda *a, **k: payload)
    return embedding.OpenAICompatibleEmbedder(
        model="m", base_url="http://x", api_key="k")


def test_embedding_duplicate_index_rejected(monkeypatch):
    from src.knowledge.embedding import EmbeddingUnavailableError

    emb = _embedder(monkeypatch, {"data": [
        {"index": 0, "embedding": [1.0]},
        {"index": 0, "embedding": [2.0]},
        {"index": 1, "embedding": [3.0]},
    ]})
    with pytest.raises(EmbeddingUnavailableError):
        emb.embed(["a", "b", "c"])


def test_embedding_out_of_range_index_rejected(monkeypatch):
    from src.knowledge.embedding import EmbeddingUnavailableError

    emb = _embedder(monkeypatch, {"data": [
        {"index": 5, "embedding": [1.0]},
        {"index": 6, "embedding": [2.0]},
    ]})
    with pytest.raises(EmbeddingUnavailableError):
        emb.embed(["a", "b"])


def test_embedding_reordered_index_aligned(monkeypatch):
    emb = _embedder(monkeypatch, {"data": [
        {"index": 1, "embedding": [2.0]},
        {"index": 0, "embedding": [1.0]},
    ]})
    assert emb.embed(["a", "b"]) == [[1.0], [2.0]]


# ------------------------------------------------------------- tool calls
def test_tool_call_delta_mixed_index_types():
    from src.ai.providers import _accumulate_tool_call_delta

    store = {}
    _accumulate_tool_call_delta(store, [
        {"index": 0, "id": "a", "function": {"name": "f", "arguments": "{}"}},
        {"index": "1", "id": "b", "function": {"name": "g", "arguments": "{}"}},
        {"index": True, "id": "x", "function": {"name": "bad"}},
        {"index": -1, "id": "y", "function": {"name": "bad2"}},
        {"index": "zz", "id": "z", "function": {"name": "bad3"}},
    ])
    # sorted 混型不崩；合法槽位 0/1，畸形 index 不建槽不别名
    assert sorted(store) == [0, 1]
    assert store[1]["id"] == "b"


# ------------------------------------------------------------- pagination
def test_routines_same_timestamp_pagination_deterministic(tmp_path):
    from src.tasks.routines import RoutineStore

    store = RoutineStore(str(tmp_path / "r.db"))
    for rid in ("r-a", "r-c", "r-b"):
        store._conn.execute(
            "INSERT INTO routines (routine_id, created_at, updated_at)"
            " VALUES (?, 100.0, 100.0)", (rid,))
        store._conn.execute(
            "INSERT INTO routine_runs (run_id, routine_id, started_at)"
            " VALUES (?, 'r-a', 100.0)", (f"run-{rid[-1]}",))
    store._conn.commit()
    page1 = [r["routine_id"] for r in store.list_routines(limit=2, offset=0)]
    page2 = [r["routine_id"] for r in store.list_routines(limit=2, offset=2)]
    assert page1 + page2 == ["r-c", "r-b", "r-a"]
    runs = [r["run_id"] for r in store.list_runs("r-a", limit=2, offset=0)]
    runs += [r["run_id"] for r in store.list_runs("r-a", limit=2, offset=2)]
    assert runs == ["run-c", "run-b", "run-a"]


def test_workflow_same_timestamp_pagination_deterministic(tmp_path):
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "w.db"))
    conn = store._connection()
    for suffix in ("a", "c", "b"):
        conn.execute(
            "INSERT INTO workflow_defs (def_id, name, definition_json,"
            " created_at, updated_at) VALUES (?, 'n', '{}', 100.0, 100.0)",
            (f"def-{suffix}",))
        conn.execute(
            "INSERT INTO workflow_runs (run_id, def_id, definition_json,"
            " status, created_at, updated_at)"
            " VALUES (?, 'def-a', '{}', 'done', 100.0, 100.0)",
            (f"run-{suffix}",))
        conn.execute(
            "INSERT INTO workflow_approvals (approval_id, run_id, step_id,"
            " node_id, def_id, created_at, updated_at)"
            " VALUES (?, 'run-a', 's', 'n', 'def-a', 100.0, 100.0)",
            (f"appr-{suffix}",))
        conn.execute(
            "INSERT INTO workflow_plans (plan_id, created_at, updated_at)"
            " VALUES (?, 100.0, 100.0)",
            (f"plan-{suffix}",))
    conn.commit()
    defs = [d["def_id"] for d in store.list_definitions(limit=2, offset=0)]
    defs += [d["def_id"] for d in store.list_definitions(limit=2, offset=2)]
    assert defs == ["def-c", "def-b", "def-a"]
    runs = [r["run_id"] for r in store.list_runs(limit=2, offset=0)]
    runs += [r["run_id"] for r in store.list_runs(limit=2, offset=2)]
    assert runs == ["run-c", "run-b", "run-a"]
    apprs = [a["approval_id"] for a in store.list_approvals(limit=2, offset=0)]
    apprs += [a["approval_id"] for a in store.list_approvals(limit=2, offset=2)]
    assert apprs == ["appr-c", "appr-b", "appr-a"]
    plans = [p["plan_id"] for p in store.list_plans(limit=2, offset=0)]
    plans += [p["plan_id"] for p in store.list_plans(limit=2, offset=2)]
    assert plans == ["plan-c", "plan-b", "plan-a"]


# ---------------------------------------------------------------- notices
def test_list_notices_mixed_created_at_types(monkeypatch):
    from src.gateway import a2a

    monkeypatch.setattr(a2a, "_load_notice_state", lambda: {"notifications": [
        {"id": "1", "owner": "u", "created_at": "2026-12-26T01:00:00+00:00"},
        {"id": "2", "owner": "u", "created_at": 1798300000.0},
        {"id": "3", "owner": "u"},
    ]})
    items = a2a.list_notices(owner="u")
    assert {n["id"] for n in items} == {"1", "2", "3"}


# --------------------------------------------------------------- episodic
def test_episodic_nan_importance_not_displace_valid():
    from src.ai.memory.episodic import EpisodeOutcome, EpisodicMemory

    mem = EpisodicMemory()
    bad = mem.start_episode("deploy service safely")
    mem.finish_episode(bad.id, EpisodeOutcome.SUCCESS,
                       lessons=["bad lesson"], importance=math.nan)
    good = mem.start_episode("deploy service safely")
    mem.finish_episode(good.id, EpisodeOutcome.SUCCESS,
                       lessons=["good lesson"], importance=0.9)
    results = mem.find_similar("deploy service safely", limit=1)
    assert [ep.id for ep in results] == [good.id]
    lessons = mem.get_all_lessons()
    assert lessons[0][0] == "good lesson"
    assert all(math.isfinite(score) for _lesson, score in lessons)
