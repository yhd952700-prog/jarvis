"""远程访问（Tailscale 组网）—— 网关侧的显式“远程模式”开关。

设计依据：``~/workspace/yhd-046-next-prep/plans/7-2-remote-access.md``。

总原则：远程访问只多开一条“回家的路”，不降低任何一道已有的门。

* **默认关闭**：不设开关时网关只绑 ``127.0.0.1``，与以前完全一致。
  远程模式是 Hughes 在设置里显式打开（或启动时显式指定）才生效；
  关掉之后立刻回到只本机。
* **不暴露端口**：远程模式不做路由器端口转发、不调 UPnP、不装
  Cloudflare Tunnel。手机与电脑各装一个 Tailscale 客户端、登录同一个
  账号，手机在外面就像在家里 Wi-Fi 里一样连网关。
* **复用已有保护**：登录、节流、审批、审计、Host 白名单全部复用，
  不另造一套。Host 白名单里永远不加 ``*``。
* **电脑关机就连不上**：Tailscale 只解决“人在外面连家里开着的电脑”，
  电脑关机、断电、断网时手机照样连不上——这不是故障，界面与说明书
  里都要先说清。

开关的两个层次（不要混淆）：

1. **期望模式**（``configured_mode``）：环境变量 ``JARVIS_REMOTE_MODE``
   优先；否则读数据目录 ``remote_access.json`` 里的持久化设置；
   都没有就是 ``off``。设置页的开关改的就是持久化设置，改完要重启
   网关才生效——重启前状态接口会如实报 ``restart_required: true``，
   不假装已经生效。
2. **实际生效**（``active``）：期望模式是 ``tailscale`` **并且** 本进程
   真的绑了非回环地址。只改设置不重启，``active`` 仍是 false。

Tailscale 地址的探测（尽力而为，探测不到就老实报“未检测到”，不编）：

* 优先跑 ``tailscale ip``（只读本地状态，不登录、不改配置）；
* 其次枚举网卡，找 ``100.64.0.0/10``（CGNAT 段，Tailscale 虚拟地址所在）
  或名字以 ``tailscale`` 开头的网卡。

本模块不 import 网关其它模块（``__main__`` 与 ``main`` 都要 import 它），
只用标准库 + 可选的 ``psutil``（缺失时优雅降级）。
"""
from __future__ import annotations

import ipaddress
import os
import shutil
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..common.atomic_write import atomic_write_json, exclusive_file_lock
from ..common.remote_value import (
    external_bind,
    listen_host_or_none,
    listen_port_or_none,
    remote_mode_or_none,
    tailscale_addresses_or_empty,
    tailscale_cli_addresses,
    tailscale_ipv4_or_none,
)
from ..common.upgrade_value import read_marker_json_file

#: 环境变量：``off``（默认）或 ``tailscale``。环境变量优先于持久化设置。
REMOTE_MODE_ENV = "JARVIS_REMOTE_MODE"
#: 持久化设置文件名（数据目录下，与 lan_access.json 同一目录）。
REMOTE_MODE_FILENAME = "remote_access.json"
#: 合法取值。其它值一律按 ``off`` 处理并给出原因，不静默当成 tailscale。
REMOTE_MODES = ("off", "tailscale")


def _startup_mode() -> Optional[str]:
    """Startup remote mode; shadow spelling reads as itself.

    flag-check-c: "tailscale"+ZWSP read unknown, so active /
    restart_required misreported the bound mode.
    """
    from src.common.bool_value import judged_bool_word
    word = judged_bool_word(
        os.environ.get("JARVIS_REMOTE_MODE_ACTIVE") or "")
    return word if word in REMOTE_MODES else None


#: Tailscale 虚拟地址所在的 CGNAT 段。
TAILSCALE_CGNAT = ipaddress.ip_network("100.64.0.0/10")

