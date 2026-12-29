"""B-19 196 候选 + legacy 面运行时调用观察（治理合并接管分片 A，2026-12-19）。

负测重点：原始路径 id/token、query、凭证头绝不落盘；非登记面零写入；
零调用清单以登记 ops 对账；重启（新 store 实例）计数不归零。
"""
from __future__ import annotations

import sqlite3

from src.observability.api_usage import (
    CANDIDATE_OP_EPOCHS,
    ApiUsageStore,
    caller_class,
    classify_template,
    registered_ops,
)


class _Route:
    def __init__(self, path, methods=("GET",)):
        self.path = path
        self.methods = set(methods)


def _scope(template):
    return {"route": _Route(template)}


def test_classify_candidate_and_legacy_boundaries():
    assert classify_template("/v1/a2a/settings")["group"] == "candidate196"
    assert classify_template("/v1/accounts/{principal}")["surface"] == "/v1/accounts"
    assert classify_template("/v1/spaces/{space_id}")["id"] == "B-01"
    assert classify_template("/v1/models/{model_id}") is None  # B23 deleted
    assert classify_template("/api/v2/model-hub/catalog/{model_id}") is None
    assert classify_template("/v1/connection-center/x") is None  # B-14 deleted 2026-12-23
    # api196 B片复核 2026-12-25：a2b router 已空、slack 入站已删，
    # 两组删净撤观察前缀。
    assert classify_template("/v1/a2b/delegate") is None
    assert classify_template("/v1/slack/events") is None
    # knowledge 正式面 search 不计数（旧 query 面已迁出 tests，
    # 批删后观察行同步撤）；candidate 观察以 retain 面为证。
    assert classify_template("/v1/knowledge/search") is None
    assert classify_template("/v1/team/members")["id"] == "B-17"
    assert classify_template("/v1/employees")["id"] == "B-17"
    # 前缀边界：model-hub 是权威面，不误计 legacy；chat 非登记面。
    assert classify_template("/v1/model-hub/providers") is None
    assert classify_template("/v1/chat") is None
    assert classify_template("/v1/a2aevil") is None
    assert classify_template(None) is None
    assert classify_template("relative") is None


def test_candidate_observed_search_not_counted(tmp_path):
    # 真跑证据：candidate 调用落计数，正式面 search 零写入。
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.record("GET", _scope("/v1/a2a/settings"), 200,
                        {"user-agent": "Mozilla/5.0"})
    assert not store.record("POST", _scope("/v1/knowledge/search"), 200,
                            {"user-agent": "Mozilla/5.0"})
    snap = store.snapshot(
        candidate_ops=[("GET", "/v1/a2a/settings")], legacy_ops=[])
    assert snap["total_calls"] == 1
    assert snap["candidate196"]["called_ops"] == 1
    assert snap["candidate196"]["zero_call_ops"] == []


def test_caller_class_coarse_only():
    assert caller_class({"x-jarvis-client": "node-sidecar"}) == "sidecar"
    assert caller_class({"user-agent": "Mozilla/5.0 Chrome"}) == "browser"
    assert caller_class({"user-agent": "curl/8.0"}) == "automation"
    assert caller_class({}) == "unknown"
    assert caller_class(None) == "unknown"


