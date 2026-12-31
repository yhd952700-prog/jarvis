"""停止安装目录下正在运行的贾维斯桌面壳与网关进程（幂等）。

卸载器在进入文件删除阶段之前调用
``runtime\\python.exe -m src.desktop stop --root <安装目录>``。不先停，
``runtime\\pythonw.exe`` / ``python.exe`` 会被占用，卸载器删不掉，
表现为「卸载完成但服务还在后台跑」。

匹配条件（三条同时满足，避免误杀）：
  * 可执行文件位于 ``root`` 之下；
  * 文件名是 ``python.exe`` / ``pythonw.exe``；
  * 命令行包含贾维斯入口标记（``jarvis_desktop.py`` / ``launch_installed.py`` /
    ``https_proxy.py`` / ``-m src.desktop`` / ``-m src.gateway``）。

``node.exe`` 两条精确规则：随包钉版运行时（exe 在 ``runtime-node/`` 内且
命令行带 ``sidecar/src/server.ts`` 入口）是双引擎 sidecar 生产进程，网关被
强杀后成孤儿会锁住 ``runtime-node``，必须停；借随包 node 跑用户自己脚本
（无 sidecar 入口）不杀。``--vite`` + 本安装根是开发/便携模式前端 dev
server，照旧停。Go 引擎 ``go-engine/bin/jarvis-go-engine.exe`` 同理：exe
在本根 ``go-engine/bin/`` 内即随包生产进程，孤儿会锁住该根。

停止后还会校验：安装根下是否仍有匹配进程、以及已知端口（``run/instance.json``
里的网关端口、带 ``--https`` 时的 8443）是否仍在 LISTEN。任一成立即
``stopped=False``，卸载器据此告警，而不是静默继续。

排除当前进程与父进程：卸载器 ``unins000.exe`` 本身不是 python，不会命中；
但 stop 命令自己是 ``-m src.desktop``，必须排除，否则会把自己杀掉。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file

import json
import logging
import os
import time
from pathlib import Path
from typing import Any, List

from src.common.stop_value import (
    cmdline_text as _cmdline_text,
    pid_or_none as _pid_or_none,
    port_or_none as _port_or_none,
    root_or_none as _root_or_none,
    stop_timeout as _stop_timeout,
)

logger = logging.getLogger(__name__)

_MARKERS = (
    "jarvis_desktop.py",
    "launch_installed.py",
    # HTTPS 反代由 ``scripts/ops/https_proxy.py --https`` 拉起，旧清单漏了它，
    # 卸载后 8443 仍在 LISTEN。
    "https_proxy.py",
    "-m src.desktop",
    "-m src.gateway",
    # 桌面壳拉起的网关子进程是 -c 引导 runpy.run_module('src.desktop._runner')，
    # 命令行里没有 -m src.desktop；漏了这条 stop 只杀桌面壳、网关成孤儿
    # 继续占 runtime\python.exe 与端口，覆盖升级/卸载删不掉文件
    # （CI 50344052671 L07/L11/L12/L13 实证）。
    "src.desktop._runner",
)
_EXECUTABLES = ("python.exe", "pythonw.exe")
_NODE_EXECUTABLES = ("node.exe", "node")
_GO_EXECUTABLES = ("jarvis-go-engine.exe", "jarvis-go-engine")
_HTTPS_PORT = 8443


def _under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root)
        return True
    except (OSError, ValueError):
        return False


def stop_installed(
    root: str | Path | None = None,
    *,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """终止 ``root`` 下属于贾维斯的进程（python 壳/网关 + 双引擎）；无进程直接返回。"""
    judged_root = _root_or_none(root) if root is not None else None
    if root is not None and judged_root is None:
        return {"root": "", "stopped": False,
                "error": "安装根路径无效，未停止任何进程"}
    try:
        import psutil
    except Exception as exc:  # noqa: BLE001 - 打包环境缺 psutil 时如实报错
        return {
            "root": str(judged_root) if judged_root else "",
            "stopped": False,
            "error": f"psutil 不可用：{type(exc).__name__}",
        }

    base = judged_root.resolve() if judged_root else Path(__file__).resolve().parents[2]
    me = os.getpid()
    parent = os.getppid()
    matched: List[dict[str, Any]] = []
    victims: List[Any] = []

    for proc in psutil.process_iter(["pid", "name", "exe", "cmdline"]):
        info = getattr(proc, "info", None)
        if not isinstance(info, dict):
            continue
        pid = _pid_or_none(info.get("pid"))
        if pid is None or pid in (me, parent):
            continue
        exe = info.get("exe")
        if not isinstance(exe, str) or not exe:
            continue
        exe_path = Path(exe)
        exe_name = exe_path.name.lower()
        cmdline = _cmdline_text(info.get("cmdline"))
        if exe_name in _NODE_EXECUTABLES:
            # 随包钉版 node + sidecar 入口 = 双引擎生产进程（孤儿锁根）；
            # --vite + 本根 = 开发 dev server。其余 node 一律不动。
            normalized = cmdline.replace("\\", "/").lower()
            bundled_sidecar = (
                _under(exe_path, base / "runtime-node")
                and "sidecar/src/server.ts" in normalized
            )
            vite_dev = (
                "--vite" in cmdline
                and str(base).lower() in cmdline.lower()
            )
            if not (bundled_sidecar or vite_dev):
                continue
        elif exe_name in _GO_EXECUTABLES:
            # 只认本根 go-engine/bin 内的随包二进制；别处拷贝不动。
            if not _under(exe_path, base / "go-engine" / "bin"):
                continue
        elif exe_name in _EXECUTABLES:
            if not _under(exe_path, base):
                continue
            if not any(marker in cmdline for marker in _MARKERS):
                continue
        else:
            continue
        matched.append({"pid": pid, "cmd": cmdline[:300]})
        victims.append(proc)

    if victims:
        # 外部停止也要在桌面日志里留一行"谁停的"：本进程 PID 就是调用者。
        # 写失败不影响停止/卸载流程。
        from .stop_log import append_stop_attribution

        append_stop_attribution(
            base / "logs" / "desktop.log",
            "external",
            caller_pid=os.getpid(),
        )

    for proc in victims:
        try:
            proc.terminate()
        except Exception:  # noqa: BLE001 - 单个进程拒绝退出不影响继续
            pass

    deadline = time.monotonic() + _stop_timeout(timeout)
    while victims and time.monotonic() < deadline:
        alive = []
        for proc in victims:
            try:
                if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                    alive.append(proc)
            except Exception:  # noqa: BLE001 - 已退出 / 句柄失效
                pass
        victims = alive
        if victims:
            time.sleep(0.1)

    forced: List[int] = []
    for proc in victims:
        try:
            proc.kill()
            forced.append(_pid_or_none(getattr(proc, "pid", None)) or 0)
        except Exception:  # noqa: BLE001
            pass
        try:
            proc.wait(timeout=3)
        except Exception:  # noqa: BLE001
            pass

    remaining: List[int] = []
    for proc in victims:
        try:
            if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                remaining.append(_pid_or_none(getattr(proc, "pid", None)) or 0)
        except Exception:  # noqa: BLE001
            pass

    ports = _candidate_ports(base, matched)
    listening = _still_listening(psutil, ports)

    return {
        "root": str(base),
        "matched": matched,
        "terminated": [item["pid"] for item in matched],
        "forced": forced,
        "remaining": remaining,
        "ports_checked": ports,
        "ports_still_listening": listening,
        "stopped": not remaining and not listening,
    }


def _candidate_ports(base: Path, matched: List[dict[str, Any]]) -> List[int]:
    """要复核的端口：run/instance.json 里的网关端口 + 出现过 --https 时的 8443。"""
    ports: List[int] = []
    for candidate in (base / "run" / "instance.json", base / "data" / "run" / "instance.json"):
        try:
            payload = load_json_file(candidate)
        except FileNotFoundError:
            continue  # 已停止或从未启动过，没有实例文件属正常
        except (OSError, ValueError) as exc:
            # 实例文件在但读不出来：端口未知，停止复核会少一道证据，
            # 可能把「仍有监听」误判成已停止。
            logger.warning(
                "读取实例文件失败（%s：%s）：无法取得网关端口，停止复核可能漏判监听",
                candidate,
                exc,
            )
            continue
        if not isinstance(payload, dict):
            continue
        port = _port_or_none(payload.get("port"))
        if port is not None:
            ports.append(port)
    if any(isinstance(item, dict) and isinstance(item.get("cmd"), str)
           and "--https" in item["cmd"] for item in matched):
        ports.append(_HTTPS_PORT)
    return sorted(set(ports))


def _still_listening(psutil: Any, ports: List[int]) -> List[int]:
    if not ports:
        return []
    try:
        connections = psutil.net_connections(kind="inet")
    except Exception:  # noqa: BLE001 - 无权限时不能证明端口已释放，按未释放报
        return ports
    if not isinstance(connections, (list, tuple)):
        return ports
    busy = set()
    for conn in connections:
        status = getattr(conn, "status", None)
        if not isinstance(status, str):
            return ports  # 无法判定即不能证明已释放
        if status != psutil.CONN_LISTEN:
            continue
        judged = _port_or_none(getattr(getattr(conn, "laddr", None),
                                       "port", None))
        if judged is None:
            return ports
        busy.add(judged)
    return [port for port in ports if port in busy]


__all__ = ["stop_installed"]