#: 风险提示原文：前端原样展示，不另写一份，避免两处措辞不一致。
RISK_NOTICE = (
    "远程模式打开后，手机在外面也能连到这台电脑上的 Jarvis。"
    "登录、审批与审计不变，但请只在可信任的 Tailscale 账号下使用；"
    "不用时请关掉，恢复成“只本机能用”。"
    "注意：电脑关机、断电或断网时，手机照样连不上。"
)

# health-next11(2026-12-29真测): 本模块在绑端口前被入口导入
# (resolve_remote_mode/effective_bind_host), 此前顶层连带
# fastapi/pydantic 与 .policy(kernels执法链), 隔离导入0.93s。
# 设置页 router 只在路由注册(lazy后台)/设置调用时才需要,
# 改 PEP 562 懒构建; router/RemoteModeRequest/端点名对外不变。
_LAZY_ROUTER_NAMES = (
    "router", "RemoteModeRequest",
    "remote_access_status_endpoint", "remote_access_set_mode",
)


def _build_router():
    """首次取 router 时才导入 Web 栈并注册设置页端点(仅管理员)。"""
    cached = globals().get("router")
    if cached is not None:
        return cached
    from fastapi import APIRouter, Depends, HTTPException
    from pydantic import BaseModel

    from .policy import require_admin_principal

    router = APIRouter(prefix="/v1/remote-access", tags=["remote-access"])

    @router.get("/status", response_model=Dict)
    def remote_access_status_endpoint(
            _: str = Depends(require_admin_principal)) -> Dict:
        return remote_access_status()

    class RemoteModeRequest(BaseModel):
        mode: str

    @router.post("/mode", response_model=Dict)
    def remote_access_set_mode(
        body: RemoteModeRequest, _: str = Depends(require_admin_principal)
    ) -> Dict:
        mode = remote_mode_or_none(body.mode)
        if mode is None:
            raise HTTPException(
                status_code=400, detail="远程模式只能是 off 或 tailscale。")
        try:
            persist_remote_mode(mode)
        except OSError as exc:
            raise HTTPException(
                status_code=500, detail="保存远程模式失败。") from exc
        status = remote_access_status()
        status["saved"] = True
        return status

    globals().update(
        router=router,
        RemoteModeRequest=RemoteModeRequest,
        remote_access_status_endpoint=remote_access_status_endpoint,
        remote_access_set_mode=remote_access_set_mode,
    )
    return router


def __getattr__(name):
    if name in _LAZY_ROUTER_NAMES:
        _build_router()
        return globals()[name]
    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(globals()) | set(_LAZY_ROUTER_NAMES))


# ==================== Tailscale 地址探测 ====================


def _valid_ipv4(value: object) -> Optional[str]:
    # 判定归 remote_value 唯一权威：只认 CGNAT 段 Tailscale 地址，
    # 公网/局域网地址不拼远程 URL、不进 Host 白名单。
    return tailscale_ipv4_or_none(value)


def _tailscale_ip_from_cli(timeout: float = 10.0) -> List[str]:
    """跑 ``tailscale ip``（只读），返回其中的 IPv4 地址列表。

    有界捕获/判定归 remote_value 唯一权威；未安装、未登录、超时、
    非零退出一律空列表——不把失败伪装成地址。
    """
    exe = shutil.which("tailscale")
    if not exe:
        return []
    return tailscale_cli_addresses(exe, timeout)


def _tailscale_ip_from_interfaces() -> List[str]:
    """枚举网卡：只收 100.64/10 段 Tailscale IPv4，去重封顶 16。

    枚举结果是外部形状：evil dict/list 子类钩子、evil addr 属性
    此前崩状态接口且 secret 外抛，无界 CGNAT 表（实测 16384 条）
    直进 Host 白名单。现 exact 容器、逐项隔离、表判定封顶。
    """
    try:
        import psutil
    except ImportError:
        return []
    try:
        interfaces = psutil.net_if_addrs()
    except Exception:  # noqa: BLE001 - 枚举是尽力而为
        return []
    if type(interfaces) is not dict:
        return []
    candidates: List[Any] = []
    for _name, addrs in list(dict.items(interfaces))[:256]:
        if type(addrs) not in (list, tuple):
            continue
        for addr in list(addrs)[:64]:
            try:
                if getattr(addr, "family", None) != socket.AF_INET:
                    continue
                candidates.append(getattr(addr, "address", None))
            except Exception:  # noqa: BLE001 - 单项坏不崩整表、不回吐
                continue
    return tailscale_addresses_or_empty(candidates)


