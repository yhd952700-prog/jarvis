"""Alert delivery sinks: console + Apprise 多渠道（单一权威）。

历史：原 ``AlertStore.emit_alert`` 只落 JSON 文件靠调用方打 console；
p36 加了手写单 webhook sink（``requests.post``）。2026-12-20 be-add
分片B 以成熟开源 Apprise 替换手写面——多渠道投递唯一权威在
:mod:`.notify_channels`，旧 ``WebhookSink`` 已删除（旧
``JARVIS_ALERT_WEBHOOK`` 由该模块自动迁移为 json(s):// 渠道）。

保留语义：
  * :class:`ConsoleLogSink` —— 始终在位（console 半边）；文件落盘仍
    在 ``AlertStore``，且在 dispatch 之前。
  * Fail-closed：未配置渠道只有 console、不报错；任一 sink 失败只
    记日志吞掉，绝不拖垮告警落盘或调用方。

Judgement (console always present, Apprise only
when configured channels are truthy, dispatch
builds only when no sinks are given, per-sink
Exception logged and swallowed while
BaseException propagates, base send raises
NotImplementedError, console send logs
severity/name/message) sole authority is the TS
core ``sidecar/src/alert-sinks-judgement.ts``
(IPC ``alerts.sinks``, global_legacy envelope
-- this module does not touch account/Space);
the former Python judgement was deleted
(dual-engine 260A). This module is a thin
adapter probing in the old order
(ConsoleLogSink construction,
configured_channels unpack and urls truthiness,
AppriseSink construction, sinks iteration and
per-sink send, logger warning/error argument
probes), typed facts (truthiness booleans,
outcome enums and probe error stages) cross
IPC, alert content, channel URLs, sink objects
and exception text never cross IPC and are
refilled locally, and a core outage fails
closed (emit_alert already persisted the alert
and swallows dispatch Exception).
"""
from __future__ import annotations

import logging
from typing import Any, List, Optional

from .models import Alert
from .notify_channels import AppriseSink, configured_channels

logger = logging.getLogger(__name__)


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import alert_sinks_judgement as contract

    return contract.judge("alert_sinks_judgement", params)


def _raise_probe(verdict: dict[str, Any], probe_exc: Any) -> None:
    if verdict.get("action") == "raise_probe":
        raise probe_exc


class AlertSink:
    """A delivery target for alerts."""

    def send(self, alert: Alert) -> None:
        verdict = _judge({"op": "base_send"})
        if verdict.get("action") == "raise_not_implemented":
            raise NotImplementedError
        raise RuntimeError("告警投递判定核心返回无效结果")


class ConsoleLogSink(AlertSink):
    """Logs the alert to the console (the surviving "console" half of
    the original file/console behaviour)."""

    def send(self, alert: Alert) -> None:
        facts: dict[str, Any] = {}
        probe_exc = None
        warning = None
        args: tuple[Any, ...] = ()
        try:
            warning = logger.warning
            args = (
                "[ALERT][%s] %s :: %s",
                alert.severity.name,
                alert.name,
                alert.message,
            )
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "console_args"
            probe_exc = exc
        verdict = _judge({"op": "console_send", **facts})
        _raise_probe(verdict, probe_exc)
        if verdict.get("action") == "log":
            warning(*args)
            return None
        raise RuntimeError("告警投递判定核心返回无效结果")


def build_sinks() -> List[AlertSink]:
    """Build the active sink list from env configuration.

    Console always; Apprise multi-channel sink appended only when at
    least one channel is configured (``JARVIS_NOTIFY_URLS`` or legacy
    ``JARVIS_ALERT_WEBHOOK``). Unconfigured = honestly off.
    """
    facts: dict[str, Any] = {}
    probe_exc = None
    console_sink = None
    try:
        console_sink = ConsoleLogSink()
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "console_construct"
        probe_exc = exc
    if probe_exc is None:
        try:
            urls, _rejected, _migrated = configured_channels()
            facts["urls_present"] = bool(urls)
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "configured"
            probe_exc = exc
    verdict = _judge({"op": "build", **facts})
    _raise_probe(verdict, probe_exc)
    if verdict.get("action") == "build":
        sinks: List[AlertSink] = [console_sink]
        if verdict.get("include_apprise") is True:
            sinks.append(AppriseSink())
        return sinks
    raise RuntimeError("告警投递判定核心返回无效结果")


def dispatch_alert(
    alert: Alert,
    *,
    sinks: Optional[List[AlertSink]] = None,
) -> None:
    """Dispatch an alert to the configured sink(s). Fail-closed.

    Each sink is invoked independently; a failure in one sink never
    prevents the others (or the already-persisted alert record).
    """
    verdict = _judge({
        "op": "dispatch_begin",
        "sinks_missing": sinks is None,
    })
    if verdict.get("action") == "build":
        sinks = build_sinks()
    elif verdict.get("action") != "iterate":
        raise RuntimeError("告警投递判定核心返回无效结果")
    try:
        iterator = iter(sinks)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        verdict = _judge({
            "op": "dispatch_sink", "error_stage": "iterate"})
        _raise_probe(verdict, exc)
        raise RuntimeError("告警投递判定核心返回无效结果")
    while True:
        try:
            sink = next(iterator)
        except StopIteration:
            return None
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            verdict = _judge({
                "op": "dispatch_sink", "error_stage": "next"})
            _raise_probe(verdict, exc)
            raise RuntimeError("告警投递判定核心返回无效结果")
        try:
            sink.send(alert)
        except Exception as exc:  # noqa: BLE001 - sink must never break
            facts: dict[str, Any] = {"outcome": "exception"}
            probe_exc = None
            error = None
            args: tuple[Any, ...] = ()
            try:
                error = logger.error
                args = (
                    "alert sink %s failed (alert already persisted): %s",
                    sink.__class__.__name__,
                    type(exc).__name__,
                )
            except BaseException as log_exc:  # noqa: BLE001 - probe
                facts = {"error_stage": "log_args"}
                probe_exc = log_exc
            verdict = _judge({"op": "dispatch_sink", **facts})
            _raise_probe(verdict, probe_exc)
            if verdict.get("action") == "log_continue":
                error(*args)
                continue
            raise RuntimeError("告警投递判定核心返回无效结果")
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            verdict = _judge({
                "op": "dispatch_sink", "error_stage": "send"})
            _raise_probe(verdict, exc)
            raise RuntimeError("告警投递判定核心返回无效结果")
        verdict = _judge({"op": "dispatch_sink", "outcome": "ok"})
        if verdict.get("action") != "continue":
            raise RuntimeError("告警投递判定核心返回无效结果")


__all__ = [
    "AlertSink",
    "AppriseSink",
    "ConsoleLogSink",
    "build_sinks",
    "dispatch_alert",
]
