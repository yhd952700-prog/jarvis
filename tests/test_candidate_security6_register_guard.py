"""候选安全簇6项接通登记守卫（2026-12-24，C片登记+守卫）。

背景：唯一102项对账中，库级/判定面通过、网关未接通的最后6项
（会话注册表/HMAC签名/防篡改审计链=判定面过状态面未接；硬件钥匙
账本/隐私计算预算/分级限流=库级过网关未接）本轮由 A 片接
/v1/security/* 网关面（契约 candidate-security6-20261224/
gateway-contract.md）、B 片接界面入口，C 片登记对账
（网关E2E 76->82、库级未接 6->0、存量权威16、未建4不变）。

守卫口径（合并后不变量，A/B/C 三片合并后须全过）：
1. 6项契约13条路由逐条在 openapi 契约中存在（契约与运行时
   一致性由 test_openapi_contract_freshness 既有守卫保证，
   断言契约即断言运行时面）。
2. overview 的 not_exposed 不再含6项标识（解析
   src/gateway/security_cluster.py 的 NOT_EXPOSED 字面量；
   契约口径为变空数组，残留任一即登记与实盘不一致）。
3. 未建4（短视频/直播/作曲/混音）仍无假路由，触发条件不变
   （复用 test_candidate_first16_unbuilt_guard 段级匹配模式）。
4. 队列登记文档含本轮对账节，计数口径不漂移。

任一项日后下线/改名，先更新登记表与本守卫，再改路由，
不得反序。诚实字段（stored=sha256_hash_only、
key_echoed=false、runtime_audit_trail=false、
webauthn_ceremony=false、formal_guarantee=false、
distributed=false 等）由 A 片网关测试与 live E2E 逐项核，
本守卫只锁登记面不变量。
"""
from __future__ import annotations

import ast
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent

# 6项标识（原 overview not_exposed 登记名）-> 契约路由（逐条须在位）。
SIX_ROUTES = {
    "session_registry": (
        "/v1/security/sessions",
        "/v1/security/sessions/validate",
        "/v1/security/sessions/revoke-all",
    ),
    "hmac_verify_needs_vault_key": (
        "/v1/security/hmac/sign",
        "/v1/security/hmac/verify",
    ),
    "audit_chain_append": (
        "/v1/security/audit-chain",
        "/v1/security/audit-chain/append",
    ),
    "hardware_key_registry": (
        "/v1/security/hardware-keys",
        "/v1/security/hardware-keys/revoke",
    ),
    "privacy_budget_dp": (
        "/v1/security/privacy-budget",
        "/v1/security/privacy-budget/count",
    ),
    "tiered_rate_limiter": (
        "/v1/security/rate-limit/tiers",
        "/v1/security/rate-limit/check",
    ),
}

# 未建4假路由段令牌（与首批16守卫同一口径）。
FORBIDDEN_SEGMENTS = (
    "music", "live", "livestream", "mixing",
    "compose", "video-edit", "short-video",
)


def _openapi_paths() -> list[str]:
    spec = yaml.safe_load((REPO / "openapi.yaml").read_text(encoding="utf-8"))
    paths = list((spec.get("paths") or {}).keys())
    assert len(paths) > 100, "openapi.yaml 路径数异常，守卫前提不成立"
    return paths


def _segment_hits(path: str, tokens) -> bool:
    for segment in path.split("/"):
        seg = segment.strip("{}").lower()
        if any(seg == tok or seg.startswith(tok + "-")
               or seg.startswith(tok + "_") for tok in tokens):
            return True
    return False


def _route_gaps(paths) -> list[str]:
    have = set(paths)
    return [route for routes in SIX_ROUTES.values() for route in routes
            if route not in have]


def _not_exposed_ids() -> list[str]:
    src = (REPO / "src/gateway/security_cluster.py").read_text(
        encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "NOT_EXPOSED"
                for t in node.targets):
            return [elt.value for elt in node.value.elts
                    if isinstance(elt, ast.Constant)]
    return []


def _fake_routes(paths) -> list[str]:
    return [p for p in paths if _segment_hits(p, FORBIDDEN_SEGMENTS)]


def test_six_security_items_have_contract_routes():
    gaps = _route_gaps(_openapi_paths())
    assert gaps == [], (
        f"安全6项契约路由仍缺：{gaps}；登记表已按网关+界面"
        "接通对账（76->82），路由未落地前不得合并本守卫所在登记")


def test_overview_not_exposed_no_longer_lists_six():
    residual = [i for i in _not_exposed_ids() if i in SIX_ROUTES]
    assert residual == [], (
        f"overview not_exposed 仍含已接通6项标识：{residual}；"
        "登记与实盘不一致，接通后须从 not_exposed 移除（契约：变空数组）")


def test_unbuilt4_still_has_no_fake_routes():
    assert _fake_routes(_openapi_paths()) == [], (
        "未建4（短视频/直播/作曲/混音）触发条件未满足，"
        "网关不得出现冒充已建的假路由；真集成前先更新登记表与守卫")


def test_matchers_actually_bite():
    contract = [r for routes in SIX_ROUTES.values() for r in routes]
    assert len(contract) == 13
    assert _route_gaps(contract) == []
    # 存量7路由与他簇同名段不算6项接通，13条全缺须全报。
    assert len(_route_gaps(
        ["/v1/auth/sessions", "/v1/security/overview",
         "/v1/security/assess", "/v1/security/permission-audit"])) == 13
    fake_unbuilt = ["/v1/music/compose", "/v1/live/start",
                    "/v1/mixing/render", "/v1/video-edit/clip"]
    assert _fake_routes(fake_unbuilt) == fake_unbuilt
    assert _fake_routes(["/v1/reminders/deliveries",
                         "/v1/media/video-generate"]) == []


def test_queue_register_carries_security6_reconciliation():
    text = (REPO / "docs/CANDIDATE-UI-QUEUE-20261223.md").read_text(
        encoding="utf-8")
    assert "安全簇 6 项接通" in text, "队列登记缺本轮安全6对账节"
    assert "76 -> 82" in text and "6 -> 0" in text, (
        "队列登记计数口径漂移：须写明网关E2E 76 -> 82、库级未接 6 -> 0")
