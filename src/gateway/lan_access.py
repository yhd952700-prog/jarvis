"""「手机访问（同一 Wi-Fi）」开关 —— 后端唯一入口。

设计底线
--------
* **默认关闭**：安装、升级、进程重启之后一律关闭；只有用户在设置页显式打开、
  并确认风险提示才生效。网关自己的监听地址一个字节都不改，仍然只有
  ``127.0.0.1``。
* **只绑一个网卡地址**：中继绑 ``LAN_IP:端口``，不是 ``0.0.0.0``。换了 Wi-Fi
  或拔了网线，这个地址不存在，手机就进不来；不会顺带监听新网络的地址。
* **持久化 + 网段保护**：记住"上次开启时的网段"，重启后网段不一致就自动关闭
  并提示，避免笔记本带到咖啡馆后对陌生 Wi-Fi 自动敞开。
* **关闭是同步的**：先掐断已建立的连接，再关监听端口，不需要重启进程。

这里只做"开关与设备管理"；配对、设备 Cookie、限流、转发都在
``scripts/ops/lan_relay.py``（以模块方式在本进程内运行）。
"""
from __future__ import annotations

import importlib.util
import ipaddress
import json
import math
import os
import socket
import threading
import time
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StrictBool

from ..common.device_value import (
    audit_details,
    collection_total,
    expires_in_or_zero,
    judged_device_rows,
    lan_port_or_none,
    pair_code_or_none,
    principal_or_empty,
    snapshot_urls,
    subnet_or_none,
    true_flag,
)
from ..common.env_compat import platform_data_dir
from ..common.atomic_value import strict_json_loads
from ..common.atomic_write import atomic_write_text
from ..common.redaction import contains_secret
from ..common.remote_value import (
    bounded_text_file_or_none,
    private_lan_ipv4_or_none,
)
from ..common.fs_permissions import restrict_to_current_user
from ..common.request_context import current_origin
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/lan-access", tags=["lan-access"])

RELAY_DIR_REL = Path("mobile_access")
SETTINGS_FILE = "lan_access.json"

#: 风险提示原文：前端原样展示，不另写一份，避免两处措辞不一致。
RISK_NOTICE = (
    "同一 Wi-Fi 下的其他设备可能嗅探到本页面的流量（当前是明文 HTTP）。"
    "仅在可信任的家庭网络开启；不要在咖啡馆、酒店、公司访客网络打开。"
)

_relay_module: Optional[ModuleType] = None
_module_lock = threading.Lock()


def _load_relay() -> ModuleType:
    """按文件路径加载中继脚本：它既能独立运行，也能被网关进程内复用。"""
    global _relay_module
    with _module_lock:
        if _relay_module is not None:
            return _relay_module
        path = Path(__file__).resolve().parents[2] / "scripts" / "ops" / "lan_relay.py"
        if not path.is_file():
            raise RuntimeError(f"找不到局域网中继脚本：{path}")
        spec = importlib.util.spec_from_file_location("jarvis_lan_relay", path)
        if spec is None or spec.loader is None:
            raise RuntimeError("局域网中继脚本无法加载。")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _relay_module = module
        return module


def _relay_dir() -> Path:
    path = _relay_module_data_dir() / RELAY_DIR_REL
    path.mkdir(parents=True, exist_ok=True)
    return path


def _relay_module_data_dir() -> Path:
    """与中继/设备会话完全一致的解析顺序。

    改名兼容：见 :mod:`common.env_compat` —— 新名优先，旧名/旧目录回退。
    """
    return platform_data_dir()


def _load_settings() -> Dict[str, Any]:
    # 严格 JSON + 有界 + 不跟随符号链接：重复键 enabled 翻转、
    # NaN、巨文件一律读空（保持关闭），不自动敞开（lan-check-b）。
    text = bounded_text_file_or_none(_relay_dir() / SETTINGS_FILE, 65536)
    if text is None:
        return {}
    ok, raw = strict_json_loads(text)
    return raw if ok and type(raw) is dict else {}


def _judged_settings(values: Dict[str, Any]) -> Dict[str, Any]:
    """落盘设置只认判定字段：enabled 只认真 True，principal/
    subnet/port 垃圾不落盘，容器绝不 repr 骑行（device-check-b）。"""
    if type(values) is not dict:
        values = {}
    out: Dict[str, Any] = {"enabled": true_flag(values.get("enabled"))}
    lan_ip = _private_ipv4(values.get("lan_ip"))
    if lan_ip:
        out["lan_ip"] = lan_ip
    subnet = subnet_or_none(values.get("subnet"))
    if subnet:
        out["subnet"] = subnet
    port = lan_port_or_none(values.get("port"))
    if port:
        out["port"] = port
    principal = principal_or_empty(values.get("principal"))
    if principal:
        out["principal"] = principal
    updated = values.get("updated_at") if type(values) is dict else None
    if type(updated) in (int, float) \
            and (type(updated) is int or math.isfinite(updated)) \
            and 0 <= updated <= 4102444800:
        out["updated_at"] = float(updated)
    return out


