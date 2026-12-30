"""手机设备的会话换发（只对局域网中继开放）。

为什么不在手机上输管理员密码
----------------------------
手机浏览器与电脑之间是明文 HTTP。把管理员密码放进请求体，等于把长期凭据
暴露给同网段任何一个抓包的人，而且用户会在手机上反复输入它。这里改成：

1. 手机只持有一枚**设备 Cookie**（配对码换来的随机 secret，HttpOnly）；
2. 局域网中继（回环进程）用「设备 ID + 共享密钥」向网关换一张令牌；
3. 网关只对**回环 + 共享密钥匹配**的请求签发，且签出的令牌只用于这台设备。

共享密钥写在数据目录 ``mobile_access/relay.secret``，只有本机当前用户可读；
手机永远拿不到它，也永远不需要知道管理员密码。

令牌有效期沿用账号体系的 TTL 配置（不在这里另设一套），吊销仍走
``/v1/auth/logout`` —— 中继记录着每台设备拿到的令牌，踢设备时逐个注销。
"""
from __future__ import annotations

import os
import secrets
import threading
import time
from collections import deque
from pathlib import Path
from typing import Deque, Dict, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..common.atomic_value import strict_json_loads
from ..common.device_value import relay_secret_or_none, true_flag
from ..common.remote_value import bounded_text_file_or_none
from ..common.fs_permissions import restrict_to_current_user
from ..common.session_value import (
    device_id_or_none,
    session_label_or_none,
    session_text_clean,
    stored_config_principal,
)
from ..common.request_context import (
    LAN_CHANNEL,
    RequestOrigin,
    reset_origin,
    set_origin,
)
from .auth import issue_token_for

# proof37: /auth/device is formal relay surface, not deprecated.
router = APIRouter(prefix="/v1", tags=["auth"])

RELAY_HEADER = "x-jarvis-relay"
CHANNEL_HEADER = "x-jarvis-channel"
DEVICE_HEADER = "x-jarvis-device"
CLIENT_IP_HEADER = "x-jarvis-client-ip"

RELAY_DIR_REL = Path("mobile_access")
SECRET_FILE = "relay.secret"

#: 每台设备换令牌的上限：正常一次页面加载只换一次，60 次/分钟足够，
#: 同时挡住"配对后拿 Cookie 刷令牌"的滥用。
_ISSUE_WINDOW_SECONDS = 60
_ISSUE_MAX = 60

_secret_lock = threading.Lock()
_secret_cache: Optional[str] = None
_secret_mtime: float = 0.0
# 缓存键 = (路径, mtime_ns, size, inode)：仅 float mtime 时，换数据
# 目录或同 mtime 轮换（保留时间戳的恢复/复制）会继续发旧密钥、
# 拒新密钥（cache-sweep 2026-12-26）。
_secret_stamp: Optional[tuple] = None

_issue_lock = threading.Lock()
_issue_history: Dict[str, Deque[float]] = {}


def _data_dir() -> Path:
    """与 ``scripts/ops/lan_relay.py`` 共用同一出口（两处必须指向同一目录）。

    第十四批分片 A：删手写平台基目录复制，统一委托
    ``env_compat.platform_data_dir``（platformdirs 基目录唯一权威，
    含 LIUHAO_DATA_DIR / 旧目录回退，relay.secret 不与数据分家）。
    """
    from src.common.env_compat import platform_data_dir

    return platform_data_dir()


def relay_dir() -> Path:
    path = _data_dir() / RELAY_DIR_REL
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_relay_secret() -> str:
    """读取（必要时创建）中继共享密钥；文件权限收紧到当前用户。

    Bounded no-symlink read (remote_value authority): a
    symlinked/weak/oversized secret file never authenticates
    and never overwrites its target; it is replaced in place
    via atomic_write (0600, no symlink follow).
    """
    global _secret_cache, _secret_mtime, _secret_stamp
    path = relay_dir() / SECRET_FILE
    with _secret_lock:
        try:
            stat = path.stat()
            stamp = (str(path), stat.st_mtime_ns, stat.st_size,
                     stat.st_ino)
        except OSError:
            stamp = None
        if _secret_cache and stamp is not None and stamp == _secret_stamp \
                and relay_secret_or_none(_secret_cache):
            return _secret_cache
        raw = bounded_text_file_or_none(path, 4096)
        value = relay_secret_or_none(raw) if raw is not None else None
        if not value:
            value = secrets.token_urlsafe(32)
            from src.common.atomic_write import atomic_write_text

            atomic_write_text(path, value)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
            restrict_to_current_user(path)
            stat = path.stat()
            stamp = (str(path), stat.st_mtime_ns, stat.st_size,
                     stat.st_ino)
        _secret_cache = value
        _secret_mtime = stamp[1] / 1e9 if stamp else 0.0
        _secret_stamp = stamp
        return value