def test_record_counts_and_zero_call_snapshot(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.record("GET", _scope("/v1/a2a/settings"), 200,
                        {"user-agent": "Mozilla/5.0"})
    assert store.record("GET", _scope("/v1/a2a/settings"), 500,
                        {"x-jarvis-client": "node-sidecar"})
    assert store.record("POST", _scope("/v1/spaces"), 201, {})
    # 非登记面零写入
    assert not store.record("POST", _scope("/v1/chat"), 200, {})
    # 第二十六批登记完整性：epoch 6 面全登记 gate 才有效、零调用才列
    epoch6 = sorted(CANDIDATE_OP_EPOCHS)
    snap = store.snapshot(
        candidate_ops=[("GET", "/v1/a2a/settings"),
                       ("PUT", "/v1/a2a/settings"),
                       ("GET", "/v1/a2a/notifications")] + epoch6,
        legacy_ops=[("POST", "/v1/spaces"), ("GET", "/v1/spaces")],
    )
    assert snap["total_calls"] == 3
    assert snap["candidate196"]["registered_ops"] == 9
    assert snap["candidate196"]["called_ops"] == 1
    assert snap["candidate196"]["total_calls"] == 2
    assert snap["candidate196"]["zero_call_ops"] == (
        [{"method": "GET", "template": "/v1/a2a/notifications"}]
        + [{"method": m, "template": tpl} for m, tpl in epoch6]
        + [{"method": "PUT", "template": "/v1/a2a/settings"}])
    assert snap["legacy_surfaces"]["/v1/spaces"]["total_calls"] == 1
    assert "/v1/models" not in snap["legacy_surfaces"]  # B23 deregistered
    assert snap["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]
    op = [o for o in snap["ops"] if o["template"] == "/v1/a2a/settings"][0]
    assert op["count"] == 2
    assert op["by_status"] == {"2xx": 1, "5xx": 1}
    assert op["by_caller"] == {"browser": 1, "sidecar": 1}
    assert snap["observation_started_at"] is not None
    assert "Hughes" in snap["deletion_gate"]


def test_no_sensitive_material_persisted(tmp_path):
    db = tmp_path / "usage.db"
    store = ApiUsageStore(str(db))
    store.record(
        "GET", _scope("/v1/a2a/notifications/{notice_id}"), 200,
        {"authorization": "Bearer SECRET-TOKEN-XYZ",
         "user-agent": "Mozilla/5.0 SECRET-UA",
         "cookie": "session=SECRET-COOKIE"})
    raw = db.read_bytes()
    for secret in (b"SECRET-TOKEN-XYZ", b"SECRET-UA", b"SECRET-COOKIE",
                   b"Bearer", b"authorization", b"cookie"):
        assert secret not in raw, secret
    conn = sqlite3.connect(str(db))
    cols = [r[1] for r in conn.execute("PRAGMA table_info(api_usage_counts)")]
    assert cols == ["method", "template", "status_class", "caller_class",
                    "group_name", "surface", "count", "first_seen", "last_seen"]


def test_counts_survive_restart(tmp_path):
    db = str(tmp_path / "usage.db")
    ApiUsageStore(db).record("GET", _scope("/v1/spaces"), 200, {})
    snap = ApiUsageStore(db).snapshot(legacy_ops=[("GET", "/v1/spaces")])
    assert snap["legacy_surfaces"]["/v1/spaces"]["total_calls"] == 1
    assert snap["legacy_zero_call_ops"] == []


def test_registered_ops_enumeration():
    routes = [_Route("/v1/a2a/settings", ("GET", "PUT", "HEAD")),
              _Route("/v1/spaces", ("GET", "POST")),
              _Route("/v1/chat", ("POST",))]
    candidate, legacy = registered_ops(routes)
    assert candidate == [("GET", "/v1/a2a/settings"),
                         ("PUT", "/v1/a2a/settings")]
    assert legacy == [("GET", "/v1/spaces"), ("POST", "/v1/spaces")]


def test_record_fail_open_on_unwritable_db(tmp_path):
    # 父路径是文件 -> 建库必失败；record 永不抛错，dropped 暴露。
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    store = ApiUsageStore(str(blocker / "usage.db"))
    assert store.record("GET", _scope("/v1/a2a/settings"), 200, {}) is False
    assert store._dropped == 1


def test_admin_endpoint_registered_with_admin_dependency():
    from src.gateway.observability import router
    from src.gateway.policy import require_admin_principal

    matches = [r for r in router.routes
               if getattr(r, "path", "") == "/v1/observability/api-usage"]
    assert len(matches) == 1
    assert "GET" in matches[0].methods
    deps = [d.call for d in matches[0].dependant.dependencies]
    assert require_admin_principal in deps


def test_candidate_routers_marked_deprecated_not_deleted():
    # 196 观察标记：router 级 deprecated=True，保留路由仍在；
    # slack webhook 面已随遗留清理批5 删除（Hughes 批准），模块不存在。
    import importlib.util

    from src.gateway import a2a, a2b

    assert a2a.router.routes, "/v1/a2a"
    assert all(getattr(r, "deprecated", True) for r in a2a.router.routes)
    # a2b 网关面只剩 delegate 一条，已随批5 删除：router 为空（模块
    # 进程内函数保留），空挂载不产生任何 op。
    assert a2b.router.routes == []
    assert importlib.util.find_spec("src.gateway.slack") is None


def test_registered_ops_expands_included_router_wrapper():
    # FastAPI 惰性 include_router: wrapper 无 path，子路由带完整前缀。
    class _Router:
        routes = [_Route("/v1/a2a/settings", ("GET",)),
                  _Route("/v1/team/members", ("GET",))]

    class _Included:
        path = ""
        original_router = _Router()

    candidate, legacy = registered_ops([_Included()])
    assert candidate == [("GET", "/v1/a2a/settings")]
    assert legacy == [("GET", "/v1/team/members")]


def test_start_observation_creates_db_and_clock_without_traffic(tmp_path):
    # 2026-12-20 分片 A：时钟须启动即走，不等首个登记面请求。
    import os
    import time

    db = tmp_path / "usage.db"
    store = ApiUsageStore(str(db))
    assert not db.exists()
    before = time.time()
    assert store.start() is True
    assert db.exists()
    snap = store.snapshot([], [])
    assert before <= snap["observation_started_at"] <= time.time()
    assert snap["total_calls"] == 0
    # 重启（新实例）不重置起点
    store2 = ApiUsageStore(str(db))
    assert store2.start() is True
    assert store2.snapshot([], [])["observation_started_at"] == \
        snap["observation_started_at"]
    assert os.path.getsize(db) > 0


def test_start_observation_fail_open(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    store = ApiUsageStore(str(blocker / "usage.db"))
    assert store.start() is False
    assert store._dropped == 1


def test_candidate_prefixes_cover_openapi_deprecated_ops():
    # 2026-12-25 C 片对账守卫 + 2026-12-29 非 196 单列面纳入：
    # openapi.yaml deprecated ops 必须全被 CANDIDATE_PREFIXES 观察；
    # 每条前缀至少对应一在位 op（a2b/distill/slack 删净后撤前缀，
    # 防死前缀与漏观察再漂移）；selfmod 正式面不进观察。
    from pathlib import Path

    import yaml

    from src.observability.api_usage import CANDIDATE_PREFIXES

    repo = Path(__file__).resolve().parents[2]
    doc = yaml.safe_load((repo / "openapi.yaml").read_text(encoding="utf-8"))
    methods = {"get", "post", "put", "patch", "delete"}
    ops = {
        (m.upper(), p): bool(op.get("deprecated"))
        for p, item in (doc.get("paths") or {}).items()
        if isinstance(item, dict)
        for m, op in item.items()
        if m in methods and isinstance(op, dict)
    }
    deprecated = {x for x, d in ops.items() if d}
    assert ("POST", "/v1/knowledge/search") not in deprecated
    assert deprecated, "deprecated 面不应为空"
    for method, path in sorted(deprecated):
        info = classify_template(path)
        assert info is not None and info["group"] == "candidate196", (
            method, path)
    for prefix in CANDIDATE_PREFIXES:
        assert any(
            p == prefix or p.startswith(prefix + "/") for _, p in ops
        ), f"死前缀 {prefix}：组内 ops 已删净须撤登记"
    assert classify_template("/v1/selfmod/proposals") is None
    assert classify_template("/v1/a2b/delegate") is None
    assert classify_template("/v1/distill/examples") is None
    assert classify_template("/v1/slack/events") is None


def test_deletion_gate_wording_accelerated(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    gate = store.snapshot([], [])["deletion_gate"]
    assert "十查" in gate and "Hughes 一次批准" in gate
    assert "不构成删除授权" in gate
