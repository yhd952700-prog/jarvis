"""生产化就绪端点（Phase 7a）—— Prometheus 暴露 / 子系统就绪 / 配置预检。

设计文档：``docs/PRODUCTION-READINESS-DESIGN.md``。逻辑全在
:mod:`src.observability.production`，本模块只做 HTTP 适配。

与既有 ``/v1/health``、``/v1/ready``、``/v1/metrics``（``health.py``）**并存**，
不替换、不修改 —— 那三个端点有精确的回归测试（``tests/test_gateway_health_wiring.py``），
本模块提供的是**追加能力**：

* ``/v1/metrics/prometheus`` —— 接上此前**无人调用**的 ``generate_metrics()``，
  输出 Prometheus 文本格式，使 docker-compose.observability.yml 的 Prometheus 能真正抓取。
* ``/v1/ready/subsystems`` —— 把 14 个内核纳入就绪检查（既有 ``/v1/ready`` 只看 5 个 auth 组件）。
* ``/v1/production/preflight`` —— 生产配置预检。**必须管理员鉴权**：它会透露
  "SECRET_KEY 是占位符"这类对攻击者极具价值的信息。
* ``/v1/alerts``、``/v1/alerts/rules`` —— 整机告警读取。**必须管理员鉴权**：
  告警条目携带全局执行/目标标识与错误详情，且 ``Alert`` 没有归属字段，无法安全地
  按账号裁剪给成员。
"""

from __future__ import annotations

import hmac
import logging
import os
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse

from ..observability.production import (
    PROMETHEUS_ENV,
    ProductionError,
    check_subsystems,
    prometheus_enabled,
    prometheus_response,
    validate_production_config,
)
from ..observability.alerts.store import AlertStore
from .health import ProbeTimeout, _run_probe, _busy_response
from .display import (
    decorate_alert,
    decorate_finding,
    status_label,
    subsystem_label,
    subsystem_user_message,
    technical_detail,
)
from .policy import require_admin_principal, require_human_principal

logger = logging.getLogger("jarvis.gateway.observability")

router = APIRouter(prefix="/v1", tags=["observability"])

#: Shared secret for Prometheus scrapes (mandatory).
METRICS_TOKEN_ENV = "JARVIS_METRICS_TOKEN"


def _metrics_token() -> str:
    # bearer-check: 判定归 token_value 唯一权威——弱令牌（<16
    # 字符）/含空白控制符的配置读空，抓取面 fail-closed 禁用，
    # 不让 1 字符令牌当共享秘密。
    from ..common.token_value import shared_secret_or_none

    return shared_secret_or_none(os.environ.get(METRICS_TOKEN_ENV)) or ""


def _authorize_metrics(request: Request) -> None:
    """Minimal auth for the scrape endpoint.

    ``JARVIS_METRICS_TOKEN`` is **mandatory**. There is deliberately no
    "private network is trusted" fallback any more: metrics describe internals
    (subsystem names, error counters), and a private source address is
    attacker-controllable in several deployment topologies (proxies, shared
    bridge networks, SSRF pivot). No token configured means no scrape -- fail
    closed, with an operational hint in the response.
    """
    token = _metrics_token()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Prometheus 导出已禁用：未配置 "
                f"{METRICS_TOKEN_ENV}（至少 16 字符、无空白）。"
                "请设置该环境变量，并用 "
                "Authorization: Bearer <token> 抓取。"
            ),
        )
    # bearer-check: 呈现面同走 token_value 权威（scheme 大小写/
    # 双空格与 policy 同口径，内嵌空白/超长读 None），不再手写
    # startswith+[7:] 与 policy 判定漂移。
    from ..common.token_value import (
        bearer_token_or_none, shared_secret_or_none)

    supplied = bearer_token_or_none(
        request.headers.get("authorization", ""))
    if supplied is None:
        supplied = shared_secret_or_none(
            request.headers.get("x-jarvis-metrics-token", ""))
    # 非 ASCII 请求头 compare_digest(str) 会抛 TypeError，按字节比。
    if supplied is None or not hmac.compare_digest(
            supplied.encode("utf-8"), token.encode("utf-8")):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Prometheus 导出需要有效的 bearer token",
        )