def _is_loopback(request: Request) -> bool:
    # 回环判定归 loopback 唯一权威：127/8、mapped 形与
    # auth/owner 同口径，三字面量会误拒合法中继对端形态。
    from ..common.origin_value import loopback_client_value

    client = request.client
    host = (client.host if client else "") or ""
    return loopback_client_value(host)


def relay_authorized(request: Request) -> bool:
    """中继身份：必须来自回环，且共享密钥匹配。"""
    if not _is_loopback(request):
        return False
    supplied = (request.headers.get(RELAY_HEADER) or "").strip()
    if not supplied:
        return False
    try:
        expected = load_relay_secret()
    except OSError:
        return False
    if not isinstance(expected, str) or not expected:
        return False
    # 非 ASCII 请求头 compare_digest(str) 会抛 TypeError，按字节比。
    return secrets.compare_digest(
        supplied.encode("utf-8"), expected.encode("utf-8"))


def _device_principal() -> Optional[str]:
    """手机设备令牌以谁的身份签发。

    优先用「在电脑上打开开关的那个人」——记录在 ``mobile_access/lan_access.json``；
    找不到时退回本机根账号。两者都没有就返回 ``None``：不猜、不降级成匿名。
    """
    try:
        raw = bounded_text_file_or_none(
            relay_dir() / "lan_access.json", 1024 * 1024)
        ok, settings = strict_json_loads(raw) if raw is not None \
            else (False, None)
        if not ok:
            settings = None
        # Corrupt config (JSON list, list principal) falls back
        # to root; it previously crashed token issue with
        # AttributeError or issued for a repr principal.
        principal = stored_config_principal(settings)
        if principal:
            return principal
    except (OSError, ValueError):
        pass
    return _root_principal()


def device_principal() -> Optional[str]:
    """手机设备令牌的签发主体（供 cross_device relay 登记共用同一口径）。"""
    return _device_principal()


def _root_principal() -> Optional[str]:
    """本机最高权限账号；没有账号树时返回 None（不猜、不降级）。"""
    try:
        from ..kernels.identity import get_identity_manager

        nodes = get_identity_manager().account_nodes()
    except Exception:  # noqa: BLE001 - 账号内核不可用按"没有可登录账号"处理
        return None
    if type(nodes) is not dict:
        return None
    roots = []
    for node in list(dict.values(nodes))[:10000]:
        try:
            # Instance-dict read: property hooks never run/crash.
            fields = object.__getattribute__(node, "__dict__")
        except Exception:  # noqa: BLE001 - garbage node skipped
            continue
        if type(fields) is not dict:
            continue
        # AccountNode.is_root is a property (parent_id is None),
        # never an instance-dict field; reading __dict__ only
        # missed every real root and relay mint always 409ed.
        if not (true_flag(dict.get(fields, "is_root", False))
                or dict.get(fields, "parent_id", "x") is None):
            continue
        judged = session_label_or_none(
            dict.get(fields, "principal"), 256)
        if judged:
            roots.append(judged)
    roots.sort()
    return roots[0] if roots else None


def install_origin_middleware(app) -> None:
    """把"这次请求来自本机还是手机"写进 ContextVar，供审计与策略读取。

    只有「回环 + 中继共享密钥」的请求才被标记为 ``lan``。手机可以直接伪造
    ``X-Jarvis-Channel: lan``，但拿不到 ``relay.secret``，因此不会被采信。
    """

    @app.middleware("http")
    async def _origin_middleware(request: Request, call_next):
        origin = RequestOrigin()
        try:
            channel = (request.headers.get(CHANNEL_HEADER) or "").strip().lower()
            if channel == LAN_CHANNEL and relay_authorized(request):
                origin = RequestOrigin(
                    channel=LAN_CHANNEL,
                    device_id=session_text_clean(
                        request.headers.get(DEVICE_HEADER), 64),
                    remote_ip=session_text_clean(
                        request.headers.get(CLIENT_IP_HEADER), 64),
                )
        except Exception:  # noqa: BLE001 - 来源识别失败按本机处理，不影响请求
            origin = RequestOrigin()
        token = set_origin(origin)
        try:
            return await call_next(request)
        finally:
            reset_origin(token)


