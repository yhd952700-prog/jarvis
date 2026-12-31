"""六类故障的一键修复动作：幂等、可回退、每次都留证据与日志。

设计约束（与排障线同一套要求）
----------------------------
  * **不做"弹个提示"**：每个动作都真实改本机状态（换端口、改目录、移动损坏库、
    复制静态资源），并返回可核对的证据（改了什么、改完自检是什么结果）。
  * **幂等**：同一动作重复执行不会叠加破坏 —— 端口已换过就停在同一个空闲端口，
    目录已指向目标就不再改动，库已完好就不动文件，资源已补齐就不复制。
  * **可回退**：结果里带 ``revert`` 文案与 ``revert_action``（可调用对象），
    界面据此给出「回退这次操作」；回退本身也写日志。
  * **有日志**：每条动作按步骤写入 ``<日志目录>/repair.log``（轮转 5 MiB × 2），
    写前统一脱敏（``src.common.redaction.redact_text``），不会把用户名/Key 落盘。
  * **不假装**：拿不到事实就如实返回 ``ok=False`` 与中文原因，不写"已修复"。

本模块只操作本机，不导入网关业务代码；唯一的外部依赖是
``GatewayService``（由调用方传入，便于测试注入桩对象）。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file, read_bounded_text

import contextlib
import json
import logging
import os
import shutil
import socket
import sqlite3
import ssl
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from ..common.open_value import judged_base_url, judged_model_id, open_result_ok
from ..common.redaction import mask_user_path, redact_text
from ..common.restart_value import (
    judged_address,
    judged_error_text,
    judged_flag,
    judged_port,
    judged_timeout,
)
from ..common.sqlite_store import SQLITE_MAGIC as _SQLITE_MAGIC
from ..common.sqlite_connection import connect_sqlite, connect_sqlite_readonly
from ..logging_config import resolve_data_dir
from . import LOG_DIR, REPO_ROOT
from .diagnostics import _read_providers, probe_directory_writable
from .probe import http_json, port_is_free

logger = logging.getLogger(__name__)

#: 用户选择的补丁会写在这里；``JARVIS_DESKTOP_CONFIG`` 供演练/测试隔离。
CONFIG_ENV = "JARVIS_DESKTOP_CONFIG"
DATA_DIR_ENV = "JARVIS_DATA_DIR"
LOG_DIR_ENV = "JARVIS_LOG_DIR"
CONSOLE_DIST_ENV = "JARVIS_CONSOLE_DIST"
UI2_DIR_ENV = "JARVIS_UI2_DIR"

REPAIR_LOG_NAME = "repair.log"
REPAIR_LOG_MAX_BYTES = 5 * 1024 * 1024
REPAIR_LOG_BACKUPS = 2

#: 一条修复动作在日志里的统一字段顺序（人读日志时不用满屏找）。
_LOG_LOCK = threading.Lock()

_SQLITE_SIDECARS = ("-wal", "-shm", "-journal")
_MAX_DB_WALK = 2000
_MAX_DB_BYTES = 512 * 1024 * 1024

#: 端口换绑时默认等待 ``/v1/health`` 的上限（秒）。冷启动实测通常 5-15s。
START_TIMEOUT = 90.0


# ---------------------------------------------------------------------- #
# 日志（脱敏 + 轮转，不依赖全局 logging 配置）
# ---------------------------------------------------------------------- #
def repair_log_path(log_dir: str | Path | None = None) -> Path:
    """``repair.log`` 的位置：显式目录 > ``JARVIS_LOG_DIR`` > 桌面壳默认日志目录。"""
    base = log_dir or os.environ.get(LOG_DIR_ENV) or LOG_DIR
    return Path(base) / REPAIR_LOG_NAME


def _rotate_log(path: Path) -> None:
    try:
        if path.stat().st_size < REPAIR_LOG_MAX_BYTES:
            return
    except OSError:
        return
    for index in range(REPAIR_LOG_BACKUPS - 1, 0, -1):
        source = path.with_name(f"{path.name}.{index}")
        if source.exists():
            with contextlib.suppress(OSError):
                source.replace(path.with_name(f"{path.name}.{index + 1}"))
    with contextlib.suppress(OSError):
        path.replace(path.with_name(f"{path.name}.1"))


def _log(action: str, step: str, log_dir: str | Path | None = None, **fields: Any) -> None:
    """写一行 ``repair.log``。字段值统一脱敏；写失败不影响修复动作本身。"""
    path = repair_log_path(log_dir)
    detail = ""
    if fields:
        try:
            detail = " " + json.dumps(fields, ensure_ascii=False, default=str, sort_keys=True)
        except (TypeError, ValueError):
            detail = f" {fields}"
    line = f"{datetime.now().isoformat(timespec='seconds')} {action}.{step}{detail}"
    line = redact_text(line).replace("\r", " ").replace("\n", " ")
    with _LOG_LOCK:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            _rotate_log(path)
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            logger.warning("repair.log 写入失败（%s），动作本身继续", mask_user_path(str(path)))


def _result(
    action: str,
    *,
    ok: bool,
    changed: bool,
    summary: str,
    evidence: list[dict[str, Any]] | None = None,
    revert: str | None = None,
    revert_action: Any = None,
    log_dir: str | Path | None = None,
    mode: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "action": action,
        "ok": bool(ok),
        "changed": bool(changed),
        "summary": summary,
        "evidence": [item for item in (evidence or []) if item],
        "revert": revert,
        "revert_action": revert_action,
        "log": mask_user_path(str(repair_log_path(log_dir))),
    }
    if mode:
        payload["mode"] = mode
    _log(
        action,
        "result",
        log_dir=log_dir,
        ok=payload["ok"],
        changed=payload["changed"],
        summary=summary,
    )
    return payload


def _evidence(label: str, value: Any) -> dict[str, Any]:
    if isinstance(value, Path):
        value = mask_user_path(str(value))
    elif isinstance(value, str):
        value = mask_user_path(value)
    if isinstance(value, dict):
        value = {key: (mask_user_path(str(item)) if isinstance(item, Path) else item) for key, item in value.items()}
    return {"label": label, "value": value}


def _err(exc: BaseException) -> str:
    """异常只留类型与错误码：原文常带绝对路径（含用户名）。"""
    parts = [type(exc).__name__]
    winerror = getattr(exc, "winerror", None)
    errno = getattr(exc, "errno", None)
    if winerror:
        parts.append(f"winerror={winerror}")
    elif errno:
        parts.append(f"errno={errno}")
    return " ".join(parts)


# ---------------------------------------------------------------------- #
# 配置：数据目录的持久化与启动时应用
# ---------------------------------------------------------------------- #
def desktop_config_path() -> Path:
    """桌面壳的用户级配置（默认 ``%LOCALAPPDATA%\\Jarvis\\desktop.json``）。"""
    override = (os.environ.get(CONFIG_ENV) or "").strip()
    if override:
        return Path(override).expanduser()
    local = (os.environ.get("LOCALAPPDATA") or "").strip()
    base = Path(local) if local else Path.home()
    return base / "Jarvis" / "desktop.json"


def _read_config() -> dict[str, Any]:
    path = desktop_config_path()
    try:
        data = load_json_file(path)
    except FileNotFoundError:
        return {}  # 首次使用还没有配置，属正常
    except (OSError, ValueError) as exc:
        logger.warning(
            "桌面配置读取失败（%s：%s）：按默认数据目录继续，若数据实际在自定义目录，本次修复会找错位置",
            mask_user_path(str(path)),
            exc,
        )
        return {}
    return data if isinstance(data, dict) else {}


def _write_config(data: dict[str, Any]) -> Path:
    path = desktop_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    from src.common.atomic_write import atomic_write_text

    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2))
    return path


def saved_data_dir() -> Path | None:
    raw = str(_read_config().get("data_dir") or "").strip()
    return Path(raw).expanduser() if raw else None


def apply_saved_data_dir(log_dir: str | Path | None = None) -> dict[str, Any]:
    """启动时应用用户改过的数据目录。

    显式环境变量优先：``JARVIS_DATA_DIR`` 已被调用方设置（安装版启动器、演练脚本）
    时不再覆盖，避免"修复动作把别人的隔离实例改回真实目录"。
    保存的目录若已不可写，不硬套 —— 记日志并退回默认目录，保证还能启动。
    """
    if (os.environ.get(DATA_DIR_ENV) or "").strip():
        return {"applied": False, "reason": "环境变量已显式指定数据目录"}
    target = saved_data_dir()
    if target is None:
        return {"applied": False, "reason": "没有保存过数据目录"}
    probe = probe_directory_writable(target)
    if not probe.get("writable"):
        _log("data_dir", "saved_invalid", log_dir=log_dir, path=str(target))
        return {
            "applied": False,
            "reason": "保存的数据目录当前不可写，已退回默认目录",
            "path": mask_user_path(str(target)),
        }
    os.environ[DATA_DIR_ENV] = str(target)
    os.environ.setdefault(LOG_DIR_ENV, str(target / "logs"))
    _log("data_dir", "saved_applied", log_dir=log_dir, path=str(target))
    return {"applied": True, "path": mask_user_path(str(target))}


# ---------------------------------------------------------------------- #
# 1. 端口被占用 → 换端口并原地重启
# ---------------------------------------------------------------------- #
def switch_port(
    service: Any,
    *,
    requested: int | None = None,
    timeout: float = START_TIMEOUT,
    log_dir: str | Path | None = None,
) -> dict[str, Any]:
    """停掉网关、换到 ``requested`` 起的第一个空闲端口、原地重启。

    **幂等**：重复执行会停在同一个空闲端口（先停后起，上一个端口空出来后
    ``pick_port`` 又会选中它），不会每次往上漂一个端口。
    """
    action = "switch_port"
    original = judged_port(requested) or judged_port(getattr(service, "port", None))
    timeout = judged_timeout(timeout, START_TIMEOUT)
    if not original:
        return _result(
            action, ok=False, changed=False,
            summary="当前没有已知端口，无法换端口；请先启动服务。",
            log_dir=log_dir,
        )
    _log(action, "start", log_dir=log_dir, from_port=original, free=port_is_free(original))
    was_running = judged_flag(service.is_running())
    stop_result: dict[str, Any] = {"stopped": False}
    if was_running:
        stop_result = service.stop()
        _log(action, "stopped", log_dir=log_dir, **{k: stop_result.get(k) for k in ("stopped", "graceful", "forced", "elapsed")})

    service.port = original
    started = judged_flag(service.start(timeout=timeout, allow_port_fallback=True))
    new_port = judged_port(getattr(service, "port", None))
    base_url = judged_address(getattr(service, "base_url", None))
    health = http_json(f"{base_url}/v1/health", timeout=3.0) if base_url else {"ok": False}
    evidence = [
        _evidence("原端口", original),
        _evidence("现在端口", new_port),
        _evidence("停止结果", f"stopped={stop_result.get('stopped')} graceful={stop_result.get('graceful')}"),
        _evidence("新地址", base_url),
        _evidence("健康检查", f"{health.get('status')} {health.get('error') or ''}".strip()),
    ]
    if not started:
        reason = judged_error_text(getattr(service, "last_error", None)) or "网关未在限定时间内通过 /v1/health"
        _log(action, "failed", log_dir=log_dir, reason=reason)
        return _result(
            action, ok=False, changed=bool(new_port != original and was_running),
            summary=f"换端口失败：{reason}",
            evidence=evidence, log_dir=log_dir,
        )

    if new_port == original:
        summary = f"端口 {original} 已空闲，服务已在原地址 {base_url} 重新启动（未换端口）。"
    else:
        summary = f"网关已从 {original} 换到 {new_port} 并重启，新地址 {base_url}（书签需要更新）。"

    def _revert() -> dict[str, Any]:
        if judged_flag(service.is_running()):
            service.stop()
        service.port = original
        ok = judged_flag(service.start(timeout=timeout, allow_port_fallback=False))
        return _result(
            "switch_port.revert", ok=ok, changed=new_port != original,
            summary=(
                f"已回到端口 {original} 并重启，地址 {judged_address(getattr(service, 'base_url', None))}。"
                if ok else
                f"端口 {original} 仍被占用，无法回退；服务当前在 {judged_address(getattr(service, 'base_url', None))}。"
            ),
            evidence=[_evidence("端口", judged_port(getattr(service, "port", None))), _evidence("原错误", judged_error_text(getattr(service, "last_error", None)))],
            log_dir=log_dir,
        )

    _log(action, "ok", log_dir=log_dir, new_port=new_port)
    return _result(
        action, ok=True, changed=new_port != original, summary=summary,
        evidence=evidence,
        revert=f"停止服务并把端口改回 {original} 后重启（端口仍被占用时会失败并如实报错）。",
        revert_action=_revert, log_dir=log_dir,
    )


# ---------------------------------------------------------------------- #
# 2. 数据 / 日志目录不可写 → 改目录（自检通过才生效）
# ---------------------------------------------------------------------- #
def change_data_dir(
    new_dir: str | Path,
    *,
    service: Any = None,
    restart: bool = True,
    timeout: float = START_TIMEOUT,
    log_dir: str | Path | None = None,
) -> dict[str, Any]:
    """把网关的数据目录（日志随之）改到 ``new_dir``，写配置并重启验证。

    顺序刻意如此：**先真实写入探测，通过后才落配置**。探测失败就什么都不改，
    用户看到的是"这个目录也不能写 + 原因"。
    """
    action = "change_data_dir"
    restart = judged_flag(restart)
    timeout = judged_timeout(timeout, START_TIMEOUT)
    raw = new_dir.strip() if isinstance(new_dir, str) else str(new_dir) if isinstance(new_dir, Path) else ""
    if not raw:
        return _result(action, ok=False, changed=False, summary="没有选择目录。", log_dir=log_dir)
    target = Path(raw).expanduser()
    try:
        target = target.resolve()
    except OSError:
        target = Path(os.path.abspath(raw))
    previous = Path(os.environ.get(DATA_DIR_ENV) or resolve_data_dir())
    _log(action, "start", log_dir=log_dir, target=str(target), previous=str(previous))

    if target == previous:
        probe = probe_directory_writable(target)
        if probe.get("writable"):
            return _result(
                action, ok=True, changed=False,
                summary=f"数据目录已经指向 {mask_user_path(str(target))}，且当前可写，无需改动。",
                evidence=[_evidence("目录", target), _evidence("写入探测", "通过")],
                log_dir=log_dir,
            )

    if target.is_file():
        return _result(
            action, ok=False, changed=False,
            summary=f"{mask_user_path(str(target))} 是一个文件，不能作为数据目录。",
            log_dir=log_dir,
        )

    try:
        target.mkdir(parents=True, exist_ok=True)
        (target / "logs").mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        _log(action, "mkdir_failed", log_dir=log_dir, error=_err(exc))
        return _result(
            action, ok=False, changed=False,
            summary=f"无法创建目录（{_err(exc)}），没有做任何改动。",
            evidence=[_evidence("目标目录", target)],
            log_dir=log_dir,
        )

    probe = probe_directory_writable(target)
    logs_probe = probe_directory_writable(target / "logs")
    if not probe.get("writable") or not logs_probe.get("writable"):
        reason = (probe.get("error") or logs_probe.get("error") or {}).get("type") or "未知原因"
        _log(action, "not_writable", log_dir=log_dir, error=reason)
        return _result(
            action, ok=False, changed=False,
            summary=f"目标目录写入探测失败（{reason}），没有改动配置；请换一个当前用户可写的目录。",
            evidence=[_evidence("数据目录探测", probe), _evidence("日志目录探测", logs_probe)],
            log_dir=log_dir,
        )

    stop_result: dict[str, Any] = {"stopped": False}
    restarted: dict[str, Any] = {"attempted": False}
    if restart and service is not None:
        if judged_flag(service.is_running()):
            stop_result = service.stop()

    config_path = _write_config({**_read_config(), "data_dir": str(target)})
    read_back = saved_data_dir()
    if read_back != target:
        return _result(
            action, ok=False, changed=False,
            summary="配置写入后回读不一致，已放弃切换（数据目录仍是原值）。",
            evidence=[_evidence("配置", config_path), _evidence("回读", read_back)],
            log_dir=log_dir,
        )

    os.environ[DATA_DIR_ENV] = str(target)
    os.environ[LOG_DIR_ENV] = str(target / "logs")

    if restart and service is not None:
        restarted = {"attempted": True, "started": judged_flag(service.start(timeout=timeout, allow_port_fallback=False))}
        restarted["error"] = judged_error_text(getattr(service, "last_error", None))
        restarted["address"] = judged_address(getattr(service, "base_url", None))

    post = probe_directory_writable(target)
    health = http_json(f"{judged_address(getattr(service, 'base_url', None))}/v1/health", timeout=3.0) if (service and judged_address(getattr(service, 'base_url', None))) else {"ok": False}
    evidence = [
        _evidence("新数据目录", target),
        _evidence("原数据目录", previous),
        _evidence("写入自检", "通过" if post.get("writable") else "未通过"),
        _evidence("配置", config_path),
        _evidence("网关重启", restarted.get("started") if restarted.get("attempted") else "未重启"),
        _evidence("健康检查", f"{health.get('status')} {health.get('error') or ''}".strip()),
        _evidence("停止结果", f"stopped={stop_result.get('stopped')}"),
    ]
    if restarted.get("attempted") and not restarted.get("started"):
        _log(action, "restart_failed", log_dir=log_dir, error=restarted.get("error"))
        return _result(
            action, ok=False, changed=True,
            summary=(
                f"目录已改为 {mask_user_path(str(target))} 且写入自检通过，"
                f"但网关重启失败：{restarted.get('error') or '未知原因'}"
            ),
            evidence=evidence,
            revert=(
                f"把数据目录改回 {mask_user_path(str(previous))}"
                "（设置 JARVIS_DATA_DIR，或再次执行「改数据目录」选原目录）。"
            ),
            log_dir=log_dir,
        )

    summary = (
        f"数据目录已改到 {mask_user_path(str(target))}，写入自检通过"
        + ("，网关已按新目录重启。" if restarted.get("started") else "，网关未运行，下次启动生效。")
    )

    def _revert() -> dict[str, Any]:
        return change_data_dir(
            previous, service=service, restart=restart, timeout=timeout, log_dir=log_dir
        )

    _log(action, "ok", log_dir=log_dir, target=str(target))
    return _result(
        action, ok=True, changed=True, summary=summary, evidence=evidence,
        revert=f"把数据目录改回 {mask_user_path(str(previous))}（新目录里的文件不会被自动搬回）。",
        revert_action=_revert, log_dir=log_dir,
    )


# ---------------------------------------------------------------------- #
# 3. 模型 Key 无效 → 打开对应模型的设置页
# ---------------------------------------------------------------------- #
def model_settings_target(service: Any, model_id: str | None = None) -> dict[str, Any]:
    """返回控制台「系统设置」地址 + 要用户处理的模型。

    这一版驾驶舱产物不支持"定位到某个模型的 Key 输入框"（前端没有该深链参数），
    所以这里只做**真跳转**（``?p=settings`` 是构建产物里真实支持的路由），并
    如实说明不能自动聚焦，不假装已经聚焦。
    """
    # 不写死 8080：网关未启动/未分配端口时宁可返回空地址，由调用方拦截，
    # 也不能把 8080 上别人的页面当成"设置页"打开。
    base = judged_base_url(getattr(service, "base_url", None))
    url = f"{base}/?p=settings" if base else ""
    return {
        "url": url,
        "model": judged_model_id(model_id),
        "focus_supported": False,
        "note": (
            "已打开「系统设置」页并在剪贴板放入模型名；当前驾驶舱构建产物没有"
            "“定位到某个模型编辑框”的深链，需要在该页手动点「编辑」后填写 Key。"
        )
        if url
        else "网关尚未启动，无法打开设置页；请先在托盘菜单点「重新启动服务」。",
    }


def open_model_settings(
    service: Any,
    model_id: str | None = None,
    *,
    opener: Any = None,
    clipboard: Any = None,
    log_dir: str | Path | None = None,
) -> dict[str, Any]:
    """打开设置页并把模型名写进剪贴板（``opener`` / ``clipboard`` 可注入，便于测试）。"""
    target = model_settings_target(service, model_id)
    opened = False
    error: str | None = None
    if not target["url"]:
        error = "gateway_not_ready"
    elif opener is not None and not callable(opener):
        error = "opener_unavailable"
    else:
        try:
            result = (opener or (lambda url: None))(target["url"])
            opened = open_result_ok(result)
            if not opened:
                error = "opener_refused"
        except Exception as exc:  # noqa: BLE001 - 打不开浏览器也要给出可复制的地址
            error = _err(exc)
    copied = False
    if target["model"] and callable(clipboard):
        try:
            copied = open_result_ok(clipboard(target["model"]))
        except Exception as exc:  # noqa: BLE001 - 剪贴板被占用不影响跳转
            _log("open_model_settings", "clipboard_failed", log_dir=log_dir, error=_err(exc))
    _log("open_model_settings", "open", log_dir=log_dir, opened=opened, model=target["model"])
    evidence = [
        _evidence("地址", target["url"]),
        _evidence("模型", target["model"] or "（未指定，设置页里手动选择）"),
        _evidence("剪贴板", "已写入模型名" if copied else "未写入"),
    ]
    summary = (
        f"已打开系统设置页：{target['url']}。"
        + ("模型名已放入剪贴板。" if copied else "")
        + "这一版界面不能自动把光标放进 Key 输入框，需要点「编辑」后填写。"
        if opened
        else f"没能自动打开贾维斯窗口（{error}）；请在贾维斯窗口里手动进入设置页。"
    )
    return _result(
        "open_model_settings",
        ok=opened,
        changed=False,
        summary=summary,
        evidence=evidence,
        log_dir=log_dir,
    )


# ---------------------------------------------------------------------- #
# 4. 网络 / DNS / TCP 不通 → 分步测连接
# ---------------------------------------------------------------------- #
def probe_connection(url: str, *, timeout: float = 5.0, log_dir: str | Path | None = None) -> dict[str, Any]:
    """按 DNS → TCP → HTTP 三步实测，返回失败在哪一步、哪个域名。

    只发一次不携带任何凭据的请求（GET，无 Authorization），不会触发计费调用；
    代理一律绕开 —— 否则本机代理会让"直连不通"看起来像"服务挂了"。
    """
    action = "probe_connection"
    raw = str(url or "").strip()
    target = raw if "://" in raw else f"https://{raw}"
    parsed = urlsplit(target)
    host = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    steps: list[dict[str, Any]] = []
    failed_step: str | None = None
    detail = ""

    if not host:
        return _result(
            action, ok=False, changed=False,
            summary=f"地址无效：{raw or '（空）'}",
            evidence=[_evidence("地址", raw)], log_dir=log_dir,
        )

    started = time.perf_counter()
    addresses: list[str] = []
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        addresses = sorted({item[4][0] for item in infos})
        steps.append({"step": "dns", "ok": True, "detail": f"解析到 {', '.join(addresses[:3])}"})
    except (socket.gaierror, OSError, UnicodeError) as exc:
        failed_step = "dns"
        detail = f"域名解析失败（{_err(exc)}）"
        steps.append({"step": "dns", "ok": False, "detail": detail})
        _log(action, "dns_failed", log_dir=log_dir, host=host, error=_err(exc))
        return _result(
            action, ok=False, changed=False,
            summary=f"{host}:{port} DNS 解析失败（{_err(exc)}）：域名不存在、DNS 不可用或被公司网络拦截。",
            evidence=[_evidence("域名", host), _evidence("端口", port), _evidence("DNS", detail)],
            log_dir=log_dir,
        )
    dns_ms = round((time.perf_counter() - started) * 1000, 1)

    tcp_started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
        tcp_ms = round((time.perf_counter() - tcp_started) * 1000, 1)
        steps.append({"step": "tcp", "ok": True, "detail": f"TCP 已连通（{tcp_ms} ms）"})
    except OSError as exc:
        failed_step = "tcp"
        tcp_ms = round((time.perf_counter() - tcp_started) * 1000, 1)
        detail = f"TCP 连接失败（{_err(exc)}）"
        steps.append({"step": "tcp", "ok": False, "detail": detail})
        _log(action, "tcp_failed", log_dir=log_dir, host=host, port=port, error=_err(exc))
        return _result(
            action, ok=False, changed=False,
            summary=(
                f"{host}:{port} 域名能解析（{', '.join(addresses[:2])}），但 TCP 连不上"
                f"（{_err(exc)}）：端口被封、防火墙拦截，或需要走代理。"
            ),
            evidence=[
                _evidence("域名", host), _evidence("端口", port),
                _evidence("DNS", f"ok {dns_ms}ms"), _evidence("TCP", detail),
            ],
            log_dir=log_dir,
        )

    status: int | None = None
    http_ok = False
    http_detail = ""
    http_started = time.perf_counter()
    try:
        request = urllib.request.Request(target, method="GET")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            status = int(response.status)
            http_ok = True
            http_detail = f"HTTP {status}"
    except urllib.error.HTTPError as exc:
        # 401/403/404 都说明"网络通、服务在"，对连通性判断是成功。
        status = int(exc.code)
        http_ok = True
        http_detail = f"HTTP {status}（服务有响应）"
    except ssl.SSLError as exc:
        http_detail = f"TLS 握手失败（{_err(exc)}）"
    except (urllib.error.URLError, OSError, ValueError) as exc:
        http_detail = f"HTTP 请求失败（{_err(exc)}）"
    http_ms = round((time.perf_counter() - http_started) * 1000, 1)
    steps.append({"step": "http", "ok": http_ok, "detail": f"{http_detail}（{http_ms} ms）"})
    if not http_ok:
        failed_step = "http"

    _log(
        action, "done", log_dir=log_dir,
        host=host, port=port, dns_ms=dns_ms, tcp_ms=tcp_ms, http_ms=http_ms,
        http_ok=http_ok, status=status,
    )
    if failed_step:
        summary = (
            f"{host}:{port} DNS 与 TCP 都通，但 HTTP 这一步失败：{http_detail}。"
            "多为 TLS 证书、代理或网关侧拒绝。"
        )
    else:
        summary = f"{host}:{port} 三步都通：DNS → TCP → HTTP（{http_detail}）。"

    return _result(
        action, ok=not failed_step, changed=False, summary=summary,
        evidence=[
            _evidence("域名", host), _evidence("端口", port),
            _evidence("DNS", f"ok {dns_ms}ms"),
            _evidence("TCP", f"ok {tcp_ms}ms"),
            _evidence("HTTP", f"{http_detail} {http_ms}ms"),
        ],
        log_dir=log_dir,
    )


def configured_endpoints() -> list[dict[str, Any]]:
    """已配置模型的名称 / 地址（只读，不解密任何密钥）。"""
    registry = _read_providers()
    items = []
    for model in registry.get("models") or []:
        url = str(model.get("base_url") or "").strip()
        if not url:
            continue
        items.append(
            {
                "name": model.get("name"),
                "provider": model.get("provider"),
                "base_url": url,
                "has_key": model.get("has_key"),
            }
        )
    return items


def probe_endpoints(urls: list[str], *, timeout: float = 5.0, log_dir: str | Path | None = None) -> dict[str, Any]:
    """逐个测连接（只测连接，不发任何带凭据的请求）。"""
    results = [probe_connection(url, timeout=timeout, log_dir=log_dir) for url in urls]
    ok = bool(results) and all(item.get("ok") for item in results)
    summary = (
        "全部端点三步都通。" if ok and results
        else ("没有可测试的模型端点（模型未填 base_url）。" if not results
              else "；".join(item["summary"] for item in results if not item.get("ok")))
    )
    return _result(
        "probe_endpoints", ok=ok, changed=False, summary=summary,
        evidence=[_evidence(url, item.get("summary")) for url, item in zip(urls, results, strict=False)],
        log_dir=log_dir,
    )


# ---------------------------------------------------------------------- #
# 5. 本地库损坏 → 从备份恢复 / 重建空库（原件保留）
# ---------------------------------------------------------------------- #
def _sqlite_candidates(data_dir: Path) -> list[Path]:
    found: list[Path] = []
    try:
        for root, dirs, names in os.walk(data_dir):
            dirs[:] = sorted(
                item for item in dirs
                if item not in {"node_modules", ".git", "__pycache__"} and not item.startswith("recovered-")
            )
            for name in sorted(names):
                if name.endswith(_SQLITE_SIDECARS):
                    continue
                path = Path(root) / name
                try:
                    if path.stat().st_size <= 0 or path.stat().st_size > _MAX_DB_BYTES:
                        continue
                    with open(path, "rb") as handle:
                        header = handle.read(16)
                except OSError:
                    continue
                if header == _SQLITE_MAGIC:
                    found.append(path)
                if len(found) >= _MAX_DB_WALK:
                    return found
    except OSError:
        return found
    return found


def quick_check(path: Path) -> str:
    """``ok`` / ``failed``（确认损坏）/ ``error``（这次没检查成）。

    损坏的库常常在 ``PRAGMA quick_check`` 这一步就抛异常（"not a database" /
    "malformed"），所以异常也要按错误原文归类，不能一律当作"没检查成"。
    """
    try:
        conn = connect_sqlite_readonly(path, busy_timeout_ms=2000)
    except sqlite3.Error as exc:
        return "failed" if _is_corruption_error(exc) else "error"
    try:
        rows = conn.execute("PRAGMA quick_check").fetchall()
        messages = [str(row[0]) for row in rows if row]
        if messages and all(item.lower() == "ok" for item in messages):
            return "ok"
        return "failed" if messages else "error"
    except sqlite3.Error as exc:
        return "failed" if _is_corruption_error(exc) else "error"
    finally:
        conn.close()


def _is_corruption_error(exc: BaseException) -> bool:
    detail = str(exc).lower()
    return any(
        token in detail
        for token in ("malformed", "corrupt", "not a database", "disk image")
    )


def _backup_for(path: Path, data_dir: Path) -> Path | None:
    name = path.name
    for candidate in (
        path.with_name(name + ".bak"),
        data_dir / "backups" / name,
        path.parent / "backups" / name,
    ):
        try:
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
        except OSError:
            continue
    return None


def _new_timestamp_dir(data_dir: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = data_dir / f"recovered-{stamp}"
    index = 2
    while target.exists():
        target = data_dir / f"recovered-{stamp}-{index}"
        index += 1
    return target


def recover_database(
    *,
    data_dir: str | Path | None = None,
    mode: str = "rebuild",
    service: Any = None,
    timeout: float = START_TIMEOUT,
    log_dir: str | Path | None = None,
) -> dict[str, Any]:
    """把损坏的 SQLite 文件移到 ``recovered-<时间戳>``，再恢复备份或重建空库。

    ``mode="rebuild"`` 重建空库（原有数据进 recovered 目录，不删）；
    ``mode="restore"`` 优先用 ``<name>.bak`` / ``backups/<name>``，找不到就重建。
    """
    action = "recover_database"
    timeout = judged_timeout(timeout, START_TIMEOUT)
    root = Path(data_dir) if isinstance(data_dir, (str, Path)) and str(data_dir).strip() else resolve_data_dir()
    _log(action, "start", log_dir=log_dir, root=str(root), mode=mode)
    if not root.is_dir():
        return _result(
            action, ok=False, changed=False,
            summary=f"数据目录不存在或不可访问：{mask_user_path(str(root))}",
            log_dir=log_dir,
        )
    candidates = _sqlite_candidates(root)
    corrupt = [path for path in candidates if quick_check(path) == "failed"]
    if not corrupt:
        return _result(
            action, ok=True, changed=False,
            summary=f"没有发现损坏的数据库（{len(candidates)} 个文件通过 quick_check），未做任何改动。",
            evidence=[_evidence("检查文件数", len(candidates))],
            log_dir=log_dir,
        )

    was_running = service is not None and judged_flag(service.is_running())
    stop_result: dict[str, Any] = {"stopped": False}
    if was_running:
        stop_result = service.stop()

    recovered_dir = _new_timestamp_dir(root)
    moved: list[str] = []
    rebuilt: list[str] = []
    restored: list[str] = []
    failed: list[str] = []
    for path in corrupt:
        relative = path.relative_to(root)
        backup = _backup_for(path, root) if mode == "restore" else None
        try:
            recovered_dir.mkdir(parents=True, exist_ok=True)
            destination = recovered_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(destination))
            moved.append(relative.as_posix())
            for suffix in _SQLITE_SIDECARS:
                sidecar = path.with_name(path.name + suffix)
                if sidecar.exists():
                    shutil.move(str(sidecar), str(destination.with_name(destination.name + suffix)))
            if backup is not None:
                shutil.copy2(backup, path)
                restored.append(f"{relative.as_posix()} ← {backup.name}")
            else:
                with contextlib.suppress(sqlite3.Error):
                    connect_sqlite(str(path)).close()
                if not path.exists():
                    path.touch()
                rebuilt.append(relative.as_posix())
            if quick_check(path) != "ok":
                failed.append(relative.as_posix())
        except OSError as exc:
            failed.append(f"{relative.as_posix()}（{_err(exc)}）")

    restarted: dict[str, Any] = {"attempted": False}
    if was_running:
        restarted = {"attempted": True, "started": judged_flag(service.start(timeout=timeout, allow_port_fallback=False))}
        restarted["error"] = judged_error_text(getattr(service, "last_error", None))
        restarted["address"] = judged_address(getattr(service, "base_url", None))
    health = http_json(f"{judged_address(getattr(service, 'base_url', None))}/v1/health", timeout=3.0) if (service and judged_address(getattr(service, 'base_url', None))) else {"ok": False}

    evidence = [
        _evidence("损坏文件", moved),
        _evidence("原件保留", recovered_dir),
        _evidence("恢复方式", "从备份恢复：" + "、".join(restored) if restored else "重建空库：" + "、".join(rebuilt)),
        _evidence("恢复后 quick_check", "失败：" + "、".join(failed) if failed else "通过"),
        _evidence("停止结果", f"stopped={stop_result.get('stopped')}"),
        _evidence("网关重启", restarted.get("started") if restarted.get("attempted") else "未重启"),
        _evidence("健康检查", f"{health.get('status')} {health.get('error') or ''}".strip()),
    ]
    ok = not failed
    summary = (
        f"已把 {len(moved)} 个损坏文件移到 {recovered_dir.name}，"
        + ("并用备份恢复。" if restored else "并重建了空库（原有数据仍在该目录里）。")
        + ("恢复后 quick_check 未通过：" + "、".join(failed) if failed else "恢复后 quick_check 通过。")
    )

    def _revert() -> dict[str, Any]:
        if service is not None and judged_flag(service.is_running()):
            service.stop()
        restored_count = 0
        for relative in moved:
            source = recovered_dir / relative
            if not source.exists():
                continue
            target = root / relative
            try:
                target.unlink(missing_ok=True)
                for suffix in _SQLITE_SIDECARS:
                    target.with_name(target.name + suffix).unlink(missing_ok=True)
                shutil.move(str(source), str(target))
                restored_count += 1
            except OSError as exc:
                # 回滚是逐文件尽力而为：单个库恢复失败不影响其余库，但必须
                # 留下失败对象与原因，否则用户只看到「恢复数量不对」。
                _log(
                    "recover_database",
                    "revert_failed",
                    log_dir=log_dir,
                    file=relative,
                    error=f"{type(exc).__name__}: {exc}",
                )
        restarted_ok = None
        if service is not None:
            restarted_ok = judged_flag(service.start(timeout=judged_timeout(timeout, START_TIMEOUT), allow_port_fallback=False))
        _log("recover_database", "reverted", log_dir=log_dir, files=restored_count)
        return _result(
            "recover_database.revert", ok=restored_count == len(moved), changed=restored_count > 0,
            summary=f"已把 {restored_count}/{len(moved)} 个原件移回原位"
            + ("，网关已重启。" if restarted_ok else "。"),
            evidence=[_evidence("移回文件数", restored_count)],
            log_dir=log_dir,
        )

    _log(action, "ok" if ok else "partial", log_dir=log_dir, moved=len(moved), failed=len(failed))
    return _result(
        action, ok=ok, changed=bool(moved), summary=summary, evidence=evidence,
        revert=f"把 {recovered_dir.name} 里的文件移回原位置（会覆盖重建的空库），需要先停止服务。",
        revert_action=_revert, log_dir=log_dir,
    )


# ---------------------------------------------------------------------- #
# 6. 静态资源缺失 → 重新展开前端资源
# ---------------------------------------------------------------------- #
def _env_dir_default(env_var: str, fallback: Path) -> Path:
    """env 目录覆盖唯一判定（backend-five23）：console/ui2 两处
    此前逐字复制 strip+expanduser+回落仓库目录。"""
    configured = (os.environ.get(env_var) or "").strip()
    if configured:
        return Path(configured).expanduser()
    return fallback


def console_dir_default() -> Path:
    """旧 console 残留目录（present-only 修复面，2026-12-24 已删树）。

    安装布局旧 ``console/`` 或 env 残留；不存在也如实返回该路径，
    由 asset_state 按在位才查标注，不作现行入口。
    """
    return _env_dir_default(CONSOLE_DIST_ENV, REPO_ROOT / "console")


def ui2_dir_default() -> Path:
    """ui2 工作台目录：与桌面服务/诊断 ``JARVIS_UI2_DIR`` 同一契约。"""
    return _env_dir_default(UI2_DIR_ENV, REPO_ROOT / "ui2-workbench")


def _asset_references(dist: Path) -> list[str]:
    from .diagnostics import _ASSET_REF_RE, _local_asset_path

    try:
        html = read_bounded_text(dist / "index.html", errors="replace")
    except OSError:
        return []
    found: list[str] = []
    for match in _ASSET_REF_RE.finditer(html):
        relative = _local_asset_path(dist, match.group(1))
        if relative and relative not in found:
            found.append(relative)
    return found


def _source_candidates(target: Path, name: str = "console") -> list[Path]:
    """可以"重新展开"的来源目录：安装包 payload 优先，其次仓库产物。"""
    roots = [
        REPO_ROOT / "dist" / "payload" / "app" / name,
        REPO_ROOT / name,
    ]
    sources: list[Path] = []
    for candidate in roots:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved == target.resolve() or not (candidate / "index.html").is_file():
            continue
        if resolved not in [item.resolve() for item in sources]:
            sources.append(candidate)
    return sources


def _surface_state(dist: Path, prefix: str) -> dict[str, Any]:
    """单前端面状态：index 引用逐个核在位，missing 带面名前缀。"""
    index_present = (dist / "index.html").is_file()
    if index_present:
        references = _asset_references(dist)
        missing_rel = [item for item in references if not (dist / item).is_file()]
    else:
        references = []
        missing_rel = ["index.html"]
    return {
        "dist": mask_user_path(str(dist)),
        "present": dist.is_dir(),
        "index_present": index_present,
        "references": len(references),
        "missing": [f"{prefix}/{item}" for item in missing_rel],
        "missing_rel": missing_rel,
    }


def asset_state(
    console_dir: str | Path | None = None,
    ui2_dir: str | Path | None = None,
) -> dict[str, Any]:
    """当前前端静态资源状态（只读，供界面展示与修复前后对比）。

    ui2 为必查主面（唯一前端权威，console 退役步3）：ui2 缺失即
    报缺，旧包在位不顶替。旧 console 为回滚面，整树缺席（步1
    删除落定态）只标注 present=False 不报缺失、更不由修复复活；
    在位但残缺仍报（回滚面不放松）。显式传入 ``console_dir``
    视为调用方钉住该面，照查。
    """
    ui2_dist = Path(ui2_dir) if ui2_dir else ui2_dir_default()
    legacy_dist = Path(console_dir) if console_dir else console_dir_default()
    ui2 = _surface_state(ui2_dist, "ui2-workbench")
    legacy_present = console_dir is not None or legacy_dist.is_dir()
    legacy = _surface_state(legacy_dist, "console")
    if not legacy_present:
        legacy = {**legacy, "missing": [], "missing_rel": []}
    return {
        # 顶层字段为 ui2 主面（旧读者兼容）；两面明细在 ui2/legacy。
        "dist": ui2["dist"],
        "index_present": ui2["index_present"],
        "references": ui2["references"] + legacy["references"],
        "missing": [*ui2["missing"], *legacy["missing"]],
        "sources": [
            mask_user_path(str(item))
            for item in _source_candidates(ui2_dist, "ui2-workbench")
        ],
        "ui2": {k: v for k, v in ui2.items() if k != "missing_rel"},
        "legacy_console": {
            **{k: v for k, v in legacy.items() if k != "missing_rel"},
            "present": legacy_present,
            "configured": bool((os.environ.get(CONSOLE_DIST_ENV) or "").strip()),
        },
    }


def _best_source(missing: list[str], sources: list[Path]) -> Path | None:
    """挑一个能真正补齐的来源：优先"全都有"，否则取命中最多的一份。

    安装包 payload 与仓库构建产物可能是**两次构建**，文件名（带 hash）对不上；
    只要 index.html 引用的是这一份构建，就只能用对应那一份补，拿错来源会
    补 0 个文件还报成功。
    """
    best: tuple[int, Path] | None = None
    for candidate in sources:
        hits = sum(1 for relative in missing if (candidate / relative).is_file())
        if hits == len(missing):
            return candidate
        if hits and (best is None or hits > best[0]):
            best = (hits, candidate)
    return best[1] if best else None


def _repair_surface(
    dist: Path,
    prefix: str,
    sources: list[Path],
    log_dir: str | Path | None = None,
) -> tuple[list[Path], list[str], Path | None, str | None]:
    """补齐单面缺失文件（只新增不覆盖）。

    返回 (新建绝对路径, 带前缀新建相对路径, 所用来源, 失败原因)。
    失败原因 ``no_source`` / ``no_matching_source``，与旧单面语义一致。
    """
    state = _surface_state(dist, prefix)
    missing_rel = list(state["missing_rel"])
    if not missing_rel:
        return [], [], None, None
    if not sources:
        return [], [], None, "no_source"
    if state["index_present"]:
        source = _best_source(missing_rel, sources)
        if source is None:
            return [], [], None, "no_matching_source"
    else:
        source = sources[0]
    created_paths: list[Path] = []
    created: list[str] = []
    # index.html 在：按引用逐个补；index.html 缺失：整目录展开。
    wanted = missing_rel if state["index_present"] else _walk_files(source)
    for relative in wanted:
        origin = source / relative
        destination = dist / relative
        try:
            if not origin.is_file() or destination.exists():
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origin, destination)
            created_paths.append(destination)
            created.append(f"{prefix}/{relative}")
        except OSError as exc:
            _log("repair_static_assets", "copy_failed", log_dir=log_dir, file=relative, error=_err(exc))
    return created_paths, created, source, None


def repair_static_assets(
    *,
    console_dir: str | Path | None = None,
    ui2_dir: str | Path | None = None,
    sources: list[str | Path] | None = None,
    ui2_sources: list[str | Path] | None = None,
    service: Any = None,
    log_dir: str | Path | None = None,
) -> dict[str, Any]:
    """从安装包 payload（或仓库产物）补齐缺失的前端文件。

    ui2 必查必补；旧 console 在位（或显式钉住）才查才补，整树
    缺席不复活（console 退役步1/3）。只**新增**不覆盖：已存在
    的文件一个字节都不动，因此天然可回退（回退即删本次新增）。
    ``sources`` / ``ui2_sources`` 可显式指定来源目录（演练/测试
    用临时副本，不必碰真实产物目录）。
    """
    action = "repair_static_assets"
    ui2_dist = Path(ui2_dir) if ui2_dir else ui2_dir_default()
    legacy_dist = Path(console_dir) if console_dir else console_dir_default()
    legacy_present = console_dir is not None or legacy_dist.is_dir()
    _log(action, "start", log_dir=log_dir, dist=str(ui2_dist))
    state = asset_state(legacy_dist if legacy_present else None, ui2_dist)
    if not state["missing"]:
        return _result(
            action, ok=True, changed=False,
            summary=f"静态资源齐全（{state['references']} 个引用都在），无需改动。",
            evidence=[_evidence("目录", state["dist"]), _evidence("引用数", state["references"])],
            log_dir=log_dir,
        )

    surfaces: list[tuple[Path, str, list[Path]]] = [
        (
            ui2_dist,
            "ui2-workbench",
            _source_candidates(ui2_dist, "ui2-workbench")
            if ui2_sources is None
            else [Path(item) for item in ui2_sources],
        )
    ]
    if legacy_present:
        surfaces.append(
            (
                legacy_dist,
                "console",
                _source_candidates(legacy_dist, "console")
                if sources is None
                else [Path(item) for item in sources],
            )
        )

    created_paths: list[Path] = []
    created: list[str] = []
    used_sources: list[str] = []
    failures: list[str] = []
    for dist, prefix, surface_sources in surfaces:
        paths, names, source, failure = _repair_surface(
            dist, prefix, surface_sources, log_dir
        )
        created_paths.extend(paths)
        created.extend(names)
        if source is not None:
            used_sources.append(mask_user_path(str(source)))
        if failure:
            failures.append(failure)

    after = asset_state(legacy_dist if legacy_present else None, ui2_dist)
    if failures and not created:
        _log(action, failures[0], log_dir=log_dir, missing=len(state["missing"]))
        if "no_matching_source" in failures:
            summary = (
                f"缺少 {len(state['missing'])} 个前端文件，本机找到的副本都不是同一版构建"
                "（文件名对不上），无法安全补齐；请用同一个安装包重新安装。"
            )
        else:
            summary = (
                f"缺少 {len(state['missing'])} 个前端文件，且本机没有可展开的副本（安装包 payload 不在）。"
                "请用同一个安装包重新安装（修复安装），不要只复制可执行文件。"
            )
        return _result(
            action, ok=False, changed=False, mode="reinstall",
            summary=summary,
            evidence=[_evidence("目录", state["dist"]), _evidence("缺失", state["missing"][:10])],
            log_dir=log_dir,
        )

    http_status: Any = None
    if service is not None and service.base_url:
        http_status = http_json(f"{service.base_url}/", timeout=3.0).get("status")
    evidence = [
        _evidence("目录", after["dist"]),
        _evidence("来源", "、".join(used_sources) or "无"),
        _evidence("补齐文件", created[:20] or "无"),
        _evidence("修复后缺失", after["missing"][:10] or "无"),
        _evidence("HTTP /", http_status),
    ]
    ok = not after["missing"]
    summary = (
        f"已补齐 {len(created)} 个文件，修复后静态资源齐全。"
        if ok else
        f"补齐了 {len(created)} 个文件，但仍缺 {len(after['missing'])} 个：{'、'.join(after['missing'][:5])}；请重新安装。"
    )

    def _revert() -> dict[str, Any]:
        removed = 0
        for path in created_paths:
            with contextlib.suppress(OSError):
                path.unlink()
                removed += 1
        _log("repair_static_assets", "reverted", log_dir=log_dir, removed=removed)
        return _result(
            "repair_static_assets.revert", ok=True, changed=removed > 0,
            summary=f"已删除本次新增的 {removed} 个文件（原有文件未被动过）。",
            log_dir=log_dir,
        )

    _log(action, "ok" if ok else "partial", log_dir=log_dir, created=len(created))
    return _result(
        action, ok=ok, changed=bool(created), summary=summary, evidence=evidence,
        revert="删除本次新增的前端文件（原有文件未改动）。",
        revert_action=_revert, log_dir=log_dir,
    )


def _walk_files(root: Path) -> list[str]:
    files: list[str] = []
    try:
        for base, _dirs, names in os.walk(root):
            for name in sorted(names):
                path = Path(base) / name
                with contextlib.suppress(OSError):
                    files.append(path.relative_to(root).as_posix())
    except OSError:
        return files
    return files


# ---------------------------------------------------------------------- #
# 汇总状态（修复面板打开时展示"当前是哪几类问题"）
# ---------------------------------------------------------------------- #
def collect_status(
    service: Any = None,
    *,
    data_dir: str | Path | None = None,
    console_dir: str | Path | None = None,
    ui2_dir: str | Path | None = None,
) -> dict[str, Any]:
    """六类问题当前的实测状态（只读，不做任何改动）。"""
    root = Path(data_dir or resolve_data_dir())
    port = int(getattr(service, "port", 0) or 0) if service is not None else 0
    data_probe = probe_directory_writable(root)
    logs_probe = probe_directory_writable(root / "logs")
    endpoints = configured_endpoints()
    databases = list(_sqlite_candidates(root)) if root.is_dir() else []
    corrupt = [path.name for path in databases if quick_check(path) == "failed"]
    assets = asset_state(console_dir, ui2_dir)
    return {
        "port": {"port": port, "free": port_is_free(port) if port else None},
        "data_dir": {
            "path": mask_user_path(str(root)),
            "writable": bool(data_probe.get("writable")),
            "logs_writable": bool(logs_probe.get("writable")),
            "error": (data_probe.get("error") or {}).get("type"),
        },
        "models": {
            "configured": len(endpoints),
            "endpoints": endpoints,
            "without_key": [item["name"] for item in endpoints if item.get("has_key") is False],
        },
        "databases": {"checked": len(databases), "corrupt": corrupt},
        "assets": assets,
    }
