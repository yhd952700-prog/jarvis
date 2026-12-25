"""候选存量权威16深live/界面核查登记守卫（2026-12-24，C片）。

背景：唯一102项对账 = 网关82 + 库级未接0 + 存量权威16 +
未建4（安全簇6接通后口径，integration 762c855d6）。本轮三片：
A 深live真调用16项、B 界面入口核查+缺入口补、C 登记对账+守卫。
A/B 在途，C 只登记本轮轮次与对账，不预先冒充已验细节，
逐项结论与分档随 A/B 落地后协调员终核生效。

存量16构成（技术簇日志在位核实口径）：技术簇 overview
retained 登记13项 + 代码审查/自动测试/服务器监控3项。
retained 另含 tus_transport/tech_ops 两项属已接通面登记，
不在存量16计数内——构成漂移（增删/改名）须先更新登记表
与本守卫，再改代码，不得反序。

守卫口径（不变量）：
1. 计数不漂移：82 + 0 + 16 + 4 = 102，存量16名单恰好16项
   且无重名；登记104 = 102唯一 + 2重叠不变（文档口径）。
2. retained13 逐项在 src/gateway/tech_cluster_api.py 的
   RETAINED 登记中且 authority 非空；retained 多出项恰好
   tus_transport/tech_ops，不悄悄增减存量计数。
3. 服务器监控面 /v1/metrics 在 openapi 契约中（契约与运行时
   一致性由既有 freshness 守卫保证）。
4. 未建4（短视频/直播/作曲/混音）仍无假路由，触发条件
   登记在位（复用首批16守卫段级匹配口径）。
5. 队列登记文档含本轮节：16项名单、计数式、深live与界面
   入口核查在途口径、协调员终核、不提前标完成。
"""
from __future__ import annotations

import ast
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent

# 存量16：中文名 -> retained 登记 key（13项）或 None（另3项，
# 权威路径见技术簇日志：代码审查 src/ai/code_graph.py、
# 自动测试 tests/、服务器监控 health/metrics 面）。
STOCK16 = {
    "性能调优": "performance_tuning",
    "灾备演练": "dr_drill",
    "离线同步": "offline_sync",
    "插件沙箱": "plugin_sandbox",
    "链路追踪": "tracing",
    "混沌测试": "chaos_test",
    "数据迁移": "data_migration",
    "消息队列": "message_queue",
    "全文搜索": "fulltext_search",
    "向量搜索": "vector_search",
    "断点恢复": "checkpoint_resume",
    "热更新": "hot_update",
    "国际化": "i18n",
    "代码审查": None,
    "自动测试": None,
    "服务器监控": None,
}

# retained 中不计入存量16的已接通面登记（构成锁定）。
RETAINED_EXTRA = {"tus_transport", "tech_ops"}

# 未建4假路由段令牌（与首批16/安全6守卫同一口径）。
FORBIDDEN_SEGMENTS = (
    "music", "live", "livestream", "mixing",
    "compose", "video-edit", "short-video",
)

# 未建4触发条件登记关键词（逐项触发条件见队列文档首批16节）。
UNBUILT4_TRIGGERS = ("CAP-10", "Owncast", "权重许可", "pedalboard")


def _openapi_paths() -> list[str]:
    spec = yaml.safe_load((REPO / "openapi.yaml").read_text(encoding="utf-8"))
    paths = list((spec.get("paths") or {}).keys())
    assert len(paths) > 100, "openapi.yaml 路径数异常，守卫前提不成立"
    return paths


def _retained() -> dict[str, str]:
    src = (REPO / "src/gateway/tech_cluster_api.py").read_text(
        encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "RETAINED"
                for t in node.targets):
            out = {}
            for elt in node.value.elts:
                item = {k.value: v.value for k, v in
                        zip(elt.keys, elt.values)
                        if isinstance(k, ast.Constant)
                        and isinstance(v, ast.Constant)}
                out[item["key"]] = item.get("authority", "")
            return out
    raise AssertionError("tech_cluster_api.py 未找到 RETAINED 登记")


def _segment_hits(path: str, tokens) -> bool:
    for segment in path.split("/"):
        seg = segment.strip("{}").lower()
        if any(seg == tok or seg.startswith(tok + "-")
               or seg.startswith(tok + "_") for tok in tokens):
            return True
    return False


def _fake_routes(paths) -> list[str]:
    return [p for p in paths if _segment_hits(p, FORBIDDEN_SEGMENTS)]


def _queue_text() -> str:
    return (REPO / "docs/CANDIDATE-UI-QUEUE-20261223.md").read_text(
        encoding="utf-8")


def test_counts_do_not_drift():
    assert len(STOCK16) == 16
    assert len(set(STOCK16)) == 16, "存量16名单重名"
    assert 82 + 0 + 16 + 4 == 102
    text = _queue_text()
    assert "82 + 0 + 16 + 4 = 102" in text, (
        "队列登记计数式漂移：须写明 82 + 0 + 16 + 4 = 102")


def test_retained13_registered_with_authority():
    retained = _retained()
    keys13 = {k for k in STOCK16.values() if k is not None}
    assert len(keys13) == 13
    missing = sorted(keys13 - set(retained))
    assert missing == [], (
        f"存量13项 retained 登记缺失：{missing}；"
        "下线/改名前先更新登记表与本守卫")
    blank = sorted(k for k in keys13 if not retained[k].strip())
    assert blank == [], f"retained 登记 authority 为空：{blank}"
    extra = set(retained) - keys13
    assert extra == RETAINED_EXTRA, (
        f"retained 构成漂移：多出项 {sorted(extra)} != "
        f"{sorted(RETAINED_EXTRA)}；存量计数口径变化须先登记对账")


def test_server_monitoring_surface_in_contract():
    assert "/v1/metrics" in _openapi_paths(), (
        "服务器监控面 /v1/metrics 不在 openapi 契约中，"
        "存量16登记与实盘不一致")


def test_unbuilt4_still_has_no_fake_routes():
    assert _fake_routes(_openapi_paths()) == [], (
        "未建4（短视频/直播/作曲/混音）触发条件未满足，"
        "网关不得出现冒充已建的假路由；真集成前先更新登记表与守卫")
    text = _queue_text()
    for kw in UNBUILT4_TRIGGERS:
        assert kw in text, f"未建4触发条件登记缺关键词：{kw}"


def test_matchers_actually_bite():
    fake_unbuilt = ["/v1/music/compose", "/v1/live/start",
                    "/v1/mixing/render", "/v1/video-edit/clip"]
    assert _fake_routes(fake_unbuilt) == fake_unbuilt
    assert _fake_routes(["/v1/reminders/deliveries",
                         "/v1/media/video-generate",
                         "/v1/metrics"]) == []


def test_queue_register_carries_stock16_round():
    text = _queue_text()
    assert "存量权威 16" in text and "深 live" in text, (
        "队列登记缺存量16深live本轮节")
    section = text.split("存量权威 16", 1)[1]
    for name in STOCK16:
        assert name in section, f"本轮节缺存量项名单：{name}"
    for phrase in ("界面入口核查", "协调员终核", "不提前标完成",
                   "未建 4"):
        assert phrase in section, f"本轮节缺口径措辞：{phrase}"
