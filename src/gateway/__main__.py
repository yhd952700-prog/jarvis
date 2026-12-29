"""Run the gateway, honouring ``$PORT``.

Why this module exists
----------------------
Every single-port host -- a container platform, the publishing sandbox, most
PaaS offerings -- does not let the application choose its port. It injects the
port through the environment and expects the process to bind it. A start
command with ``--port 8080`` baked in is silently undeployable there: the app
starts, listens on the wrong port, and the platform reports a failed health
check with no useful error.

So the port (and host) come from the environment:

    PORT   port to bind          (default 8080)
    HOST   interface to bind     (default 127.0.0.1 -- loopback only)
    LOG_LEVEL  uvicorn log level (default info)
    JARVIS_LOG_CONFIG  path to the UTF-8 logging YAML (installed builds point
                       this at their data directory; see ``logging_config``)

``127.0.0.1`` is the default because this is a desktop product first: the
gateway must not be reachable from the LAN unless the operator asks for it.
A container or single-port platform that genuinely needs external reachability
sets ``HOST=0.0.0.0`` **explicitly** (the Dockerfile does exactly that), and
startup prints a loud warning when a non-loopback interface is bound.

Both the Dockerfile and ``scripts/start_jarvis.py --single-port`` are thin
wrappers around this. The gateway serves the built console itself, so one
process really is the whole product (see ``src/gateway/console_static.py``).
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

import uvicorn

from . import startup_profile as _startup_profile
from ..common.instance_lock import (
    InstanceGuardUnavailable,
    InstanceLock,
    InstanceLockBusy,
    instance_root,
)
from ..common.parent_watch import watch_parent
from ..logging_config import (
    load_uvicorn_log_config,
    log_event,
    resolve_log_config_path,
)

logger = logging.getLogger(__name__)

_startup_profile.enable_from_env()
_startup_profile.enable_from_argv(sys.argv[1:])
_startup_profile.mark("入口模块导入完成（uvicorn 已导入）")

#: 默认只绑回环：本机可达、局域网不可达。对外暴露必须是显式选择（HOST=0.0.0.0
#: 或 HOST=<网卡地址>），并在启动日志里给出醒目警告。
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080

#: 端口被占时自动顺延的开关：``JARVIS_PORT_AUTO_SWITCH=0`` 关闭（单端口平台
#: 必须死守注入的 ``PORT`` 时用）。默认开启：桌面双击场景下 8080 常被别的
#: 程序占住，自动改用 8081 比"起不来、让用户自己改环境变量"更符合一键安装
#: 的定位。最终端口一定写进数据目录的 ``gateway.port``，并打进启动日志。
PORT_AUTO_SWITCH_ENV = "JARVIS_PORT_AUTO_SWITCH"
#: 顺延时最多往上试多少个端口（8080 -> 8081 -> ... -> 8179）。
PORT_AUTO_SWITCH_MAX_ATTEMPTS = 100
#: 数据目录下记录实际监听端口的小文件（启动器/控制台据此找真实端口）。
GATEWAY_PORT_FILENAME = "gateway.port"

#: 唯一生效的日志配置（轮转参数见文件头注释）。
LOG_CONFIG = Path(__file__).resolve().parents[2] / "config" / "logging.yaml"
#: 配置里的 handler 用的是相对路径，先确保目录存在再交给 uvicorn。
LOG_DIR = Path(__file__).resolve().parents[2] / "logs"


#: 通配绑定：服务端用它监听所有网卡，但浏览器打不开这种地址。
_WILDCARD_HOSTS = ("0.0.0.0", "::", "[::]", "::0")


def display_host(host: str) -> str:
    """控制台展示用地址：取自实际生效的绑定配置，只把通配地址映射成回环。

    真正监听的仍是 ``host``；这里既不打印打不开的 URL，也不在打印处写死
    字面量（否则将来默认地址一改，控制台就和实际绑定不一致）。
    """
    # Shape judged in gateway_value: evil/container/secret/CRLF hosts
    # read loopback, never crash printing or echo into the URL.
    from ..common.gateway_value import display_host_or_default

    return display_host_or_default(host)


def resolve_log_dir(config: dict | None = None) -> Path:
    """返回「实际生效」的日志目录（取 handler.filename 的父目录）。

    安装版启动器会把 ``handler.filename`` 改写成用户数据目录的绝对路径，这时
    日志落在数据目录；只有开发默认配置（相对路径/未配置）才回落到程序目录
    ``logs``。旧写法无条件 ``mkdir(LOG_DIR)`` 会在程序目录留下一个用户可写的
    空 ``logs/``，这是首启残留，必须按配置推导。
    """
    # Exact-dict shapes only: a list ``handlers`` crashed startup and
    # a container filename was str()-ified into a nonsense log dir.
    from ..common.gateway_value import log_filename_or_none

    handlers = config.get("handlers") if type(config) is dict else None
    if type(handlers) is not dict:
        return LOG_DIR
    for handler in list(handlers.values())[:64]:
        if type(handler) is not dict:
            continue
        filename = log_filename_or_none(handler.get("filename"))
        if filename:
            return Path(filename).expanduser().parent
    return LOG_DIR


from ..common.loopback import is_loopback_host  # noqa: E402,F401  (唯一权威 common.loopback)


def warn_if_exposed(host: str, port: int, remote_mode: str = "off") -> None:
    """打印"已对外暴露"的醒目警告。

    绑定回环之外的地址意味着同局域网的其它机器（以及任何能路由到本机的
    设备）都能访问这个网关。这不是默认行为，所以必须显式触发、显式告警，
    不能像以前那样"默认就对外、用户永远不知道"。

    远程模式（``JARVIS_REMOTE_MODE=tailscale``）下多打一行：只说明“经
    Tailscale 虚拟局域网可达、未暴露公网端口”，不改变警告本身。
    """
    from ..common.remote_value import (
        listen_host_or_none, listen_port_or_none, remote_mode_or_none)
    judged_host = listen_host_or_none(host)
    if judged_host is None or is_loopback_host(judged_host):
        return
    host = judged_host
    port = listen_port_or_none(port) or 0
    logger.warning(
        "网关绑定到 %s:%s —— 已对外暴露，局域网可访问；"
        "仅在确实需要从其它设备访问时才这样启动，并确认防火墙/反代已收紧。",
        host,
        port,
    )
    print("!" * 62)
    print(f"!! 警告：网关已绑定 {host}:{port}，已对外暴露，局域网可访问。")
    print("!! 如非必要，请改用默认的 127.0.0.1（只本机可达）。")
    if remote_mode_or_none(remote_mode) == "tailscale":
        print("!! 远程模式已开（Tailscale）：手机在外面经 Tailscale 虚拟局域网可达，")
        print("!! 未暴露公网端口、未做端口转发；电脑关机后手机照样连不上。")
    print("!" * 62)


def resolve_bind() -> tuple:
    """Return ``(host, port)`` from the environment.

    A malformed ``PORT`` is a hard error rather than a silent fallback: a
    service that quietly listens somewhere other than where the platform told
    it to is far harder to diagnose than one that refuses to start.
    """
    from ..common.gateway_value import bind_host_or_none, bind_port_or_none

    raw_host = (os.environ.get("HOST") or "").strip()
    host = bind_host_or_none(raw_host) if raw_host else DEFAULT_HOST
    if host is None:
        # Same hard-error contract as PORT: garbage HOST must not ride
        # into uvicorn/logs, nor silently fall back to loopback and
        # hide that the operator asked for something else.
        raise SystemExit(
            "监听地址设置无法识别，网关无法启动。请把 HOST 改成 127.0.0.1、"
            "0.0.0.0 或本机网卡地址后重试。"
        )
    raw_port = (os.environ.get("PORT") or "").strip()
    if not raw_port:
        return host, DEFAULT_PORT
    port = bind_port_or_none(raw_port)
    if port is None:
        raise SystemExit(
            "端口设置不是 1-65535 之间的数字，网关无法启动。请把 PORT 改成该范围内的数字后重试。"
        )
    return host, port


def port_auto_switch_enabled() -> bool:
    """Whether an occupied port is auto-stepped (default: yes)."""
    # health-next10(2026-12-29真测): 本函数在绑端口前被调用, 此前
    # 走 env_flag -> bool_value sidecar 判定, 隔离实测单次调用墙钟
    # 9.92s(load~10), 入口段6.83s。文档口径 =0 关闭、默认开;
    # 同 _lazy_routes_enabled 先例直读环境变量精确关词表
    # (0/false/no/off/disabled), 未设/空/垃圾/影子拼写一律默认开
    # ——只是端口顺延开关, 不是安全开关, 显式 =0 仍死守注入端口。
    return os.environ.get(
        PORT_AUTO_SWITCH_ENV, "").strip().lower() not in (
        "0", "false", "no", "off", "disabled")


def _can_bind(host: str, port: int) -> bool:
    """True when ``host:port`` can be bound right now (probe, then release)."""
    import socket

    from ..common.gateway_value import bind_host_or_none, bind_port_or_none

    judged_host = bind_host_or_none(host)
    judged_port = bind_port_or_none(port)
    if judged_host is None or judged_port is None:
        return False
    inner = judged_host[1:-1] if judged_host.startswith("[") else judged_host
    if inner in ("::", "::0"):
        probe_host, family = "::1", socket.AF_INET6
    elif ":" in inner:
        probe_host, family = inner, socket.AF_INET6
    elif inner == "0.0.0.0":
        probe_host, family = "127.0.0.1", socket.AF_INET
    else:
        probe_host, family = inner, socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        if family == socket.AF_INET6:
            addr = probe_host.split("%", 1)[0]
            sock.bind((addr, judged_port, 0, 0))
        else:
            sock.bind((probe_host, judged_port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def find_available_port(
    host: str, requested: int, max_attempts: int = PORT_AUTO_SWITCH_MAX_ATTEMPTS
) -> Tuple[int, List[int]]:
    """Return ``(port, occupied)``: ``requested`` when free, else the next free port above it.

    ``occupied`` lists every port that was tried and found busy (empty when the
    requested port was free). Stops after ``max_attempts`` tries or at 65535
    and raises :class:`OSError` -- the caller turns that into a readable
    failure instead of silently binding somewhere surprising.
    """
    from ..common.gateway_value import bind_port_or_none, port_attempts

    judged = bind_port_or_none(requested) if type(requested) is int else None
    if judged is None:
        raise OSError("请求端口不是 1-65535 之间的数字，网关无法自动换端口启动")
    occupied: List[int] = []
    port = judged
    for _ in range(port_attempts(max_attempts)):
        if port > 65535:
            break
        if _can_bind(host, port):
            return port, occupied
        occupied.append(port)
        port += 1
    raise OSError(
        f"从端口 {judged} 起连续 {len(occupied)} 个端口都被占用，"
        "网关无法自动换端口启动"
    )


def write_gateway_port_file(
    host: str, port: int, requested_port: int
) -> Optional[Path]:
    """Write the actually-listening port to ``<data_dir>/gateway.port``.

    The launcher and the console read this file to learn the real port when
    the requested one was occupied and the gateway stepped up. Best-effort:
    a failure here must never stop the gateway from starting.
    """
    import json

    from ..common.gateway_value import bind_host_or_none, bind_port_or_none

    judged_host = bind_host_or_none(host)
    judged_port = bind_port_or_none(port)
    judged_requested = bind_port_or_none(requested_port)
    if judged_host is None or judged_port is None or judged_requested is None:
        return None  # never write a secret/garbage host into gateway.port
    host, port, requested_port = judged_host, judged_port, judged_requested
    try:
        from ..logging_config import resolve_data_dir

        data_dir = resolve_data_dir()
        target = data_dir / GATEWAY_PORT_FILENAME
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "host": host,
            "port": port,
            "requested_port": requested_port,
            "switched": port != requested_port,
            "url": f"http://{display_host(host)}:{port}",
        }
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return target
    except Exception as exc:  # noqa: BLE001 - 端口文件写失败不影响启动
        logger.warning("无法写入 %s（实际端口仍以启动日志为准）: %s", GATEWAY_PORT_FILENAME, exc)
        return None


def resolve_timeout_options() -> dict:
    """Return uvicorn kwargs derived from ``server.timeouts``.

    Imported lazily so ``python -m src.gateway`` keeps working even if the
    runtime config is unreadable; in that case uvicorn's defaults apply and
    nothing silently claims otherwise.
    """
    try:
        from .main import (
            load_runtime_config,
            uvicorn_timeout_kwargs,
            unenforced_timeouts,
        )

        runtime = load_runtime_config()
    except Exception as exc:  # noqa: BLE001 - never block startup on config
        logger.warning("could not load server.timeouts: %s", exc)
        return {}
    options = uvicorn_timeout_kwargs(runtime)
    unenforced = unenforced_timeouts(runtime)
    if unenforced:
        logger.warning(
            "server.timeouts.%s are socket-level deadlines not exposed by "
            "uvicorn; they are NOT enforced by this process -- configure them "
            "at the reverse proxy / socket layer if required",
            "/".join(unenforced),
        )
    return options


def _ensure_identity_integrity_key() -> bool:
    """无环境变量时把身份注册表签名密钥自举到数据目录（P1-1 治本）。

    身份内核在 ``JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY`` 未设置时拒绝加载
    任何身份（fail-closed）。安装版由 ``launch_installed`` 注入、源码启动器
    由 ``scripts/start_jarvis`` 自举，但 ``python -m src.gateway`` 直启路径
    此前从未调用：首启注册的行没有签名标签、同进程内存可用、重启后 100%
    被拒（``root_account_exists=false``、日志 REFUSING）。这里在建 app /
    身份内核加载注册表之前补齐同一自举，与实例一致地以
    ``JARVIS_DATA_DIR`` 解析数据目录；返回值只注入本进程环境变量供内核
    读取，密钥值绝不打印/入日志，只记录「已生成并自供给 / 已复用」事实。
    """
    from ..common.integrity_key import (
        INTEGRITY_KEY_ENV,
        KEY_FILE_REL,
        ensure_integrity_key,
        resolve_data_dir,
    )

    from ..common.key_value import judged_integrity_key

    if judged_integrity_key(os.environ.get(INTEGRITY_KEY_ENV)):
        return True
    data_dir = resolve_data_dir()
    key_file_existed = (data_dir / KEY_FILE_REL).is_file()
    try:
        key = ensure_integrity_key(data_dir=data_dir)
    except OSError as exc:
        print(
            f"[FAIL] 无法生成/写入人类身份完整性密钥：{exc}",
            file=sys.stderr,
            flush=True,
        )
        print(
            "       已停止启动；请确认数据目录可写，"
            "或用 JARVIS_DATA_DIR 指向可写目录后重试。",
            file=sys.stderr,
            flush=True,
        )
        return False
    os.environ[INTEGRITY_KEY_ENV] = key
    if key_file_existed:
        print("[identity] 身份签名密钥已复用数据目录中的既有密钥并自供给。", flush=True)
    else:
        print("[identity] 身份签名密钥已在数据目录生成并自供给。", flush=True)
    return True


def _ensure_default_data_dir() -> None:
    """启动默认导出 ``JARVIS_DATA_DIR``（P0-8）。

    未显式设置时指向平台默认用户数据目录（与身份密钥自举同一口径），
    让 ``resolve_store_path`` 的全部存储一致落盘、仓库根不再是默认落盘
    位置。已显式设置时不动；只写本进程环境变量，不改用户机器配置。
    """
    if (os.environ.get("JARVIS_DATA_DIR") or "").strip():
        return
    from ..common.integrity_key import resolve_data_dir

    os.environ["JARVIS_DATA_DIR"] = str(resolve_data_dir())


def main() -> int:
    from ..common.stdio import ensure_utf8_streams

    ensure_utf8_streams()
    _ensure_default_data_dir()
    host, requested_port = resolve_bind()

    # 身份签名密钥自供给（P1-1）：必须在 _run 建 app、身份内核加载注册表
    # 之前完成，否则直启路径注册的身份行无签名、重启即被 fail-closed 拒认。
    if not _ensure_identity_integrity_key():
        return 1

    # 7-2 远程访问：显式“远程模式”开关（默认 off）。模式 tailscale 时，
    # 默认的回环绑定才改成 0.0.0.0；off 时一个字节都不改。显式指定的 HOST
    # 优先（见 remote_access.effective_bind_host）。
    from .remote_access import effective_bind_host, resolve_remote_mode

    remote_mode, remote_source, remote_note = resolve_remote_mode()
    if remote_note:
        print(f"[remote] {remote_note}", flush=True)
    if remote_mode == "tailscale" and host != effective_bind_host(host, remote_mode):
        host = effective_bind_host(host, remote_mode)
        print(
            "[remote] 远程模式已开（Tailscale，来源："
            f"{'环境变量' if remote_source == 'env' else '设置'}）："
            "网关改绑 0.0.0.0，手机在外面经 Tailscale 虚拟局域网可达；"
            "未暴露公网端口、未做端口转发。",
            flush=True,
        )
    os.environ["JARVIS_REMOTE_MODE_ACTIVE"] = remote_mode

    # 端口被占自动顺延（默认开启）：8080 被占就试 8081、8082……直到找到空闲
    # 端口。顺延发生在抢单实例锁之前，这样实例锁里登记的 URL、应用层读到的
    # JARVIS_LISTEN_PORT、数据目录的 gateway.port 都是最终端口，不会各说各话。
    # 探测与真正绑定之间仍有竞态（别的进程恰好抢走），那一层由 _run 里的绑定
    # 失败分支兜底。
    port = requested_port
    if port_auto_switch_enabled():
        try:
            port, occupied = find_available_port(host, requested_port)
        except OSError as exc:
            print(f"[FAIL] {exc}。", file=sys.stderr, flush=True)
            print(
                "       请关闭占用这些端口的程序，或设置环境变量 PORT 换一个端口后重试。",
                file=sys.stderr,
                flush=True,
            )
            return 1
        if occupied:
            print(
                f"[port] 端口 {requested_port} 被占用，已自动改用 {port}。"
                f"（控制台地址 http://{display_host(host)}:{port}/）",
                flush=True,
            )
            logger.warning(
                "网关请求端口 %s 被占用，已自动改用 %s（被占端口：%s）",
                requested_port,
                port,
                occupied,
            )
    # 让应用层（Host 白名单 / 回环 Origin 放行 / 启动自检）知道真实的绑定
    # 端口：必须在建 app 之前设置，_run 里还会再设一次（幂等）。
    os.environ["JARVIS_LISTEN_PORT"] = str(port)
    write_gateway_port_file(host, port, requested_port)

    # 全局启用 faulthandler：原生崩溃（0xC0000005/0xC0000006）发生时把全线程
    # Python 栈写进 stderr（soak harness 下即 run\gateway-stdout-*.log）。
    # 此前只有 LoopStallWatchdog 在事件循环停滞时调用 dump_traceback，访问违例
    # 只留 WER dump，Python 侧无从定位（G-11 24h 浸泡诊断，2026-11-10）。
    try:
        import faulthandler

        faulthandler.enable(all_threads=True)
    except Exception:  # noqa: BLE001 - 观测设施自身不得影响启动
        pass

    # 单实例：同一份数据目录只允许一个网关。必须在绑定端口之前拿到锁，
    # 否则第二个实例会先抢到端口、再和第一个实例同时写同一份 SQLite。
    guard = InstanceLock(instance_root(Path.cwd()))
    try:
        guard.acquire()
    except InstanceLockBusy as busy:
        print(f"[instance] {busy.describe()}", file=sys.stderr, flush=True)
        return 3
    except InstanceGuardUnavailable as exc:
        detail = _record_boot_instance_failure(exc)
        print(f"[instance] {detail or exc}", file=sys.stderr, flush=True)
        return 3
    try:
        from datetime import datetime

        guard.publish(
            pid=os.getpid(),
            url=f"http://{display_host(host)}:{port}",
            host=host,
            port=port,
            started_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        return _run(host, port, remote_mode)
    finally:
        guard.clear_metadata()
        guard.release()


def _record_boot_instance_failure(exc: BaseException) -> str:
    """数据目录不可写导致「抢单实例锁」失败时的最后证据。

    这条路径发生在日志系统初始化**之前**：实测把数据目录设为只读时，用户只看到
    一行 stderr，``logs/`` 根本不存在。所以这里必须自己写 ``bootstrap.log``。

    返回一句人话（同时打进 stderr 与 bootstrap.log）：``winerror=183``（"已存在"）
    最常见的成因是数据目录路径被同名**普通文件**挡住，光给错误码用户无从下手。
    """
    target = (
        (os.environ.get("JARVIS_INSTANCE_DIR") or "").strip()
        or (os.environ.get("JARVIS_DATA_DIR") or "").strip()
        or str(LOG_DIR)
    )
    cause = exc.__cause__ if isinstance(exc.__cause__, BaseException) else exc
    winerror = getattr(cause, "winerror", None)
    errno_v = getattr(cause, "errno", None)
    try:
        from ..observability.boot_report import display_path, exc_text, path_kind

        kind = path_kind(target)
        shown = display_path(target, tail=2)
        if kind in ("file", "other"):
            detail = f"数据目录路径存在但不是文件夹：{shown}（请改名或移走它）"
        elif kind == "missing":
            detail = f"数据目录无法创建：{shown}（父级可能不是文件夹或没有写权限）"
        else:
            detail = exc_text(cause, target)
    except Exception:  # noqa: BLE001 - 诊断文本生成失败也不能掩盖原始错误
        kind = "unknown"
        shown = target
        detail = f"{type(cause).__name__}: {cause}"
    try:
        import shutil

        probe = Path(target)
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        free = int(shutil.disk_usage(str(probe)).free)
    except Exception:  # noqa: BLE001
        free = None
    try:
        from .. import bootstrap_log

        written = bootstrap_log.write_event(
            "boot.instance_lock.failed",
            path=shown,
            path_kind=kind,
            detail=detail,
            exc=exc_text(cause, target),
            winerror=winerror,
            errno=errno_v,
            free_bytes=free,
            action="先按 detail 处理路径；再授予数据目录写权限 / 更换数据目录"
            " / 清理磁盘 / 关闭安全软件拦截后重试",
        )
    except Exception:  # noqa: BLE001
        written = ""
    if written:
        print("[boot] 启动诊断已记录到本机引导日志。", file=sys.stderr, flush=True)
    return detail


def _record_boot_logdir_failure(exc: BaseException, log_config: dict | None) -> None:
    """把「日志目录建不出来」写进与业务数据无关的 ``bootstrap.log``。

    这是故障 2A 的唯一证据来源：数据目录与日志目录同时不可写时，``jarvis.log``
    根本不存在，只剩这条带 ``path/winerror/errno/free_bytes/action`` 的记录。
    """
    try:
        target = resolve_log_dir(log_config)
    except Exception:  # noqa: BLE001 - 目标路径本身不可解析时退回默认值
        target = LOG_DIR
    winerror = getattr(exc, "winerror", None)
    errno_v = getattr(exc, "errno", None)
    try:
        import shutil

        probe = Path(target)
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        free = int(shutil.disk_usage(str(probe)).free)
    except Exception:  # noqa: BLE001
        free = None
    try:
        from .. import bootstrap_log

        written = bootstrap_log.write_event(
            "boot.logdir.failed",
            path=str(target),
            winerror=winerror,
            errno=errno_v,
            free_bytes=free,
            action="授予写权限 / 更换数据目录 / 关闭安全软件拦截 / 清理磁盘后重试",
        )
    except Exception:  # noqa: BLE001 - 引导日志失败不改变启动结论
        written = ""
    if written:
        print(
            "[boot] 启动诊断已记录到本机引导日志（与数据目录无关，数据目录不可写时仍可查看）。",
            file=sys.stderr,
            flush=True,
        )


def _record_boot_startup_failure() -> None:
    """核心启动阶段失败时，也留一条不依赖业务目录的记录。"""
    data_dir = (os.environ.get("JARVIS_DATA_DIR") or "").strip() or str(LOG_DIR.parent)
    try:
        from ..observability.boot_report import free_bytes, probe_writable

        writable, exc = probe_writable(data_dir, "data_dir")
        winerror = getattr(exc, "winerror", None) if exc else None
        errno_v = getattr(exc, "errno", None) if exc else None
        remaining = free_bytes(data_dir)
    except Exception:  # noqa: BLE001 - 自检失败不能掩盖原始退出
        writable, winerror, errno_v, remaining = None, None, None, None
    try:
        from .. import bootstrap_log

        written = bootstrap_log.write_event(
            "boot.startup.failed",
            data_dir=data_dir,
            data_writable=writable,
            winerror=winerror,
            errno=errno_v,
            free_bytes=remaining,
            action="数据目录不可写时：授予写权限 / 更换数据目录 / 清理磁盘；"
            "其它原因见数据目录 logs/jarvis.log 的 ERROR 行",
        )
    except Exception:  # noqa: BLE001
        written = ""
    if written:
        print(
            "[boot] 启动诊断已记录到本机引导日志（与数据目录无关，数据目录不可写时仍可查看）。",
            file=sys.stderr,
            flush=True,
        )


def _run(host: str, port: int, remote_mode: str = "off") -> int:
    # 磁盘满时控制台 stdout 也可能写不进去（桌面壳会把子进程 stdout 落到数据
    # 目录）。logging 默认会把 handler 自身的写入失败打成整段英文
    # "--- Logging error ---" traceback；用户看到的应该是日志文件 handler
    # 打印的那句中文提示（见 src/logging_config.py），而不是 Python 堆栈。
    logging.raiseExceptions = False
    # 让应用层（Host 白名单）知道真实的绑定地址：显式对外时把该地址加入
    # 允许的 Host，否则启动器"能启动、但每个请求都被 Host 校验 400"。
    os.environ["JARVIS_LISTEN_HOST"] = host
    # 端口同样交给应用层：生产环境的回环写请求按"本次实际监听端口"放行。
    os.environ["JARVIS_LISTEN_PORT"] = str(port)
    log_level = (os.environ.get("LOG_LEVEL") or "info").strip().lower()
    # 读成映射：uvicorn 的 YAML 路径分支用 open() 不带 encoding，中文
    # Windows 下会按 cp936 解码 UTF-8 文件并直接崩（见 logging_config）。
    try:
        log_config = load_uvicorn_log_config(resolve_log_config_path(LOG_CONFIG))
        # 只建「实际写日志的那个目录」：安装版是数据目录，不再碰程序目录。
        resolve_log_dir(log_config).mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        # 数据目录不可写 / 磁盘满 / 安全软件拦截目录创建，都会在这里变成
        # 一条英文 traceback。用户看不懂，也给不出下一步动作。
        _record_boot_logdir_failure(exc, log_config)
        print(
            "[FAIL] 无法准备日志目录：数据目录可能不可写、磁盘空间不足，"
            "或安全软件拦截了写入。请确认数据目录可写、磁盘有余量后重试。",
            file=sys.stderr,
            flush=True,
        )
        logger.debug("准备日志目录失败", exc_info=True)
        return 1
    _startup_profile.mark("入口 main() 开始（解析 server.timeouts）")
    timeout_options = resolve_timeout_options()
    _startup_profile.mark("入口配置解析完成")
    warn_if_exposed(host, port, remote_mode)
    print(f"贾维斯网关启动： http://{display_host(host)}:{port}  (log_level={log_level})")
    # FULLMARKS Phase 4：启动是关键事件，必须有结构化事件（带端口与版本）。
    from ..version import APP_VERSION

    log_event(
        logger, "gateway.startup",
        f"贾维斯网关启动：{display_host(host)}:{port}（{APP_VERSION}）",
        host=str(host), port=int(port), version=str(APP_VERSION),
        log_level=str(log_level),
    )
    _startup_profile.mark("uvicorn.run：绑定端口并运行 lifespan 启动")
    try:
        server = uvicorn.Server(
            uvicorn.Config(
                "src.gateway.main:app",
                host=host,
                port=port,
                # 应用层自判转发头（trusted_proxies/本机门）：
                # uvicorn 默认信任回环对端 XFF 重写 client/scheme，
                # 会绕过配置与限流桶（xff-check）。
                proxy_headers=False,
                log_level=log_level,
                log_config=log_config,
                **timeout_options,
            )
        )
        # 启动器被直接关掉（关控制台窗口/任务管理器结束）时，别把网关留成
        # 孤儿进程继续占端口、继续持锁——见 src/common/parent_watch.py。
        watch_parent(server)
        server.run()
    except SystemExit as exc:
        # 端口被其它程序占用时 uvicorn 只打一行 "address already in use" 就退出；
        # 用户双击快捷方式看不到任何可行动的提示。退出码 3 是 uvicorn 的
        # STARTUP_FAILURE（绑定失败与 lifespan 失败都用它），所以按端口是否
        # 真的被占用区分，避免把「核心启动失败」误报成「端口冲突」。
        if exc.code == 3:
            if _port_in_use(host, port):
                _print_bind_failure(host, port)
            else:
                _record_boot_startup_failure()
                print(
                    "[FAIL] 网关启动失败：端口正常，问题出在核心启动阶段。"
                    "常见原因是数据目录不可写、磁盘空间不足，或安全软件拦截了程序。"
                    "请先确认数据目录可写、磁盘有余量，然后重试；详细原因见日志。",
                    file=sys.stderr,
                    flush=True,
                )
            return 1
        raise
    except OSError as exc:
        _print_bind_failure(host, port, exc)
        return 1
    return 0


def _port_in_use(host: str, port: int) -> bool:
    """True when ``host:port`` is already bound（与启动器的探测口径一致）。"""
    return not _can_bind(host, port)


def _print_bind_failure(host: str, port: int, exc: OSError | None = None) -> None:
    """端口不可用时的可读提示（不把裸 errno / 英文异常甩给用户）。

    走到这里说明端口在入口探测时空闲、真正绑定时已被抢走（竞态），或者自动
    顺延已被 ``JARVIS_PORT_AUTO_SWITCH=0`` 关掉：不要再建议"换一个端口"，因为
    入口已经试过（或被要求不试）。
    """
    if exc is not None:
        # 原始异常只进调试日志，供技术支持定位；控制台文案保持中性，
        # 不用 error 级别，避免它又被控制台 handler 原样打出来。
        logger.debug("网关绑定 %s:%s 失败", host, port, exc_info=True)
    print(
        f"[FAIL] 端口 {display_host(host)}:{port} 被其它程序占用，网关无法启动。",
        file=sys.stderr,
        flush=True,
    )
    print(
        "       请关闭占用该端口的程序后重试；或设置环境变量 PORT 换一个端口"
        "（自动换端口被关掉时：去掉 JARVIS_PORT_AUTO_SWITCH=0 再启动）。",
        file=sys.stderr,
        flush=True,
    )


if __name__ == "__main__":
    raise SystemExit(main())
