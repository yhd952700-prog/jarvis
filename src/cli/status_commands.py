"""运行状态 CLI（Phase 4 status 线）：``python -m src.cli status``。

输出与 ``GET /v1/status`` 同一份状态的人读版。默认在本进程内调同一份
``src.gateway.status.collect_status()``（与接口同一代码路径，保证一致性）；
``--url`` 可改为拉取一台正在跑的网关（需 bearer token，见 ``--token`` /
``JARVIS_API_TOKEN``）。

``pyproject.toml`` 的 ``jarvis`` 控制台入口即网关服务本身（``gateway.__main__``），
故本命令的等价脚本入口就是 ``python -m src.cli status``。

``--json`` 输出原样 JSON（与接口 payload 同构，便于脚本比对）。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any

from src.common.byte_format import ByteFormatError, format_byte_size
from src.common.cli_value import dict_or_raise, gateway_url_or_raise, token_or_raise
from src.common.redirect_guard import credential_safe_urlopen


def fetch_status_from_gateway(base_url: str, token: str | None = None) -> dict[str, Any]:
    """从正在跑的网关拉取 GET /v1/status（只读）。"""
    url = gateway_url_or_raise(base_url) + "/v1/status"
    token = token_or_raise(token)
    request = urllib.request.Request(url, method="GET")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with credential_safe_urlopen(request, timeout=15) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
            if len(raw) > 4 * 1024 * 1024:
                raise RuntimeError("gateway status payload exceeds 4 MiB")
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise RuntimeError("gateway status payload is not an object")
            return payload
    except urllib.error.HTTPError as exc:
        detail = exc.read(4096).decode("utf-8", errors="ignore")[:500]
        raise RuntimeError(f"GET {url} 失败：HTTP {exc.code}：{detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法连接网关 {url}：{exc.reason}") from exc


#: Section status values that may cross IPC as enum buckets;
#: anything else is bucketed "other" here (fact extraction
#: only -- the known/unknown classification is the TS core's).
_KNOWN_STATUSES = ("alive", "stopped", "ok", "degraded", "unknown")

_SECTION_KEYS = (
    ("gateway", "gateway"),
    ("runners", "runners"),
    ("queue", "queue"),
    ("last_successful_backup", "backup"),
    ("disk", "disk"),
    ("rate_limit", "rate"),
    ("last_death_report", "death"),
)


def _uptime_fact(seconds: Any) -> dict[str, Any]:
    """float() conversion outcome fact; decomposition is TS."""
    try:
        total = float(seconds or 0)
    except (TypeError, ValueError):
        return {"state": "error", "value": None, "special": None}
    if math.isnan(total):
        return {"state": "value", "value": None, "special": "nan"}
    if math.isinf(total):
        return {
            "state": "value",
            "value": None,
            "special": "inf" if total > 0 else "-inf",
        }
    return {"state": "value", "value": total, "special": None}


def _fmt_uptime_verdict(verdict: dict[str, Any]) -> str:
    """Render one TS uptime verdict; no decomposition here."""
    if verdict.get("state") != "ok":
        return "未知"
    tier = verdict.get("tier")
    if tier == "days":
        return (
            f"{verdict['days']}天 {verdict['hours']}小时 "
            f"{verdict['minutes']}分"
        )
    if tier == "hours":
        return (
            f"{verdict['hours']}小时 {verdict['minutes']}分 "
            f"{verdict['secs']}秒"
        )
    if tier == "minutes":
        return f"{verdict['minutes']}分 {verdict['secs']}秒"
    return f"{verdict['secs']}秒"


def _raise_uptime_error(verdict: dict[str, Any]) -> None:
    """Re-raise the int(inf/nan) failure the old code raised."""
    kind = verdict.get("error_kind")
    if kind == "overflow":
        raise OverflowError("cannot convert float infinity to integer")
    if kind == "value":
        raise ValueError("cannot convert float NaN to integer")


def _fmt_time(epoch: Any) -> str:
    try:
        return datetime.fromtimestamp(float(epoch), tz=UTC).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )
    except (TypeError, ValueError, OSError, OverflowError):
        return "未知"


def _fmt_bytes(num: Any) -> str:
    # 字节大小唯一权威 src.common.byte_format（rich）；坏值回既有「未知」
    try:
        return format_byte_size(num, decimals=1, binary_units=True)
    except ByteFormatError:
        return "未知"


def _unknown_line(section: dict[str, Any]) -> str:
    return f"未知（{section.get('reason', '无原因')}）"


def render_status_text(payload: dict[str, Any]) -> str:
    """把 /v1/status 的 payload 渲染成人读版（字段与接口一一对应）。

    分类判定（uptime 分解分档、各段 known/unknown 模式、备份
    时间来源/加密标签、unknown_fields 在位）唯一权威是 TS 核
    ``sidecar/src/status-render.ts``（IPC ``status.render``）；
    本函数只抽 typed facts（状态枚举桶、float() 转换结果、
    在位布尔）与渲染文本，路径/pid/备份 id/诊断文本不进
    IPC。核不可用 fail-closed 抛错，绝不编造渲染判定。
    """
    payload = dict_or_raise(payload, "status payload")
    from src.dual_engine.status_render import GLOBAL_SPACE, default_client

    uptime_fact = _uptime_fact(payload.get("uptime_seconds"))
    sections: dict[str, Any] = {}
    facts: dict[str, Any] = {"uptime": uptime_fact}
    extraction_errors: list[tuple[str, Exception]] = []
    for payload_key, fact_key in _SECTION_KEYS:
        raw_section = payload.get(payload_key)
        if raw_section is None:
            section = {}
        elif isinstance(raw_section, dict):
            section = raw_section
        else:
            raise ValueError(f"status section {payload_key} must be an object")
        status = section.get("status")
        sections[fact_key] = section
        facts[f"{fact_key}_status"] = (
            status if status in _KNOWN_STATUSES else "other"
        )
    gateway = sections["gateway"]
    facts["gateway_uptime"] = _uptime_fact(gateway.get("uptime_seconds"))
    backup = sections["backup"]
    facts["backup_timestamp_text_present"] = bool(
        backup.get("timestamp_text"))
    facts["backup_encrypted"] = bool(backup.get("encrypted"))
    unknown_fields = payload.get("unknown_fields") or []
    if not isinstance(unknown_fields, list) or not all(
        isinstance(x, str) for x in unknown_fields
    ):
        raise ValueError("unknown_fields must be a list of strings")
    facts["unknown_fields_present"] = bool(unknown_fields)

    verdict = default_client().call("render", GLOBAL_SPACE, facts)
    # 旧渲染顺序：顶层 uptime 的 int(inf/nan) 先于各段访问抛错；
    # 网关 uptime 只在网关 known 时求值，先于其余段访问抛错。
    _raise_uptime_error(verdict["uptime"])
    errors = dict(extraction_errors)

    def _section_error(key: str) -> None:
        # 段访问错误在该段渲染点抛，与旧渲染交错顺序一致
        # （如 runners 的 len(jobs) 先于 queue 段访问错误）。
        if key in errors:
            raise errors[key]

    _section_error("gateway")
    _raise_uptime_error(verdict["gateway_uptime"])

    lines = [
        f"Jarvis 运行状态（{payload.get('service', 'jarvis-gateway')}）",
        f"版本：{payload.get('version', '未知')}",
        f"运行时间：{_fmt_uptime_verdict(verdict['uptime'])}",
        f"采集时间：{_fmt_time(payload.get('timestamp'))}",
        "",
    ]

    if verdict["gateway_mode"] == "known":
        lines.append(
            f"网关：运行中（pid {gateway.get('pid', '未知')}，"
            f"已运行 {_fmt_uptime_verdict(verdict['gateway_uptime'])}）"
        )
    else:
        lines.append(f"网关：{_unknown_line(gateway)}")

    _section_error("runners")
    runners = sections["runners"]
    if verdict["runners_mode"] == "unknown":
        lines.append(f"执行器：{_unknown_line(runners)}")
    else:
        jobs = runners.get("registered_jobs") or []
        lines.append(
            f"执行器：{runners.get('status', '未知')}（本地排程器，"
            f"running={runners.get('running')}，已注册作业 {len(jobs)} 个，"
            f"死信 {runners.get('dead_letters', '未知')} 条）"
        )

    _section_error("queue")
    queue = sections["queue"]
    if verdict["queue_mode"] == "unknown":
        lines.append(f"队列：{_unknown_line(queue)}")
    else:
        lines.append(f"队列深度：{queue.get('depth', '未知')}（排队中）")

    _section_error("backup")
    if verdict["backup_mode"] == "unknown":
        lines.append(f"最近成功备份：{_unknown_line(backup)}")
    else:
        backup_time = (
            backup.get("timestamp_text")
            if verdict["backup_time_source"] == "text"
            else _fmt_time(backup.get("timestamp"))
        )
        lines.append(
            f"最近成功备份：{backup_time}"
            f"（{backup.get('backup_id', '未知')}，"
            f"{_fmt_bytes(backup.get('size_bytes'))}，"
            f"{'已加密' if verdict['encrypted_label'] else '未加密'}）"
        )

    _section_error("disk")
    disk = sections["disk"]
    if verdict["disk_mode"] == "unknown":
        lines.append(f"磁盘：{_unknown_line(disk)}")
    else:
        lines.append(
            f"磁盘（{disk.get('path', '未知')}）："
            f"{disk.get('used_percent', '未知')}% 已用，"
            f"剩余 {_fmt_bytes(disk.get('free_bytes'))} / "
            f"共 {_fmt_bytes(disk.get('total_bytes'))}"
            f"（{disk.get('status', '未知')}）"
        )

    _section_error("rate")
    rate = sections["rate"]
    if verdict["rate_mode"] == "unknown":
        lines.append(f"限流：{_unknown_line(rate)}")
    else:
        lines.append(f"限流：活动桶 {rate.get('active_buckets', '未知')} 个")

    _section_error("death")
    death = sections["death"]
    if verdict["death_mode"] == "unknown":
        lines.append(f"最近死亡报告：{_unknown_line(death)}")
    else:
        diagnosis = death.get("diagnosis") or {}
        lines.append(
            f"最近死亡报告：{death.get('path') or '未知'}"
            f"（{death.get('name', '未知')}，pid {death.get('pid', '未知')}，"
            f"死亡于 {death.get('died_at', '未知')}，"
            f"诊断：{diagnosis.get('cause', '未知')}）"
        )

    _section_error("unknown_fields")
    if verdict["unknown_fields_present"]:
        lines.append("")
        lines.append(f"未取到数据源的字段：{', '.join(unknown_fields)}")
    return "\n".join(lines)


def register_status_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register the ``status`` subcommand under the given argparse subparser."""
    p_status = subparsers.add_parser(
        "status", help="Show live system status (same data as GET /v1/status)"
    )
    p_status.add_argument(
        "--json", action="store_true", help="Print the raw status payload as JSON"
    )
    p_status.add_argument(
        "--url",
        default=None,
        help="Fetch from a running gateway instead of collecting in-process "
        "(e.g. http://127.0.0.1:8000)",
    )
    p_status.add_argument(
        "--token",
        default=None,
        help="Bearer token for --url (defaults to $JARVIS_API_TOKEN)",
    )


def handle_status_command(args: argparse.Namespace) -> int:
    """Dispatch ``status``: collect (or fetch) the payload, then render it."""
    try:
        if args.url:
            token = args.token or os.environ.get("JARVIS_API_TOKEN")
            payload = fetch_status_from_gateway(args.url, token)
        else:
            from src.gateway.status import collect_status

            payload = collect_status(None)
    except Exception as exc:  # noqa: BLE001 - CLI must report, not traceback
        print(f"状态采集失败：{exc}")
        return 1
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(render_status_text(payload))
    return 0