def _save_settings(values: Dict[str, Any]) -> None:
    path = _relay_dir() / SETTINGS_FILE
    # 原子替换不跟随符号链接：预置链接不覆写界外文件。
    atomic_write_text(
        path,
        json.dumps(_judged_settings(values), ensure_ascii=False, indent=2))
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    restrict_to_current_user(path)


def _private_ipv4(candidate: Any) -> Optional[str]:
    # 判定归 remote_value 唯一权威：is_private 含 0.0.0.0/TEST-NET，
    # 0.0.0.0 进来等于绑全部网卡（lan-check）。
    return private_lan_ipv4_or_none(candidate)


def _notice_or_none(value: Any) -> Optional[str]:
    """状态提示只认有界单行文本，容器绝不 repr 骑行。

    ci40: notice is prose (``已关闭。``), not a principal --
    principal judgement refused the sentence-final CJK
    punctuation and every real notice read None.  Prose
    judgement delegates to history_value.
    """
    from src.common.history_value import history_text_or_none

    if type(value) is not str:
        return None
    text = history_text_or_none(value.strip(), 512)
    if not text or contains_secret(text):
        return None
    return text


def _default_lan_ip() -> Optional[str]:
    """默认路由所在网卡的私有 IPv4；没有（没连网/只有公网地址）时返回 ``None``。"""
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("8.8.8.8", 80))
        candidate = probe.getsockname()[0]
        probe.close()
    except OSError:
        candidate = ""
    found = _private_ipv4(candidate)
    if found:
        return found
    try:
        for item in socket.gethostbyname_ex(socket.gethostname())[2]:
            found = _private_ipv4(item)
            if found:
                return found
    except OSError:
        pass
    return None


def _subnet_of(ip: Any) -> Optional[str]:
    judged = _private_ipv4(ip)
    if not judged:
        return None
    return str(ipaddress.ip_network(f"{judged}/24", strict=False))


def _listen_port() -> int:
    """网关实际监听端口。延迟导入 main，避免 create_app 阶段的循环导入。"""
    try:
        from .main import resolve_listen_port

        return lan_port_or_none(resolve_listen_port()) or 8080
    except Exception:  # noqa: BLE001 - 端口探测失败按默认值处理，绑定失败会再说
        return 8080


def _require_local() -> None:
    """开关、重新配对、吊销设备都只能在电脑上做（手机路由层已拦，这里兜底）。"""
    if current_origin().is_lan:
        raise HTTPException(
            status_code=403,
            detail="手机访问的开关与设备管理只能在电脑上操作。手机上可以看进度、审批和下达指令。",
        )


def _safe_attr(obj: Any, name: str) -> Any:
    """篡改 property 不崩状态面、不回吐异常文案。"""
    try:
        return getattr(obj, name, None)
    except Exception:  # noqa: BLE001
        return None


