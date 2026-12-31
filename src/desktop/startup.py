"""启动门：只认网关 ``GET /v1/startup`` 的 state，把"连接失败"当成 starting。

为什么需要它
------------
网关在导入 FastAPI / 路由 / 跑完 lifespan 启动之后才绑定端口（见
``docs/startup-profile.md``）。在这之前浏览器拿到的是**连接失败**，不是 503。
桌面壳若在此时把浏览器叫起来，用户第一眼就是一张错误页。

这里的判定口径：

* 连接失败 / 非 JSON / 还没端口 → ``starting``（继续等，不叫浏览器）；
* ``state="starting"`` → 继续等；
* ``state="ready"`` → 进控制台；
* ``state="degraded"`` → **也进**（核心可用），并把 ``background.errors``
  原样带出来，由界面显示真实原因，不许吞成"启动失败"；
* 到点仍未就绪 → ``timeout``，附带人话提示（日志与诊断包命令），不无限转圈；
* 网关进程中途退出 → ``exited``，不假装还在启动。

旧版网关没有 ``/v1/startup``（404）时退回 ``/v1/health`` 判定，避免把用户
卡在门口。

探测间隔从 250ms 起、每次翻倍、上限 500ms（对启动这种短窗口既灵敏又不空转）。
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..common.clock_value import monotonic_reading
from ..common.startup_value import (
    clean_errors, clean_plugins, clean_text, flag_true, seconds_or,
    text_or)
from ..version import APP_VERSION
from .probe import http_json

STARTUP_PATH = "/v1/startup"
HEALTH_PATH = "/v1/health"

#: 启动门自身等待上限（秒）。``GatewayService.start()`` 已经等 ``/v1/health``，
#: 到这里网关通常已就绪；这个上限只防"端口通了但状态一直不 ready"的异常。
STARTUP_TIMEOUT = 60.0

MIN_INTERVAL = 0.25
MAX_INTERVAL = 0.50

#: 走进控制台的状态（degraded 也进：核心可用，不能让用户卡在门口）。
ENTER_STATES = ("ready", "degraded")

DIAGNOSE_HINT = "python -m src.desktop diagnose --verify"


def _base(base_url: str) -> str:
    # 不写死 8080 兜底：调用方没给地址时宁可按连接失败处理，也不能去探测
    # 端口上可能属于别的程序的页面。形状垃圾读空（连接失败口径）。
    return (clean_text(base_url) or "").rstrip("/")


def probe_startup(base_url: str, timeout: float = 2.0) -> dict[str, Any]:
    """探测一次启动状态；连接失败按 ``starting`` 处理（不抛异常）。"""
    info = http_json(f"{_base(base_url)}{STARTUP_PATH}",
                     timeout=seconds_or(timeout, 2.0) or 2.0)
    if not isinstance(info, dict):
        info = {"ok": False, "status": None, "body": None, "error": None}
    body = info.get("body") if info.get("ok") else None
    if isinstance(body, dict) and body.get("state") in {"starting", "ready", "degraded"}:
        # 版本/入口校验：端口上若是驻留的旧版网关，它的 ready 不能放行——
        # 根入口是旧 console 登录页。字段缺失同样按旧版处理（两字段与
        # 2.0 默认入口同批引入），明确报 stale，不无限等、不假装就绪。
        if body.get("version") != APP_VERSION or body.get("default_entry") != "ui2":
            return {"reachable": True, "state": "stale", "body": body, "error": None, "legacy": False}
        return {"reachable": True, "state": str(body["state"]), "body": body, "error": None, "legacy": False}
    if info.get("status") == 404:
        # 旧版网关没有这个端点：退回 /v1/health，但必须核对身份 ——
        # 端口上别人的服务也会对 /v1/health 回 200，不能因此把用户放进去。
        health = http_json(f"{_base(base_url)}{HEALTH_PATH}",
                           timeout=seconds_or(timeout, 2.0) or 2.0)
        if not isinstance(health, dict):
            health = {"ok": False, "body": None, "error": None}
        body = health.get("body")
        if (
            health.get("ok")
            and isinstance(body, dict)
            and body.get("service") == "jarvis-gateway"
            and body.get("version") == APP_VERSION
            and body.get("default_entry") == "ui2"
        ):
            return {"reachable": True, "state": "ready", "body": None, "error": None, "legacy": True}
        if (
            health.get("ok")
            and isinstance(body, dict)
            and body.get("service") == "jarvis-gateway"
        ):
            # 活着的旧版网关（无 /v1/startup 或版本/入口不符）：明确 stale，
            # 不退回健康判定放行进旧登录页。
            return {"reachable": True, "state": "stale", "body": body, "error": None, "legacy": True}
        return {
            "reachable": False,
            "state": "starting",
            "body": None,
            "error": health.get("error"),
            "legacy": True,
        }
    return {
        "reachable": False,
        "state": "starting",
        "body": None,
        "error": info.get("error"),
        "legacy": False,
    }


def _errors_text(errors: list[dict[str, Any]]) -> str:
    parts = []
    for item in clean_errors(errors):
        parts.append(f"{item['step']}：{item['error']}"
                     if item["error"] else item["step"])
    return "；".join(parts)


def _log_hint(log_dir: Path | str | None, hint: str | None = None) -> str:
    # 不同壳的日志文件名不同（桌面壳是 desktop*.log，安装版启动器是
    # jarvis.log/error.log），所以允许调用方自带提示，避免指到不存在的文件。
    if clean_text(hint):
        return clean_text(hint) or ""
    if isinstance(log_dir, (str, Path)) and clean_text(str(log_dir)):
        base = str(log_dir).rstrip("/\\")
        return f"{base}/desktop.log、{base}/desktop-gateway.log"
    return "logs/desktop.log、logs/desktop-gateway.log"


def _plugins_text(plugins: dict[str, Any]) -> str:
    """插件后台激活一句话摘要（与 /v1/startup.plugins 同源，无字段则空）。"""
    plugins = clean_plugins(plugins)
    if not plugins:
        return ""
    status, total = plugins.get("status", ""), plugins.get("total", 0)
    activated = plugins.get("activated", 0)
    failed = plugins.get("failed", 0)
    if status in ("pending", "running"):
        return f"插件后台激活中（{activated}/{total}）"
    parts = []
    if status == "failed" or failed > 0:
        failures = plugins.get("failures") or []
        first = ""
        if failures:
            pid = failures[0]["plugin_id"] or "插件自启流程"
            err = failures[0]["error"]
            first = f"，首个失败 {pid}：{err}" if err else f"，首个失败 {pid}"
        parts.append(f"插件激活失败 {failed}/{total}{first}")
    discover = plugins.get("discover") or {}
    if discover and discover["failed"] > 0:
        failures = discover["failures"]
        first = ""
        if failures:
            name, stage, err = (failures[0]["plugin"],
                                failures[0]["stage"], failures[0]["error"])
            where = f"{name}（{stage}）" if stage else name
            first = f"，首个失败 {where}：{err}" if err else f"，首个失败 {where}"
        parts.append(f"插件发现失败 {discover['failed']} 个{first}")
    return "；".join(parts)


def describe_startup(result: dict[str, Any]) -> str:
    """把启动门结果翻译成用户能看懂的一句话（含可执行的下一步）。"""
    if not isinstance(result, dict):
        result = {}
    state = result.get("state")
    elapsed = seconds_or(result.get("elapsed", 0.0))
    hint = _log_hint(result.get("log_dir"),
                     clean_text(result.get("log_hint")))
    diag = clean_text(result.get("diagnose_hint")) or DIAGNOSE_HINT
    plugins_text = _plugins_text(result.get("plugins") or {})
    if state == "ready":
        text = f"已就绪（{elapsed}s）"
        if plugins_text:
            text += f"；{plugins_text}"
        if flag_true(result.get("legacy")):
            text += "（旧版网关无 /v1/startup，按 /v1/health 判定）"
        return text
    if state == "degraded":
        errors = _errors_text(result.get("errors") or [])
        parts = [part for part in (errors, plugins_text) if part]
        return (
            f"核心可用，但后台组件未就绪（{elapsed}s）："
            f"{'；'.join(parts) or '原因未上报'}"
            f"。日志：{hint}；诊断包：{diag}"
        )
    if state == "stale":
        return (
            "检测到旧版贾维斯还在运行（版本或根入口与当前 2.0 工作台不符），"
            "已拒绝复用，以免打开旧版登录页。请从托盘菜单退出旧版后重新打开。"
            f"日志：{hint}；诊断包：{diag}"
        )
    if state == "timeout":
        stage = text_or(result.get("last_stage"), "未知")
        waited = seconds_or(result.get("timeout"))
        return (
            f"等待 {waited:.0f}s 仍未就绪（最后阶段：{stage}）"
            f"。日志：{hint}；诊断包：{diag}"
        )
    if state == "exited":
        return f"网关进程在启动过程中退出。日志：{hint}；诊断包：{diag}"
    return text_or(result.get("detail"), "启动未完成")


def _last_stage(snapshot: dict[str, Any]) -> str:
    body = snapshot.get("body")
    if not isinstance(body, dict):
        return ""
    stages = body.get("stages")
    if not isinstance(stages, list) or not stages:
        return ""
    last = stages[-1]
    return text_or(last.get("name")) if isinstance(last, dict) else ""


def _build_result(
    snapshot: dict[str, Any],
    *,
    state: str,
    elapsed: float,
    polls: int,
    timeout: float,
    log_dir: Path | str | None,
    log_hint: str | None = None,
    diagnose_hint: str | None = None,
) -> dict[str, Any]:
    body = snapshot.get("body")
    if not isinstance(body, dict):
        body = {}
    background = body.get("background")
    if not isinstance(background, dict):
        background = {}
    plugins = clean_plugins(body.get("plugins"))
    errors = clean_errors(background.get("errors"))
    result: dict[str, Any] = {
        "state": state,
        "elapsed": elapsed,
        "polls": polls,
        "timeout": timeout,
        "reachable": flag_true(snapshot.get("reachable")),
        "legacy": flag_true(snapshot.get("legacy")),
        "errors": errors,
        "background": background,
        "plugins": plugins,
        "last_stage": _last_stage(snapshot),
        "console_ok": state in ENTER_STATES,
        "log_dir": str(log_dir) if isinstance(log_dir, (str, Path)) else "",
        "log_hint": clean_text(log_hint) or "",
        "diagnose_hint": clean_text(diagnose_hint) or "",
    }
    result["detail"] = describe_startup(result)
    return result


def unavailable_gate(
    reason: str | None,
    *,
    log_dir: Path | str | None = None,
    log_hint: str | None = None,
    diagnose_hint: str | None = None,
) -> dict[str, Any]:
    """网关根本没起来（``start()`` 返回 False）时的统一结果。"""
    hint = _log_hint(log_dir, log_hint)
    diag = clean_text(diagnose_hint) or DIAGNOSE_HINT
    # 调用方给的原因可能自带句号（端口类提示都带），拼接前去掉，避免窗口里
    # 出现"指定。。日志："这种双标点。
    reason_text = (clean_text(reason) or "网关未启动").rstrip("。.；;，, ")
    detail = f"{reason_text}。日志：{hint}；诊断包：{diag}"
    return {
        "state": "failed",
        "elapsed": 0.0,
        "polls": 0,
        "timeout": 0.0,
        "reachable": False,
        "legacy": False,
        "errors": [],
        "background": {},
        "plugins": {},
        "last_stage": "",
        "console_ok": False,
        "log_dir": str(log_dir) if isinstance(log_dir, (str, Path)) else "",
        "log_hint": clean_text(log_hint) or "",
        "diagnose_hint": clean_text(diagnose_hint) or "",
        "detail": detail,
    }


def wait_until_ready(
    base_url: str,
    *,
    timeout: float = STARTUP_TIMEOUT,
    log_dir: Path | str | None = None,
    log_hint: str | None = None,
    diagnose_hint: str | None = None,
    is_alive: Callable[[], bool] | None = None,
    on_progress: Callable[[dict[str, Any]], None] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    min_interval: float = MIN_INTERVAL,
    max_interval: float = MAX_INTERVAL,
) -> dict[str, Any]:
    """轮询 ``/v1/startup`` 直到 ready / degraded / 超时 / 进程退出。

    ``min_interval`` / ``max_interval`` 供"双击后要尽快看见登录框"的启动器把
    就绪探测从 250/500ms 收紧到 100/200ms；默认值保持不变，桌面壳与既有调用
    方的行为不受影响。
    """
    timeout = seconds_or(timeout, STARTUP_TIMEOUT)
    min_interval = seconds_or(min_interval, MIN_INTERVAL) or MIN_INTERVAL
    max_interval = seconds_or(max_interval, MAX_INTERVAL) or MAX_INTERVAL
    started_at = monotonic_reading(clock)
    interval = max(0.01, min_interval)
    polls = 0
    snapshot: dict[str, Any] = {
        "reachable": False,
        "state": "starting",
        "body": None,
        "error": "尚未探测",
        "legacy": False,
    }
    while True:
        polls += 1
        snapshot = probe_startup(base_url)
        if not isinstance(snapshot, dict):
            snapshot = {"reachable": False, "state": "starting",
                        "body": None, "error": None, "legacy": False}
        elapsed = round(monotonic_reading(clock) - started_at, 2)
        if on_progress is not None:
            on_progress(
                {
                    "state": snapshot["state"],
                    "elapsed": elapsed,
                    "reachable": flag_true(snapshot.get("reachable")),
                    "last_stage": _last_stage(snapshot),
                }
            )
        if snapshot["state"] == "stale":
            return _build_result(
                snapshot,
                state="stale",
                elapsed=elapsed,
                polls=polls,
                timeout=timeout,
                log_dir=log_dir,
                log_hint=log_hint,
                diagnose_hint=diagnose_hint,
            )
        if snapshot["state"] in ENTER_STATES:
            # 就绪响应到了不代表进程还活着：网关可能在返回后立刻崩溃。
            # 先确认进程，再报"已就绪"，避免把用户送进一个正在死的页面。
            if is_alive is not None and not flag_true(is_alive()):
                return _build_result(
                    snapshot,
                    state="exited",
                    elapsed=elapsed,
                    polls=polls,
                    timeout=timeout,
                    log_dir=log_dir,
                    log_hint=log_hint,
                    diagnose_hint=diagnose_hint,
                )
            return _build_result(
                snapshot,
                state=snapshot["state"],
                elapsed=elapsed,
                polls=polls,
                timeout=timeout,
                log_dir=log_dir,
                log_hint=log_hint,
                diagnose_hint=diagnose_hint,
            )
        if is_alive is not None and not flag_true(is_alive()):
            return _build_result(
                snapshot,
                state="exited",
                elapsed=elapsed,
                polls=polls,
                timeout=timeout,
                log_dir=log_dir,
                log_hint=log_hint,
                diagnose_hint=diagnose_hint,
            )
        if monotonic_reading(clock) - started_at >= timeout:
            return _build_result(
                snapshot,
                state="timeout",
                elapsed=elapsed,
                polls=polls,
                timeout=timeout,
                log_dir=log_dir,
                log_hint=log_hint,
                diagnose_hint=diagnose_hint,
            )
        sleep(interval)
        interval = min(max(0.01, max_interval), interval * 2)


__all__ = [
    "ENTER_STATES",
    "STARTUP_TIMEOUT",
    "describe_startup",
    "probe_startup",
    "unavailable_gate",
    "wait_until_ready",
]
