"""Apprise 多渠道系统告警通知 —— 单一权威（be-add 分片B，2026-12-20）。

此前告警投递只有 console + 手写单 webhook sink（``requests.post``）。
本模块以成熟开源 Apprise（BSD-2-Clause，https://github.com/caronc/apprise）
为唯一多渠道投递面：Telegram / 邮件 / Slack / Discord / 通用 JSON
webhook 等 100+ 渠道由上游维护，不再手写。旧 ``WebhookSink`` 已删除，
不双写、不补丁叠加。

配置（只 owner/env，无 API 写面、无 Bot 工具面）：
  * ``JARVIS_NOTIFY_URLS`` —— 逗号/分号/空白分隔的 Apprise URL 列表。
  * ``JARVIS_ALERT_WEBHOOK`` —— 旧单 webhook，自动迁移：http:// →
    json://、https:// → jsons://（Apprise 通用 JSON 渠道）；已是
    Apprise scheme 的原样保留。迁移后旧变量可删，行为等价。
  * ``JARVIS_NOTIFY_TIMEOUT``（回退旧 ``JARVIS_ALERT_WEBHOOK_TIMEOUT``）
    —— 单渠道超时秒数。

秘密纪律：渠道 URL 内含凭证（bot token / 密码 / webhook key），按秘密
处理——状态面、日志、审计、前端只报渠道计数与类型（scheme），绝不
出现 URL、主机或令牌；异常只记类型名；Apprise 自身日志挂脱敏过滤器
抹掉已配置 URL 原文。

边界：这是**系统告警通道**（执行失败/健康告警 → owner 配置的渠道），
与 Bot 对外发送（走审批门）是两条面——Bot 无任何入口改配置或借此
发送；告警内容沿现有 Alert 形状，不新增 Space 数据面。未配置诚实
不启用（只有 console）；发送失败 fail-closed，绝不拖垮告警落盘
（落盘在 dispatch 之前，见 store.emit_alert）。
"""
from __future__ import annotations

import logging
import os
import re
import threading
import time
from typing import Callable, List, Optional, Tuple

from src.common.delivery_value import (
    alert_body_or_empty,
    alert_title,
    channel_secret_parts,
    dedupe_channels,
    delivery_timeout_or_default,
)

from .models import Alert, AlertSeverity

logger = logging.getLogger(__name__)

NOTIFY_URLS_ENV = "JARVIS_NOTIFY_URLS"
LEGACY_WEBHOOK_ENV = "JARVIS_ALERT_WEBHOOK"
TIMEOUT_ENV = "JARVIS_NOTIFY_TIMEOUT"
LEGACY_TIMEOUT_ENV = "JARVIS_ALERT_WEBHOOK_TIMEOUT"
_DEFAULT_TIMEOUT = 5.0

_SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*)://\S+$")
_SPLIT_RE = re.compile(r"[\s,;]+")

# 投递计数（进程内单一账本；只记计数与分档，不记内容/渠道地址）。
_state_lock = threading.Lock()
_delivery = {
    "attempts": 0,
    "successes": 0,
    "failures": 0,
    "last_status": "never",  # never | success | failed
    "last_at": None,
}


def reset_delivery_state() -> None:
    """测试/重启清零投递计数。"""
    with _state_lock:
        _delivery.update(attempts=0, successes=0, failures=0,
                         last_status="never", last_at=None)


def _record(ok: bool) -> None:
    with _state_lock:
        _delivery["attempts"] += 1
        _delivery["successes" if ok else "failures"] += 1
        _delivery["last_status"] = "success" if ok else "failed"
        _delivery["last_at"] = time.time()


def _migrate_legacy(url: str) -> str:
    """旧 http(s) webhook → Apprise json(s)://；其余原样。"""
    low = url.lower()
    if low.startswith("https://"):
        return "jsons://" + url[len("https://"):]
    if low.startswith("http://"):
        return "json://" + url[len("http://"):]
    return url


def configured_channels() -> Tuple[List[str], int, bool]:
    """解析 env 配置 → (有效渠道 URL 列表, 拒绝计数, 是否含 legacy 迁移)。

    返回的 URL 含秘密，只许内部投递使用，绝不进日志/状态面。
    """
    urls: List[str] = []
    rejected = 0
    raw = os.environ.get(NOTIFY_URLS_ENV) or ""
    for entry in _SPLIT_RE.split(raw.strip()):
        if not entry:
            continue
        if _SCHEME_RE.match(entry):
            urls.append(entry)
        else:
            rejected += 1
    legacy = (os.environ.get(LEGACY_WEBHOOK_ENV) or "").strip()
    migrated = False
    if legacy:
        converted = _migrate_legacy(legacy)
        if _SCHEME_RE.match(converted):
            if converted not in urls:
                urls.append(converted)
            migrated = True
        else:
            rejected += 1
    return dedupe_channels(urls), rejected, migrated


def notify_status() -> dict:
    """计数-only 状态面：渠道数/类型/最近投递分档，绝不摊 URL。"""
    urls, rejected, migrated = configured_channels()
    types = sorted({u.split("://", 1)[0].lower() for u in urls})
    with _state_lock:
        snap = dict(_delivery)
    return {
        "configured": bool(urls),
        "channel_count": len(urls),
        "channel_types": types,
        "rejected_count": rejected,
        "legacy_webhook_migrated": migrated,
        "scope": "system_alerts_only",
        "delivery_attempts": snap["attempts"],
        "delivery_successes": snap["successes"],
        "delivery_failures": snap["failures"],
        "last_delivery_status": snap["last_status"],
        "last_delivery_at": snap["last_at"],
    }