class _Runtime:
    """进程内中继的持有者；所有状态变更都在锁内完成。"""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._relay = None
        self._notice: Optional[str] = None
        self._resumed = False

    # ---- 读 ---------------------------------------------------------------
    @property
    def running(self) -> bool:
        return self._relay is not None

    def _current(self):
        return self._relay

    def _status_locked(self) -> Dict[str, Any]:
        relay = self._relay
        if relay is None:
            settings = _load_settings()
            return {
                "enabled": False,
                "lan_ip": None,
                "port": lan_port_or_none(settings.get("port"))
                or _listen_port(),
                "urls": [],
                "pair_code": None,
                "pair_expires_in": 0,
                "pair_url": None,
                "devices": [],
                "online_count": 0,
                "subnet": subnet_or_none(settings.get("subnet")),
                "notice": _notice_or_none(self._notice),
                "risk_notice": RISK_NOTICE,
            }
        try:
            snapshot = relay.status()
        except Exception:  # noqa: BLE001 - 篡改中继不崩状态面
            snapshot = {}
        if type(snapshot) is not dict:
            snapshot = {}
        lan_ip = _private_ipv4(_safe_attr(relay, "lan_host"))
        pair_urls = snapshot_urls(snapshot.get("pair_urls"))
        return {
            "enabled": True,
            "lan_ip": lan_ip,
            "port": lan_port_or_none(_safe_attr(relay, "lan_port"))
            or _listen_port(),
            "urls": snapshot_urls(snapshot.get("lan_urls")),
            "pair_code": pair_code_or_none(snapshot.get("pair_code")),
            "pair_expires_in": expires_in_or_zero(
                snapshot.get("pair_expires_in")),
            "pair_url": pair_urls[0] if pair_urls else None,
            "devices": judged_device_rows(snapshot.get("devices")),
            "online_count": collection_total(
                snapshot.get("online_count"), 0),
            "subnet": _subnet_of(lan_ip),
            "notice": _notice_or_none(self._notice),
            "risk_notice": RISK_NOTICE,
        }

    # ---- 开 ---------------------------------------------------------------
    def enable(self, principal: str = "") -> Dict[str, Any]:
        with self._lock:
            if self._relay is not None:
                return self._status_locked()
            ip = _default_lan_ip()
            if not ip:
                raise HTTPException(
                    status_code=409,
                    detail="这台电脑现在没有局域网地址（没连 Wi-Fi 或网线）。连上家庭网络后再开启。",
                )
            port = _listen_port()
            module = _load_relay()
            try:
                relay = module.start_inline(
                    backend_host="127.0.0.1",
                    backend_port=port,
                    lan_host=ip,
                    lan_port=port,
                )
            except OSError as exc:
                # 异常原文不回吐（可能骑行路径/秘密），只留类型名。
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"局域网地址 {ip}:{port} 无法监听"
                        f"（{type(exc).__name__}）。"
                        "可能是端口被占用，或 Windows 防火墙拦截了本次绑定。"
                    ),
                ) from exc
            self._relay = relay
            self._notice = None
            _save_settings(
                {
                    "enabled": True,
                    "lan_ip": ip,
                    "subnet": _subnet_of(ip),
                    "port": port,
                    # 谁开的开关：手机换到的令牌就以这个账号的身份签发。
                    "principal": principal_or_empty(principal),
                    "updated_at": time.time(),
                }
            )
            return self._status_locked()

    # ---- 关 ---------------------------------------------------------------
    def disable(self, *, notice: Optional[str] = None, persist: bool = True) -> Dict[str, Any]:
        with self._lock:
            relay = self._relay
            self._relay = None
            if relay is not None:
                try:
                    relay.stop()
                except Exception:  # noqa: BLE001 - 关闭失败也必须让开关归零
                    pass
            self._notice = _notice_or_none(notice)
            if persist:
                settings = _load_settings()
                settings["enabled"] = False
                settings["updated_at"] = time.time()
                try:
                    _save_settings(settings)
                except OSError:
                    pass
            return self._status_locked()

    # ---- 网络变化保护 -----------------------------------------------------
    def guard_network(self) -> None:
        """当前网段与记录不一致时自动关闭（重启后、或拔插网线后都会走到）。"""
        with self._lock:
            relay = self._relay
            if relay is None:
                return
            current = _default_lan_ip()
            if not current:
                self.disable(notice="网络已变化，局域网访问已关闭：这台电脑现在没有局域网地址。")
                return
            if _subnet_of(current) != _subnet_of(_safe_attr(relay, "lan_host")):
                self.disable(notice="网络已变化，局域网访问已关闭。需要时请在设置里重新开启。")

    def resume(self) -> None:
        with self._lock:
            if self._resumed:
                return
            self._resumed = True
            settings = _load_settings()
            # 只认真 True：存量 enabled="false" 绝不自动敞开局域网。
            if not true_flag(settings.get("enabled")):
                return
            current = _default_lan_ip()
            if not current:
                self._notice = "上次开启过手机访问，但这台电脑现在没有局域网地址，已保持关闭。"
                _save_settings({**settings, "enabled": False})
                return
            stored_subnet = subnet_or_none(settings.get("subnet"))
            if stored_subnet and _subnet_of(current) != stored_subnet:
                self._notice = "网络已变化，局域网访问已关闭。需要时请在设置里重新开启。"
                _save_settings({**settings, "enabled": False, "updated_at": time.time()})
                return
        # 锁外启动：绑定端口可能阻塞几百毫秒，不要卡住状态查询。
        try:
            self.enable(principal_or_empty(settings.get("principal")))
        except HTTPException as exc:
            self._notice = f"上次开启过手机访问，但这次没能自动恢复：{exc.detail}"

    # ---- 设备 -------------------------------------------------------------
    def rotate_pair(self) -> Dict[str, Any]:
        with self._lock:
            if self._relay is None:
                raise HTTPException(status_code=409, detail="手机访问没有开启。")
            snapshot = self._relay.relay.rotate_pair_code()
            self._relay.relay.pair_guard.reset()
            if not isinstance(snapshot, dict):
                snapshot = {}
            pair_urls = snapshot_urls(snapshot.get("pair_urls"))
            out = audit_details(snapshot)
            out.update({
                "pair_code": pair_code_or_none(snapshot.get("pair_code")),
                "pair_expires_in": expires_in_or_zero(
                    snapshot.get("pair_expires_in")),
                "pair_url": pair_urls[0] if pair_urls else None,
                "pair_urls": pair_urls,
                "lan_urls": snapshot_urls(snapshot.get("lan_urls")),
            })
            return out

    def devices(self) -> Dict[str, Any]:
        with self._lock:
            if self._relay is None:
                return {"devices": [], "enabled": False}
            return {
                "devices": judged_device_rows(
                    self._relay.relay.devices_snapshot()),
                "enabled": True,
            }

    def revoke(self, device_id: str) -> Dict[str, Any]:
        with self._lock:
            if self._relay is None:
                raise HTTPException(status_code=409, detail="手机访问没有开启。")
            relay_state = self._relay.relay
            judged_id = principal_or_empty(device_id)
            record = relay_state.devices.pop(judged_id) if judged_id else None
            if record is None:
                raise HTTPException(status_code=404, detail="设备不存在（可能已经被移除）。")
            if isinstance(record, dict):
                module = _load_relay()
                module._revoke_tokens(relay_state, record)
            # 同步网关设备注册表：设置页设备列表标记已撤销、JTI 吊销。
            relay_state.notify_gateway_revoked(judged_id)
            relay_state.close_device_connections(judged_id)
            return {"revoked": 1, "id": judged_id}

    def revoke_all(self) -> Dict[str, Any]:
        with self._lock:
            if self._relay is None:
                raise HTTPException(status_code=409, detail="手机访问没有开启。")
            relay_state = self._relay.relay
            records = relay_state.devices.clear()
            if not isinstance(records, (list, tuple)):
                records = []
            module = _load_relay()
            revoked = 0
            for record in records:
                # 一条坏行不拖垮其余设备吊销（device-check-b）。
                if not isinstance(record, dict):
                    continue
                try:
                    module._revoke_tokens(relay_state, record)
                except Exception:  # noqa: BLE001 - 继续吊销其余设备
                    pass
                relay_state.notify_gateway_revoked(
                    principal_or_empty(record.get("id")))
                revoked += 1
            relay_state.close_all_connections()
            relay_state.rotate_pair_code()
            relay_state.pair_guard.reset()
            return {"revoked": revoked}