def tailscale_ipv4_addresses() -> List[str]:
    """本机 Tailscale 虚拟 IPv4 地址（去重；没有就返回空列表，不编）。"""
    return tailscale_addresses_or_empty(
        _tailscale_ip_from_cli() + _tailscale_ip_from_interfaces())


def tailscale_ipv4() -> Optional[str]:
    """本机第一个 Tailscale 虚拟 IPv4 地址；未检测到返回 None。"""
    addresses = tailscale_ipv4_addresses()
    return addresses[0] if addresses else None


# ==================== 开关：期望模式 / 持久化 ====================


def _data_dir() -> Path:
    """持久化设置所在的数据目录（与 lan_access.json 同一解析顺序）。"""
    raw = (os.environ.get("JARVIS_DATA_DIR") or "").strip()
    if raw:
        return Path(raw).expanduser()
    try:
        from ..logging_config import resolve_data_dir

        return resolve_data_dir()
    except Exception:  # noqa: BLE001 - 解析失败时回落到程序目录 data
        return Path(__file__).resolve().parents[2] / "data"


def _settings_path() -> Path:
    return _data_dir() / REMOTE_MODE_FILENAME


def load_persisted_remote_mode() -> Tuple[str, str]:
    """读持久化设置。返回 ``(mode, source)``；文件缺失/损坏按 off 处理。

    读面判定委托 upgrade_value.read_marker_json_file 唯一权威：
    符号链接不跟随、64KiB 有界、重复键/NaN 拒绝——重复键后写
    ``tailscale`` 不能把远程模式翻开。
    """
    _state, raw = read_marker_json_file(_settings_path())
    mode = remote_mode_or_none(raw.get("mode")) if raw is not None else None
    if mode is None:
        return "off", "default"
    return mode, "persisted"