@router.get("/metrics/prometheus", include_in_schema=False)
async def prometheus_metrics(request: Request) -> Response:
    """Prometheus 文本格式指标。

    ``JARVIS_PROMETHEUS_METRICS=0`` 时端点关闭（404），便于运维显式关闭导出。
    导出不可用时**如实**返回 503 + 原因，绝不返回空串假装成功。
    鉴权/来源限制见 :func:`_authorize_metrics`。
    """
    _authorize_metrics(request)
    if not prometheus_enabled():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Prometheus 导出已关闭（{PROMETHEUS_ENV}=0）",
        )

    try:
        # 导出（序列化全部 registry）是 CPU 工作，且可能被下游采集器拖住；
        # 放进探针线程池并给硬超时。业务慢调用再久，这里也只会快速返回 503，
        # 不会把事件循环占住（D-2：一次 95 秒的模型调用曾让本端点连续超时）。
        body, content_type = await _run_probe(prometheus_response)
    except ProbeTimeout:
        logger.warning("Prometheus 导出超时，快速返回 503")
        return JSONResponse(
            content={
                "error": "prometheus_timeout",
                "detail": "指标导出超时：系统正在处理较慢的请求，导出已快速返回，服务本身仍在运行。",
                "user_message": "指标暂时取不到：系统繁忙，请 1 秒后重试；服务本身仍在运行。",
            },
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers={"Retry-After": "1"},
        )
    except ProductionError as exc:
        logger.warning("Prometheus 导出不可用: %s", exc)
        return JSONResponse(
            content={"error": "prometheus_unavailable", "detail": "指标导出暂时不可用，请稍后重试。"},
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(content=body, media_type=content_type)


@router.get(
    "/ready/subsystems",
    include_in_schema=False,
    dependencies=[Depends(require_human_principal)],
)
async def subsystem_readiness(request: Request) -> JSONResponse:
    """14 内核逐条就绪检查（需人类主体鉴权）。

    ``check_subsystems()`` 会**导入并实例化 14 个内核**（首次可达数秒），所以
    这条路径绝不能在事件循环线程上跑。这里保留 ``async def`` 壳，把真正的同步
    工作交给独立探针池并设硬超时；忙不过来就 503 + 中文原因（D-1/D-2）。

    这个读面会列出每个内核的可用状态与失败原因，等于把内部结构摊给调用方；
    未鉴权时它曾对公网开放。现在与 ``/v1/audit/*`` 同级：任何已登录人类可读，
    未带令牌一律 401。``/v1/ready``（部署探针用的浅检查）保持原样不受影响。

    ``healthy`` = 可导入 + 可实例化（+ 有 ``stats()`` 时能取到）；
    ``degraded`` = 可实例化但统计取不到（不阻断，避免误报全场 503）；
    ``unavailable`` = 导入或实例化失败 → HTTP 503。
    """
    def _payload():
        report = check_subsystems()
        body = report.to_dict()
        # 只增字段：中文名、中文状态、一句人话与诊断细节。
        for subsystem in body.get("subsystems") or []:
            name = str(subsystem.get("name") or "")
            subsystem["display_name"] = subsystem_label(name)
            subsystem["status_label"] = status_label(subsystem.get("status"))
            subsystem["user_message"] = subsystem_user_message(name, str(subsystem.get("status") or ""))
            subsystem.setdefault("technical_detail", technical_detail(
                {key: value for key, value in subsystem.items()
                 if key not in ("user_message", "technical_detail", "status_label", "display_name")}
            ))
        # tracing 状态（OTel 唯一权威）：诊断面可读 span 是否真导出，
        # 只含布尔/类型名，不含端点等配置值。
        from ..observability.tracing import tracing_status

        body["tracing"] = tracing_status()
        body["status_label"] = status_label(body.get("status"))
        body["user_message"] = (
            "全部子系统运行正常" if report.ready
            else f"有 {sum(1 for s in report.subsystems if s.status != 'healthy')} 个子系统需要关注"
        )
        return body, report.ready

    try:
        body, ready = await _run_probe(_payload, timeout=10.0)
    except ProbeTimeout as exc:
        # 与 health.py 的四字段繁忙报文共用同一个构造函数：同一产品只有一套
        # 503 形状（``code`` / ``message`` / ``correlation_id`` / ``retry_after``
        # + ``Retry-After`` / ``X-Correlation-ID``）。旧形状里前端根本不读
        # ``user_message``，中文提示会整句丢失。
        return _busy_response(
            "子系统就绪检查", request.headers.get("X-Trace-ID", "unknown"), str(exc)
        )
    return JSONResponse(
        content=body,
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
    )


@router.get("/production/preflight", dependencies=[Depends(require_admin_principal)])
async def production_preflight(request: Request) -> JSONResponse:
    """生产配置预检（需管理员鉴权）。

    报告**只含键名、代码与严重级别，不含任何配置值**。
    """
    def _payload():
        report = validate_production_config()
        body = report.to_dict()
        body["findings"] = [decorate_finding(dict(f)) for f in body.get("findings") or []]
        body["status_label"] = "通过" if report.ok else "存在阻断项"
        body["user_message"] = (
            "配置预检通过，没有阻断项"
            if report.ok
            else f"配置预检发现 {report.critical_count} 条阻断项、{report.warning_count} 条提醒，请到诊断页处理"
        )
        return body

    try:
        body = await _run_probe(_payload, timeout=8.0)
    except ProbeTimeout as exc:
        # 同上：统一四字段，不再另造一套 ``status:"busy"`` 报文。
        return _busy_response(
            "生产配置预检", request.headers.get("X-Trace-ID", "unknown"), str(exc)
        )
    return JSONResponse(content=body, status_code=status.HTTP_200_OK)


def _fired_fact(alert: Any, *, comparable: bool) -> dict[str, Any]:
    """旧序探针：fired_at 真值门 + 数值事实提取。

    假值 fired_at 按旧口径作零；非数值/NaN 排序键在多条时
    收窄拒绝（真实 Alert.fired_at 是 float 时间戳），单条
    不需要比较时不拒绝。
    """
    key = alert.fired_at or 0
    if isinstance(key, bool):
        return {"fired_kind": "bool", "fired_value": "1"}
    if isinstance(key, int):
        if key == 0:
            return {"fired_kind": "zero", "fired_value": None}
        return {"fired_kind": "int", "fired_value": str(key)}
    if isinstance(key, float):
        if key != key:  # NaN
            if comparable:
                raise TypeError(
                    "alerts fired_at sort key is not numeric: float")
            return {"fired_kind": "zero", "fired_value": None}
        return {"fired_kind": "float", "fired_value": repr(key)}
    if comparable:
        raise TypeError(
            "alerts fired_at sort key is not numeric: "
            f"{type(key).__name__}")
    return {"fired_kind": "zero", "fired_value": None}


def _severity_code(value: Any) -> int:
    """severity 标签键索引探针（标签文案本地回填）。"""
    from .display import SEVERITY_LABELS

    raw = str(value or "").strip().lower()
    keys = tuple(SEVERITY_LABELS)
    return keys.index(raw) if raw in keys else -1


@router.get("/alerts", dependencies=[Depends(require_admin_principal)])
def list_alerts() -> Dict[str, Any]:
    """列出告警（只读）。返回 firing 告警与最近告警；库为空时 count=0，不是错误。

    这是把"只写不读"的告警存储变成操作员可见的第一步：执行失败告警（真实路径）
    此前只落日志/JSON，没有任何 API 或 UI 能读取。本端点如实返回当前库里的内容。

    判定唯一权威在 TS 核心 ``alerts-list-judgement.ts``
    （dual274 A）：最近 50 条选取、计数、状态标签与用户
    文案均由 TS 判定，Python 旧判定已删除；本函数只按
    旧序探针 AlertStore 并提取 typed facts，告警内容不进
    IPC，核心不可用 fail-closed 抛错不编造。
    """
    from src.dual_engine import alerts_list_judgement as contract

    store = AlertStore()
    all_alerts = store.list_alerts()
    firing = store.list_firing()
    comparable = len(all_alerts) > 1
    rows = [
        _fired_fact(alert, comparable=comparable)
        for alert in all_alerts
    ]
    verdict = contract.judge(
        "list", contract.GLOBAL_SPACE,
        {"phase": "alerts", "firing_count": str(len(firing)),
         "rows": rows})
    alerts = [
        decorate_alert(all_alerts[index].to_dict())
        for index in verdict["recent_indices"]
    ]
    return {
        "count": int(verdict["count"]),
        "firing_count": int(verdict["firing_count"]),
        "alerts": alerts,
        "status_label": verdict["status_label"],
        "user_message": verdict["user_message"],
    }


@router.get("/alerts/rules", dependencies=[Depends(require_admin_principal)])
def list_alert_rules() -> Dict[str, Any]:
    """列出已注册的告警规则及其真实 enabled 状态。

    诚实说明：install_production_rules() 注册的 7 条系统健康规则现已全部
    enabled=True —— 真正的指标发射器（MetricCollector）已接线，网关 lifespan
    里的 15s 守护线程会把真实快照喂给 AlertManager.evaluate_all，真实越界才会
    产生真实告警。本端点如实返回规则状态，不美化。

    判定唯一权威在 TS 核心 ``alerts-list-judgement.ts``
    （dual274 A）：count、逐规则状态标签、severity 标签
    选取与用户文案后缀均由 TS 判定；本函数只按旧序逐字段
    探针规则属性并提取 typed facts，规则内容不进 IPC，
    核心不可用 fail-closed。
    """
    from src.dual_engine import alerts_list_judgement as contract

    from .display import SEVERITY_LABELS

    store = AlertStore()
    rules = store.list_rules()
    probed = []
    facts = []
    for r in rules:
        entry: dict[str, Any] = {}
        entry["id"] = r.id
        entry["name"] = r.name
        entry["enabled"] = r.enabled
        entry["severity"] = (
            r.severity.name if hasattr(r.severity, "name")
            else str(r.severity))
        entry["alert_type"] = (
            r.alert_type.value if hasattr(r.alert_type, "value")
            else str(r.alert_type))
        entry["metric_name"] = r.metric_name
        entry["description"] = r.description
        entry["display_name"] = r.name
        severity_arg = (
            r.severity.name if hasattr(r.severity, "name")
            else r.severity)
        enabled_status = bool(r.enabled)
        message_name = r.name
        severity_message_arg = getattr(
            r.severity, "name", r.severity)
        enabled_message = bool(r.enabled)
        probed.append((entry, message_name))
        facts.append({
            "enabled_status": enabled_status,
            "enabled_message": enabled_message,
            "severity_code": _severity_code(severity_arg),
            "severity_message_code": _severity_code(
                severity_message_arg),
        })
    verdict = contract.judge(
        "list", contract.GLOBAL_SPACE,
        {"phase": "rules", "rows": facts})
    label_texts = tuple(SEVERITY_LABELS.values())
    out_rules = []
    for (entry, message_name), row in zip(probed, verdict["rows"], strict=False):
        label = label_texts[row["severity_label_code"]]
        message_label = label_texts[
            row["severity_message_label_code"]]
        entry["severity_label"] = label
        entry["status_label"] = row["status_label"]
        entry["user_message"] = (
            f"{message_name}（{message_label}）"
            + row["user_message_suffix"])
        out_rules.append(entry)
    return {"count": int(verdict["count"]), "rules": out_rules}


@router.get("/observability/api-usage", dependencies=[Depends(require_admin_principal)])
def api_usage_observation(request: Request) -> Dict[str, Any]:
    """196 候选 + legacy 面运行时调用观察统计（管理员）。

    只含路由模板计数/零调用清单/观察窗，不含原始路径、载荷与凭证。
    删除仍走观察后分批删门（零调用证据 + 回归 + Hughes 批准）。
    """
    from ..observability.api_usage import get_store, registered_ops

    candidate, legacy = registered_ops(request.app.routes)
    snapshot = get_store().snapshot(candidate, legacy)
    return snapshot


@router.get("/observability/metrics", dependencies=[Depends(require_human_principal)])
def observability_metrics() -> Dict[str, Any]:
    """Read-only snapshot of the 6 real metric values feeding the alert engine.

    Returns ``{"metrics": collector.collect_snapshot()}``. These are the SAME
    real values the 15s evaluator loop feeds to ``AlertManager.evaluate_all`` —
    nothing here is synthesised for display. Operators use it to confirm the
    emitters are live and to see current headroom against the rule thresholds.
    """
    try:
        from ..observability.metrics import get_metric_collector
        from ..observability.tracing import tracing_status

        snapshot = get_metric_collector().collect_snapshot()
        tracing = tracing_status()
        # 系统告警通知状态（Apprise 单一权威）：计数-only，渠道 URL
        # 含凭证绝不摊（notify_status 只报计数/类型/投递分档）。
        from ..observability.alerts.notify_channels import notify_status

        notify = notify_status()
        # 条码解码/PDF 渲染状态（zxing-cpp/pypdfium2 单出口）：
        # 计数-only，只报引擎可用与版本，不摊文件/结果内容。
        from src.common.barcode_decode import barcode_status
        from src.common.pdf_render import pdf_render_status

        media_tools = {
            "barcode": barcode_status(),
            "pdf_render": pdf_render_status(),
        }
    except Exception as exc:  # noqa: BLE001 - never 500 on observability read
        logger.warning("metric snapshot failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="指标采集暂时不可用，本次读取没有完成。请稍后重试。",
        )
    return {"metrics": snapshot, "tracing": tracing, "notify": notify,
            "media_tools": media_tools}