_state = _Runtime()


def resume_on_startup() -> None:
    """网关启动时调用：按记录恢复，或按网段变化自动关闭。"""
    try:
        _state.resume()
    except Exception:  # noqa: BLE001 - 启动恢复失败不能拖垮网关
        pass


def shutdown_lan_access() -> None:
    """进程退出时停掉中继，但**保留**"上次是开着的"这条记录。

    下次启动会走 ``resume_on_startup``：网段没变就自动恢复，变了就自动关闭并提示。
    """
    _state.disable(persist=False, notice=None)


@router.get("/status", response_model=Dict)
def lan_access_status(_: str = Depends(require_admin_principal)) -> Dict:
    _require_local()
    _state.guard_network()
    with _state._lock:
        return _state._status_locked()


class LanAccessEnableRequest(BaseModel):
    #: 用户必须显式确认风险提示；缺省或 false 一律拒绝，避免"顺手打开"。
    confirm_risk: StrictBool = False


@router.post("/enable", response_model=Dict)
def lan_access_enable(
    req: LanAccessEnableRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict:
    _require_local()
    if not req.confirm_risk:
        raise HTTPException(
            status_code=400,
            detail=f"开启前需要确认风险：{RISK_NOTICE}",
        )
    with _state._lock:
        return _state.enable(principal)


@router.post("/disable", response_model=Dict)
def lan_access_disable(_: str = Depends(require_admin_principal)) -> Dict:
    _require_local()
    with _state._lock:
        return _state.disable(notice="已关闭：所有手机连接已断开，局域网端口不再监听。")


@router.post("/pair/rotate", response_model=Dict)
def lan_access_rotate(_: str = Depends(require_admin_principal)) -> Dict:
    _require_local()
    return _state.rotate_pair()


@router.get("/devices", response_model=Dict)
def lan_access_devices(_: str = Depends(require_admin_principal)) -> Dict:
    _require_local()
    return _state.devices()


@router.post("/devices/{device_id}/revoke", response_model=Dict)
def lan_access_revoke(device_id: str, _: str = Depends(require_admin_principal)) -> Dict:
    _require_local()
    return _state.revoke(device_id)


@router.post("/devices/revoke-all", response_model=Dict)
def lan_access_revoke_all(_: str = Depends(require_admin_principal)) -> Dict:
    _require_local()
    return _state.revoke_all()