_ISSUE_MAX_DEVICES = 1000


def _rate_limited(device_id: str) -> bool:
    if device_id_or_none(device_id) is None:
        return True
    now = time.time()
    with _issue_lock:
        # Purge expired device entries so the history cannot
        # grow without bound across device ids.
        for key in list(_issue_history)[:_ISSUE_MAX_DEVICES + 1]:
            entries = _issue_history.get(key)
            if type(entries) is not deque:
                _issue_history.pop(key, None)
                continue
            while entries and type(entries[0]) in (int, float) \
                    and now - entries[0] > _ISSUE_WINDOW_SECONDS:
                entries.popleft()
            if entries and type(entries[0]) not in (int, float):
                _issue_history.pop(key, None)
                continue
            if not entries and key != device_id:
                _issue_history.pop(key, None)
        if device_id not in _issue_history \
                and len(_issue_history) >= _ISSUE_MAX_DEVICES:
            return True
        history = _issue_history.setdefault(device_id, deque())
        if len(history) >= _ISSUE_MAX:
            return True
        history.append(now)
        return False


class DeviceLoginRequest(BaseModel):
    device_id: str = Field(..., min_length=4, max_length=64, description="中继分配的设备 ID")
    device_name: str = Field("手机", max_length=64, description="设备名（仅用于展示）")


@router.post("/auth/device", response_model=Dict)
def auth_device(req: DeviceLoginRequest, request: Request) -> Dict:
    """用设备身份换一张令牌：只接受局域网中继的回环请求。

    与网关设备注册表互通（device_registry）：已撤销的 relay 设备
    在这里被拒绝再换令牌（relay Cookie 单独不再够用）；未登记的
    设备自动登记进注册表，桌面设置页能看到、能撤销；签发的令牌
    JTI 记到设备名下，撤销时逐个吊销。
    """
    if not relay_authorized(request):
        raise HTTPException(
            status_code=403,
            detail="设备会话只能由本机的手机访问中继换取。手机上不需要、也不能输入管理员密码。",
        )
    judged_device = device_id_or_none(req.device_id)
    judged_name = session_label_or_none(req.device_name, 64)
    if judged_device is None or judged_name is None:
        raise HTTPException(status_code=422, detail="设备标识无效。")
    req.device_id = judged_device
    req.device_name = judged_name or "手机"
    if _rate_limited(req.device_id):
        raise HTTPException(status_code=429, detail="这台设备换令牌过于频繁，请稍后再试。")
    principal = _device_principal()
    if not principal:
        raise HTTPException(
            status_code=409,
            detail="这台电脑还没有可登录的账号，先在电脑上完成账号设置再开启手机访问。",
        )

    from . import device_registry

    def _check_and_register(data):
        device = device_registry.register_relay_device(
            data,
            relay_device_id=req.device_id,
            name=req.device_name,
            principal=principal,
        )
        return device["device_id"], bool(device.get("revoked_at"))

    registry_device_id, revoked = device_registry.mutate(_check_and_register)
    if revoked:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "device_revoked",
                "message": "这台设备已被撤销，请在电脑上重新配对。",
            },
        )
    payload = issue_token_for(principal, "mobile")

    def _record(data):
        device = device_registry.find_device(data, registry_device_id)
        if device is not None and not device.get("revoked_at"):
            device_registry.record_token_jtis(
                data,
                device,
                access_jti=str(payload.get("access_jti") or ""),
                refresh_jti=str(payload.get("refresh_jti") or ""),
            )
            return False
        # 竞态：签发与记录之间桌面刚撤销了这台设备——这对令牌还没记到
        # 设备名下，撤销那侧吊销不到，这里当场吊销，不让它活着出去。
        return True

    if device_registry.mutate(_record):
        device_registry.revoke_token_jtis(
            str(payload.get("access_jti") or ""),
            str(payload.get("refresh_jti") or ""),
        )
        raise HTTPException(
            status_code=403,
            detail={
                "code": "device_revoked",
                "message": "这台设备已被撤销，请在电脑上重新配对。",
            },
        )
    # 换令牌成功是设备真实在线信号：此前断连通知过的绑定员工
    # 当前 offline 才 restored（函数内 import 防模块环）。
    from . import device_connection

    device_connection.note_device_connected(
        registry_device_id, source="auth_device")
    payload["device_id"] = req.device_id
    payload["registry_device_id"] = registry_device_id
    return payload
