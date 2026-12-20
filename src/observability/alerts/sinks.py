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
"""
from __future__ import annotations

import logging
from typing import List, Optional

from .models import Alert
from .notify_channels import AppriseSink, configured_channels

logger = logging.getLogger(__name__)


class AlertSink:
    """A delivery target for alerts."""

    def send(self, alert: Alert) -> None:  # pragma: no cover - interface
        raise NotImplementedError


class ConsoleLogSink(AlertSink):
    """Logs the alert to the console (the surviving "console" half of
    the original file/console behaviour)."""

    def send(self, alert: Alert) -> None:
        logger.warning(
            "[ALERT][%s] %s :: %s",
            alert.severity.name,
            alert.name,
            alert.message,
        )


def build_sinks() -> List[AlertSink]:
    """Build the active sink list from env configuration.

    Console always; Apprise multi-channel sink appended only when at
    least one channel is configured (``JARVIS_NOTIFY_URLS`` or legacy
    ``JARVIS_ALERT_WEBHOOK``). Unconfigured = honestly off.
    """
    sinks: List[AlertSink] = [ConsoleLogSink()]
    urls, _rejected, _migrated = configured_channels()
    if urls:
        sinks.append(AppriseSink())
    return sinks


def dispatch_alert(
    alert: Alert,
    *,
    sinks: Optional[List[AlertSink]] = None,
) -> None:
    """Dispatch an alert to the configured sink(s). Fail-closed.

    Each sink is invoked independently; a failure in one sink never
    prevents the others (or the already-persisted alert record).
    """
    if sinks is None:
        sinks = build_sinks()
    for sink in sinks:
        try:
            sink.send(alert)
        except Exception as exc:  # noqa: BLE001 - sink must never break alert path
            logger.error(
                "alert sink %s failed (alert already persisted): %s",
                sink.__class__.__name__,
                type(exc).__name__,
            )


__all__ = [
    "AlertSink",
    "AppriseSink",
    "ConsoleLogSink",
    "build_sinks",
    "dispatch_alert",
]