class _RedactFilter(logging.Filter):
    """抹掉日志记录里已配置渠道 URL 原文（Apprise 自身日志防泄漏）。"""

    def __init__(self, secrets: List[str]) -> None:
        super().__init__()
        self._secrets = channel_secret_parts(secrets)

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # noqa: BLE001 - 脱敏失败宁可丢弃该行
            return False
        redacted = msg
        for secret in self._secrets:
            if secret in redacted:
                redacted = redacted.replace(secret, "<redacted-channel>")
        if redacted != msg:
            record.msg = redacted
            record.args = ()
        return True


def _install_redaction(urls: List[str]) -> None:
    apprise_logger = logging.getLogger("apprise")
    for existing in list(apprise_logger.filters):
        if isinstance(existing, _RedactFilter):
            apprise_logger.removeFilter(existing)
    apprise_logger.addFilter(_RedactFilter(urls))


_SEVERITY_TO_NOTIFY_TYPE = {
    AlertSeverity.LOW: "info",
    AlertSeverity.MEDIUM: "warning",
    AlertSeverity.HIGH: "failure",
    AlertSeverity.CRITICAL: "failure",
}


class AppriseSink:
    """经 Apprise 向全部已配置渠道投递系统告警。Fail-closed。

    ``factory`` 可注入（测试 mock）；缺省真 import apprise。构造时
    不读网、不发送；无渠道时 send 为 no-op（build_sinks 本就不会
    在未配置时构造它）。
    """

    def __init__(self, *, factory: Optional[Callable] = None,
                 timeout: Optional[float] = None) -> None:
        self._factory = factory
        if timeout is None:
            timeout = (os.environ.get(TIMEOUT_ENV)
                       or os.environ.get(LEGACY_TIMEOUT_ENV))
        # 超时判定归 delivery_value：有界 (0,60]，垃圾回默认，
        # 巨值钳制，绝不把挂死渠道放行。
        self.timeout = delivery_timeout_or_default(
            timeout, default=_DEFAULT_TIMEOUT)

    def _effective_url(self, url: str) -> str:
        """把单渠道超时落到 Apprise 全局参数 cto/rto。

        旧实现只解析存储 timeout 从不使用，挂死渠道按上游默认
        拖住告警投递（channels-sweep2 实证）。URL 自带 cto/rto
        时尊重渠道级配置，只补缺失项。
        """
        query = url.split("?", 1)[1] if "?" in url else ""
        keys = {part.split("=", 1)[0].lower()
                for part in query.split("&") if part}
        missing = [f"{k}={self.timeout:g}"
                   for k in ("cto", "rto") if k not in keys]
        if not missing:
            return url
        sep = "&" if query else "?"
        return url + sep + "&".join(missing)

    def _build(self, urls: List[str]):
        if self._factory is not None:
            apobj = self._factory()
        else:
            import apprise

            apobj = apprise.Apprise()
        accepted = 0
        for url in urls:
            # add 返回 False = 渠道不被 Apprise 接受（未知 scheme 等）：
            # 必须计数，零接受/部分接受都不能报投递成功。
            if apobj.add(self._effective_url(url)):
                accepted += 1
        return apobj, accepted

    def send(self, alert: Alert) -> None:
        urls, _rejected, _migrated = configured_channels()
        if not urls:
            return
        legacy_raw = (os.environ.get(LEGACY_WEBHOOK_ENV) or "").strip()
        _install_redaction(
            urls + [self._effective_url(u) for u in urls]
            + ([legacy_raw] if legacy_raw else []))
        # 标题/正文/严重级别判定归 delivery_value：存量坏形状
        # fail-closed 有界单行，绝不在 try 外崩掉且不计数。
        title = alert_title(getattr(alert, "severity", None),
                            getattr(alert, "name", None))
        body = alert_body_or_empty(getattr(alert, "message", None))
        try:
            apobj, accepted = self._build(urls)
            if accepted == 0:
                _record(False)
                logger.error(
                    "alert notify delivery failed: no configured "
                    "channel accepted (alert still persisted)")
                return
            notify_type = _SEVERITY_TO_NOTIFY_TYPE.get(
                alert.severity, "warning")
            # 只调一次：TypeError 可能发生在部分渠道已送达之后，
            # 退回最小签名重试会重复投递。失败如实计数。
            ok = apobj.notify(title=title, body=body,
                              notify_type=notify_type)
            full = bool(ok) and accepted == len(urls)
            _record(full)
            if not full:
                logger.error(
                    "alert notify delivery failed on %d channel(s) "
                    "(alert still persisted)", len(urls))
        except Exception as exc:  # noqa: BLE001 - fail-closed
            _record(False)
            # 只记异常类型：异常文本可能带渠道 URL（秘密）。
            logger.error(
                "alert notify delivery error %s on %d channel(s) "
                "(alert still persisted)", type(exc).__name__, len(urls))


__all__ = [
    "LEGACY_WEBHOOK_ENV",
    "NOTIFY_URLS_ENV",
    "TIMEOUT_ENV",
    "AppriseSink",
    "configured_channels",
    "notify_status",
    "reset_delivery_state",
]
