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
import os
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any


def fetch_status_from_gateway(base_url: str, token: str | None = None) -> dict[str, Any]:
    """从正在跑的网关拉取 GET /v1/status（只读）。"""
    url = base_url.rstrip("/") + "/v1/status"
    request = urllib.request.Request(url, method="GET")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:500]
        raise RuntimeError(f"GET {url} 失败：HTTP {exc.code}：{detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法连接网关 {url}：{exc.reason}") from exc


def _fmt_uptime(seconds: Any) -> str:
    try:
        total = float(seconds or 0)
    except (TypeError, ValueError):
        return "未知"
    days, rem = divmod(int(total), 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if days:
        return f"{days}天 {hours}小时 {minutes}分"
    if hours:
        return f"{hours}小时 {minutes}分 {secs}秒"
    if minutes:
        return f"{minutes}分 {secs}秒"
    return f"{secs}秒"


def _fmt_time(epoch: Any) -> str:
    try:
        return datetime.fromtimestamp(float(epoch), tz=UTC).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )
    except (TypeError, ValueError, OSError, OverflowError):
        return "未知"


def _fmt_bytes(num: Any) -> str:
    try:
        value = float(num)
    except (TypeError, ValueError):
        return "未知"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(value) < 1024.0 or unit == "TiB":
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TiB"


def _unknown_line(section: dict[str, Any]) -> str:
    return f"未知（{section.get('reason', '无原因')}）"


def render_status_text(payload: dict[str, Any]) -> str:
    """把 /v1/status 的 payload 渲染成人读版（字段与接口一一对应）。"""
    lines = [
        f"Jarvis 运行状态（{payload.get('service', 'jarvis-gateway')}）",
        f"版本：{payload.get('version', '未知')}",
        f"运行时间：{_fmt_uptime(payload.get('uptime_seconds'))}",
        f"采集时间：{_fmt_time(payload.get('timestamp'))}",
        "",
    ]

    gateway = payload.get("gateway") or {}
    if gateway.get("status") == "alive":
        lines.append(
            f"网关：运行中（pid {gateway.get('pid', '未知')}，"
            f"已运行 {_fmt_uptime(gateway.get('uptime_seconds'))}）"
        )
    else:
        lines.append(f"网关：{_unknown_line(gateway)}")

    runners = payload.get("runners") or {}
    if runners.get("status") == "unknown":
        lines.append(f"执行器：{_unknown_line(runners)}")
    else:
        jobs = runners.get("registered_jobs") or []
        lines.append(
            f"执行器：{runners.get('status', '未知')}（本地排程器，"
            f"running={runners.get('running')}，已注册作业 {len(jobs)} 个，"
            f"死信 {runners.get('dead_letters', '未知')} 条）"
        )

    queue = payload.get("queue") or {}
    if queue.get("status") == "unknown":
        lines.append(f"队列：{_unknown_line(queue)}")
    else:
        lines.append(f"队列深度：{queue.get('depth', '未知')}（排队中）")

    backup = payload.get("last_successful_backup") or {}
    if backup.get("status") == "unknown":
        lines.append(f"最近成功备份：{_unknown_line(backup)}")
    else:
        lines.append(
            f"最近成功备份：{backup.get('timestamp_text') or _fmt_time(backup.get('timestamp'))}"
            f"（{backup.get('backup_id', '未知')}，{_fmt_bytes(backup.get('size_bytes'))}，"
            f"{'已加密' if backup.get('encrypted') else '未加密'}）"
        )

    disk = payload.get("disk") or {}
    if disk.get("status") == "unknown":
        lines.append(f"磁盘：{_unknown_line(disk)}")
    else:
        lines.append(
            f"磁盘（{disk.get('path', '未知')}）：{disk.get('used_percent', '未知')}% 已用，"
            f"剩余 {_fmt_bytes(disk.get('free_bytes'))} / 共 {_fmt_bytes(disk.get('total_bytes'))}"
            f"（{disk.get('status', '未知')}）"
        )

    rate = payload.get("rate_limit") or {}
    if rate.get("status") == "unknown":
        lines.append(f"限流：{_unknown_line(rate)}")
    else:
        lines.append(f"限流：活动桶 {rate.get('active_buckets', '未知')} 个")

    death = payload.get("last_death_report") or {}
    if death.get("status") == "unknown":
        lines.append(f"最近死亡报告：{_unknown_line(death)}")
    else:
        diagnosis = death.get("diagnosis") or {}
        lines.append(
            f"最近死亡报告：{death.get('path') or '未知'}"
            f"（{death.get('name', '未知')}，pid {death.get('pid', '未知')}，"
            f"死亡于 {death.get('died_at', '未知')}，"
            f"诊断：{diagnosis.get('cause', '未知')}）"
        )

    unknown_fields = payload.get("unknown_fields") or []
    if unknown_fields:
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