def persist_remote_mode(mode: str) -> Dict[str, Any]:
    """把期望模式写进数据目录。返回写盘后的记录；写失败时抛错（调用方转 500）。"""
    judged = remote_mode_or_none(mode)
    if judged is None:
        raise ValueError("远程模式只能是 off 或 tailscale。")
    mode = judged
    path = _settings_path()
    payload = {
        "mode": mode,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    # 整值覆盖跨进程串行 + 原子替换：裸 write_text 截断窗口里
    # load_persisted_remote_mode 会读到半份 JSON 按 off 处理。
    with exclusive_file_lock(f"{path}.lock", description="远程模式设置"):
        atomic_write_json(path, payload, trailing_newline=True)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass  # Windows 上 chmod 语义有限，忽略
    return payload


def resolve_remote_mode() -> Tuple[str, str, str]:
    """解析本次启动的期望模式。返回 ``(mode, source, note)``。

    优先级：环境变量 > 持久化设置 > 默认 off。环境变量写错时按 off 处理，
    并在 note 里写清原因（不静默、不猜）。
    """
    raw_env = os.environ.get(REMOTE_MODE_ENV) or ""
    if raw_env.strip():
        judged = remote_mode_or_none(raw_env)
        if judged is not None:
            return judged, "env", ""
        return (
            "off",
            "env",
            f"环境变量 {REMOTE_MODE_ENV} 不是合法取值（off/tailscale），已按 off 处理。",
        )
    mode, source = load_persisted_remote_mode()
    return mode, source, ""


from ..common.loopback import is_loopback_host as _is_loopback_host  # noqa: E402,F401


def effective_bind_host(requested_host: str, mode: str) -> str:
    """远程模式下的实际绑定地址。

    模式 tailscale 且请求的是回环地址时，改绑 ``0.0.0.0``（网关只监听
    本机所有网卡；Tailscale 虚拟网卡是其中之一，路由器公网端口不暴露，
    因为没有任何端口转发）。其它情况原样返回——显式指定的地址优先，
    默认回环在 off 模式下绝不改动。
    """
    tailscale = remote_mode_or_none(mode) == "tailscale"
    if type(requested_host) is str and not requested_host.strip():
        # 空 host 原样透传给 uvicorn 等于绑全部网卡；无显式地址时
        # off 回环、tailscale 才通配。
        return "0.0.0.0" if tailscale else "127.0.0.1"
    judged = listen_host_or_none(requested_host)
    if judged is None:
        # 垃圾显式主机（换行/host:port/容器/evil 子类）不透传给
        # uvicorn 与日志，fail-closed 回环，钩子不跑。
        return "127.0.0.1"
    if tailscale and _is_loopback_host(judged):
        return "0.0.0.0"
    return judged


def _listen_host() -> str:
    raw = os.environ.get("JARVIS_LISTEN_HOST") or os.environ.get("HOST") or ""
    # 垃圾监听主机不骑行进状态响应、不读对外绑定；判定归 remote_value。
    return listen_host_or_none(raw) or "127.0.0.1"


def _listen_port() -> Optional[int]:
    raw = os.environ.get("JARVIS_LISTEN_PORT") or ""
    if raw.strip():
        return listen_port_or_none(raw)
    # 读面同持久化设置：符号链接不跟随、64KiB 有界、重复键拒绝。
    _state, payload = read_marker_json_file(_data_dir() / "gateway.port")
    if payload is None:
        return None
    # 端口判定归 remote_value：true/99999/8080.5 不拼远程 URL。
    return listen_port_or_none(payload.get("port"))


def _external_bind_active() -> bool:
    """本进程是否真的绑了非回环地址（与 main.external_bind_enabled 同义，
    这里不 import main，避免启动期循环 import）。"""
    return external_bind(_listen_host())


def remote_access_status() -> Dict[str, Any]:
    """远程访问当前状态（设置页展示用；全部是实测值，不编）。

    * ``mode``：期望模式（环境变量 > 持久化 > off）。
    * ``startup_mode``：本进程启动时实际应用的模式（入口在启动时写入
      ``JARVIS_REMOTE_MODE_ACTIVE``）；未经入口启动的进程（如测试客户
      端）为 null，``startup_mode_known`` 为 false，这时按当前实际绑定
      推断是否生效，不假装知道启动模式。
    * ``active``：启动模式是 tailscale 且本进程已绑非回环地址。
    * ``restart_required``：期望模式与启动模式不一致——改了开关还没重启，
      本进程的绑定还没变；界面必须如实显示，不能假装已生效。
    """
    mode, source, note = resolve_remote_mode()
    raw_startup = _startup_mode()
    startup_known = raw_startup in REMOTE_MODES
    # 启动模式已知（经 __main__ / _runner 启动）时以它为准；未知时（如测试
    # 客户端、旧启动器）以当前实际绑定推断，不假装知道。
    startup_mode = raw_startup if startup_known else None
    effective_startup = startup_mode if startup_mode is not None else mode
    listen_host = _listen_host()
    listen_port = _listen_port()
    externally_bound = _external_bind_active()
    active = effective_startup == "tailscale" and externally_bound
    if startup_known:
        restart_required = mode != startup_mode
    else:
        restart_required = mode == "tailscale" and not externally_bound
    tailscale_ip = tailscale_ipv4()
    remote_url = (
        f"http://{tailscale_ip}:{listen_port}/"
        if active and tailscale_ip and listen_port
        else None
    )
    return {
        "mode": mode,
        "mode_source": source,
        "mode_note": note,
        "startup_mode": startup_mode,
        "startup_mode_known": startup_known,
        "active": active,
        "restart_required": restart_required,
        "tailscale_detected": tailscale_ip is not None,
        "tailscale_ip": tailscale_ip,
        "listen_host": listen_host,
        "listen_port": listen_port,
        "remote_url": remote_url,
        "risk_notice": RISK_NOTICE,
    }


