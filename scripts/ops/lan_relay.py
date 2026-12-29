#!/usr/bin/env python3
"""局域网手机中继（手机端唯一的局域网入口）。

为什么要这一层
--------------
网关默认只绑 ``127.0.0.1``，手机在同一 Wi-Fi 下连不上；而直接把网关改成
``0.0.0.0`` 会同时放开 ``/docs``、``/v1/ready`` 与完整健康探针，且手机同源
写请求仍会被网关的 Origin 守卫 403。

本进程把「局域网暴露面」收在一个独立端口里：

* 只转发到回环网关（``127.0.0.1:<backend_port>``），网关监听地址一个字节都不改；
* 转发时把 ``Origin`` / ``Host`` 改写成回环地址，命中网关既有的回环白名单；
* 在**这一层**关掉开发接口（``/docs``、``/redoc``、``/openapi.json``、``/v1/ready``），
  并把 ``/v1/health`` 裁成 ``status`` + ``timestamp``；
* 未配对设备只能看到配对页，看不到任何业务接口；
* 设备凭证、最近连接、单踢/全踢、登录失败冷却都在本进程内完成。

默认关闭：只有电脑端显式运行本脚本（或启动器 ``--mobile-access``）才会监听
局域网。进程退出即断开所有手机会话。

管理面
------
另起一个只绑 ``127.0.0.1`` 的管理端口，供 ``scripts/mobile_access.py`` 使用；
管理接口要求 ``Authorization: Bearer <数据目录/mobile_access/admin.token>``。
手机永远拿不到这个令牌。
"""
from __future__ import annotations

import argparse
import html
import http.client
import json
import os
import re
import secrets
import signal
import socket
import sys
import threading
import time
import traceback
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, quote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.common.atomic_value import strict_json_loads  # noqa: E402
from src.common.remote_value import (  # noqa: E402
    bounded_text_file_or_none,
    judged_log_record,
    lan_host_or_none,
    loopback_backend_or_none,
    private_lan_ipv4_or_none,
)
from src.common.relay_value import (  # noqa: E402
    MAX_FORM_BYTES,
    MAX_HEADER_COUNT,
    clean_device_id,
    clean_device_record,
    clean_health,
    clean_session,
    clean_token,
    connection_tokens,
    content_length_or_none,
    judged_count,
    judged_json_loads,
    judged_epoch,
    judged_upstream_status,
    normalized_path,
    origin_is_own as _origin_is_own_value,
    parse_device_cookie,
    path_at_or_under,
    port_or_none,
    revoked_ids_or_empty,
    safe_header as _safe_header,
    secret_equal,
    session_fresh,
    strip_response_header,
    strip_upstream_header,
)

#: 中继写入的数据（设备表、管理令牌、运行状态）。开发态落在平台数据目录，
#: 不往仓库里写文件。
DATA_DIR_ENV = "JARVIS_DATA_DIR"
RELAY_DIR_REL = Path("mobile_access")
DEVICE_FILE = "devices.json"
ADMIN_TOKEN_FILE = "admin.token"
STATE_FILE = "relay.json"

#: 配对码有效期与长度。一次性：配对成功即作废。
#: 5 分钟：同一 Wi-Fi 内 6 位码可被穷举，窗口越长越危险（见 PairGuard）。
PAIR_TTL_SECONDS = 300
PAIR_CODE_DIGITS = 6

#: 配对失败锁定：同一来源 IP 10 分钟内错 5 次 → 锁 15 分钟；
#: 全局（不限 IP）错 20 次 → 当前码直接作废，必须回电脑重新生成。
PAIR_FAIL_WINDOW_SECONDS = 600
PAIR_FAIL_MAX = 5
PAIR_LOCK_SECONDS = 900
PAIR_GLOBAL_FAIL_MAX = 20

#: 设备 Cookie 校验失败限流：同一 IP 1 分钟内 10 次无效 → 429。
TOKEN_FAIL_WINDOW_SECONDS = 60
TOKEN_FAIL_MAX = 10

#: 登录失败冷却：同一设备 + 来源 IP，窗口内 5 次失败 → 冷却 15 分钟。
FAIL_WINDOW_SECONDS = 300
FAIL_MAX = 5
FAIL_COOLDOWN_SECONDS = 900

#: 手机请求明细（只在本机，2MB 轮转）。与网关审计互补：网关记业务动作，
#: 这里记"哪台设备、哪个 IP、什么时候、请求了什么"。
ACCESS_LOG_FILE = "access.jsonl"
ACCESS_LOG_MAX_BYTES = 2 * 1024 * 1024

#: 配对页 / 管理面的最小触控尺寸。
MIN_TOUCH_PX = 44

#: 对局域网一律不存在的开发接口（段边界判定，见 _is_blocked_path）。
_BLOCKED_PREFIXES = ("/docs", "/redoc", "/openapi.json")
_BLOCKED_EXACT = {"/v1/ready"}


def _is_blocked_path(path: str) -> bool:
    normalized = normalized_path(path)
    if normalized is None:
        return True
    if normalized in _BLOCKED_EXACT:
        return True
    return any(path_at_or_under(path, prefix) for prefix in _BLOCKED_PREFIXES)


COOKIE_NAME = "jarvis_relay_device"

def _data_dir() -> Path:
    """与网关 device_sessions 共用同一出口（两处必须指向同一目录）。

    第十四批分片 A：删手写平台基目录复制，统一委托
    ``src.common.env_compat.platform_data_dir``（platformdirs 基目录
    唯一权威，含旧名 env / 旧目录回退）。独立运行本脚本时把仓库根
    补进 sys.path 以便导入。
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from src.common.env_compat import platform_data_dir

    return platform_data_dir()


def _relay_dir() -> Path:
    path = _data_dir() / RELAY_DIR_REL
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_private(path: Path, content: str) -> None:
    """写文件并把权限收紧到当前用户（Windows 下 os.chmod 语义有限，尽力而为）。

    Windows 上 ``os.replace`` 偶尔会被杀毒/索引器短暂占用（WinError 5），
    这里重试几次再退化为直接覆盖 —— 让"记录最近连接时间"这种后台写
    不至于把一次正常的页面请求变成 500。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    # 唯一 tmp 名：固定名并发写（touch/remember）会互相覆盖/抢 replace。
    tmp = path.with_suffix(path.suffix + f".{secrets.token_hex(6)}.tmp")
    # O_EXCL 不跟随预置符号链接：tmp 名被抢占也不覆写界外文件。
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                 | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(content)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            break
        except PermissionError:
            if attempt == 5:
                # 退化直写只认非符号链接：链接目标绝不覆写。
                if path.is_symlink():
                    raise
                path.write_text(content, encoding="utf-8")
                try:
                    tmp.unlink()
                except OSError:
                    pass
            else:
                time.sleep(0.05 * (attempt + 1))
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _admin_token() -> str:
    path = _relay_dir() / ADMIN_TOKEN_FILE
    # 有界 + 不跟随符号链接：链接指向的界外令牌不采信，轮换新令牌。
    text = bounded_text_file_or_none(path, 8192)
    value = clean_token(text.strip()) if text else None
    # 弱令牌文件不照收：本机生成的令牌 43 字符，短值轮换
    # （relay-check-c）。
    if value and len(value) >= 32:
        return value
    value = secrets.token_urlsafe(32)
    _write_private(path, value)
    return value


def _relay_secret() -> str:
    """与网关共享的密钥：证明"这次转发来自本机中继"，而不是手机自己编的请求头。

    网关侧由 ``src/gateway/device_sessions.py`` 读取同一个文件；两边路径必须一致。
    """
    path = _relay_dir() / "relay.secret"
    text = bounded_text_file_or_none(path, 8192)
    value = clean_token(text.strip()) if text else None
    value = value if value and len(value) >= 32 else ""
    if not value:
        value = secrets.token_urlsafe(32)
        _write_private(path, value)
    return value


def _lan_ipv4_addresses() -> List[str]:
    """枚举本机可用于局域网访问的 IPv4（只认 RFC1918 + CGNAT）。

    判定归 remote_value 唯一权威：is_private 含 TEST-NET/保留段，
    非字符串条目此前 startswith 崩面（lan-check）。
    """
    found: List[str] = []

    def _accept(item: Any) -> None:
        judged = private_lan_ipv4_or_none(item)
        if judged and judged not in found:
            found.append(judged)

    try:
        host = socket.gethostname()
        for item in socket.gethostbyname_ex(host)[2]:
            _accept(item)
    except (OSError, TypeError, IndexError):
        pass
    if not found:
        # 不依赖默认路由（UDP connect 不发包），只取出口网卡地址。
        probe = None
        try:
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            probe.connect(("8.8.8.8", 80))
            _accept(probe.getsockname()[0])
        except (OSError, TypeError, IndexError):
            pass
        finally:
            if probe is not None:
                probe.close()
    return found


def _device_name(user_agent: Any) -> str:
    ua = user_agent[:500] if type(user_agent) is str else ""
    if "iPhone" in ua:
        return "iPhone"
    if "iPad" in ua:
        return "iPad"
    if "Android" in ua:
        match = re.search(r"Android[^;)]*", ua)
        return "Android 手机" if not match else "Android 手机"
    if "Macintosh" in ua:
        return "Mac 浏览器"
    if "Windows" in ua:
        return "Windows 浏览器"
    return "手机浏览器"


def _judged_foreign(value: Any) -> Dict[str, Any]:
    """旧版外键保留有界：键数/单键体积/总体积封顶，垃圾不回写。

    外键此前无界原样保留：注入的巨 blob/secret 每次保存都回写
    （lan-check-b）。合法旧键（pairing_codes/devices）远小于上限。"""
    if type(value) is not dict:
        return {}
    out: Dict[str, Any] = {}
    total = 0
    for key in list(dict.keys(value))[:16]:
        if type(key) is not str or not key or len(key) > 128:
            continue
        item = dict.get(value, key)
        try:
            size = len(json.dumps(item, ensure_ascii=False).encode("utf-8"))
        except (TypeError, ValueError, RecursionError):
            continue
        if size > 256 * 1024 or total + size > 1024 * 1024:
            continue
        total += size
        out[key] = item
    return out



class DeviceStore:
    """设备表：设备名 / 最近连接 / IP / 已签发的网关令牌。"""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.RLock()
        self._devices: Dict[str, Dict[str, Any]] = {}
        # 旧版网关注册表与本表共用 devices.json（pairing_codes/devices 键）；
        # 保存时原样保留未知顶层键，过渡期不抹掉网关数据（网关已迁往
        # gateway_devices.json，见 src/gateway/device_registry.py）。
        self._foreign_keys: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        # 有界 + 严格 JSON + 不跟随符号链接：重复键换设备 secret、
        # 巨表无界读、链接读界外一律整表不采信（lan-check-b）。
        raw_text = bounded_text_file_or_none(self._path, 8 * 1024 * 1024)
        if raw_text is None:
            if self._path.exists() or self._path.is_symlink():
                self._quarantine()
            self._devices = {}
            return
        ok, raw = strict_json_loads(raw_text)
        if not ok or type(raw) is not dict:
            # 损坏表不拖垮中继，但原文件先隔离保留，保存时不静默覆盖证据。
            self._quarantine(raw_text)
            self._devices = {}
            return
        for key in list(dict.keys(raw))[:11000]:
            value = dict.get(raw, key)
            cleaned = clean_device_record(key, value)
            if cleaned is not None:
                if len(self._devices) < 10000:
                    self._devices[cleaned["id"]] = cleaned
            elif type(value) is dict and dict.get(value, "secret"):
                # 形似设备但垃圾的行不冒充设备、也不当外键原样回写。
                continue
            else:
                self._foreign_keys = _judged_foreign(
                    {**self._foreign_keys, str(key): value})

    def _quarantine(self, raw_text: str = "") -> None:
        try:
            quarantine = self._path.with_suffix(
                self._path.suffix + f".corrupt-{int(time.time())}")
            if quarantine.exists() or quarantine.is_symlink():
                return
            fd = os.open(quarantine, os.O_WRONLY | os.O_CREAT
                         | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(raw_text[:1024 * 1024])
        except OSError:
            pass

    def _save(self) -> None:
        # 落盘前逐行清洗：篡改 extra 字段（api_key 等）不回写。
        cleaned = {}
        for key in list(dict.keys(self._devices))[:10000]:
            record = clean_device_record(
                key, dict.get(self._devices, key))
            if record is not None:
                cleaned[record["id"]] = record
        self._devices = cleaned
        merged = {**_judged_foreign(self._foreign_keys), **cleaned}
        payload = json.dumps(merged, ensure_ascii=False, indent=2, sort_keys=True)
        _write_private(self._path, payload)

    def has(self, device_id: Any) -> bool:
        with self._lock:
            return type(device_id) is str and device_id in self._devices

    def add(self, *, name: str, ip: str) -> Dict[str, Any]:
        with self._lock:
            device_id = secrets.token_hex(8)
            while device_id in self._devices:
                device_id = secrets.token_hex(8)
            record = clean_device_record(device_id, {
                "secret": secrets.token_urlsafe(32),
                "name": name if type(name) is str else "手机",
                "ip": ip if type(ip) is str else "",
                "paired_at": time.time(), "last_seen_at": time.time(),
                "tokens": [],
            }) or {"id": device_id, "secret": secrets.token_urlsafe(32),
                  "name": "手机", "ip": "", "paired_at": time.time(),
                  "last_seen_at": time.time(), "tokens": [],
                  "session": None}
            self._devices[device_id] = record
            # 设备表封顶：超限淘汰最久未见（load 侧已有 10000 上限，
            # add 此前无界，文件与每次 _save 体积无界增长）。
            while len(self._devices) > 10000:
                oldest = min(
                    self._devices.values(),
                    key=lambda item: judged_epoch(
                        dict.get(item, "last_seen_at")) or 0.0
                    if type(item) is dict else 0.0)
                self._devices.pop(dict.get(oldest, "id"), None)
            self._save()
            return dict(record)

    def identify(self, device_id: Any, secret: Any) -> Optional[Dict[str, Any]]:
        with self._lock:
            if type(device_id) is not str:
                return None
            record = clean_device_record(
                device_id, self._devices.get(device_id))
            if record is None or not secret_equal(secret, record["secret"]):
                return None
            return record

    def touch(self, device_id: str, ip: str) -> None:
        with self._lock:
            record = self._devices.get(device_id) \
                if type(device_id) is str else None
            if type(record) is not dict:
                return
            if type(ip) is not str or len(ip) > 100:
                ip = ""
            now = time.time()
            moved = bool(ip) and ip != dict.get(record, "ip")
            # 一次页面加载会打十几个请求；每 15 秒落一次盘足够"最近连接时间"用，
            # 也避免高频 os.replace 与杀毒/索引器抢文件。
            last = judged_epoch(dict.get(record, "last_seen_at")) or 0.0
            if not moved and now - last < 15:
                return
            record["last_seen_at"] = now
            if ip:
                record["ip"] = ip
            self._save()

    def remember_token(self, device_id: Any, token: Any) -> None:
        cleaned = clean_token(token)
        if cleaned is None or type(device_id) is not str:
            return
        with self._lock:
            record = self._devices.get(device_id)
            if type(record) is not dict:
                return
            raw_tokens = dict.get(record, "tokens")
            tokens = [item for item in list(raw_tokens)[:1000]
                      if clean_token(item)] \
                if type(raw_tokens) in (list, tuple) else []
            if cleaned in tokens:
                tokens.remove(cleaned)
            tokens.append(cleaned)
            record["tokens"] = tokens[-10:]
            self._save()

    def remember_session(self, device_id: Any, session: Any) -> None:
        """记住这台设备换到的会话（令牌 + 展示字段），避免每次加载都换一次。"""
        cleaned = clean_session(session)
        if cleaned is None or type(device_id) is not str:
            return
        with self._lock:
            record = self._devices.get(device_id)
            if type(record) is not dict:
                return
            record["session"] = cleaned
            token = cleaned["access_token"]
            raw_tokens = dict.get(record, "tokens")
            tokens = [item for item in list(raw_tokens)[:1000]
                      if clean_token(item)] \
                if type(raw_tokens) in (list, tuple) else []
            if token in tokens:
                tokens.remove(token)
            tokens.append(token)
            record["tokens"] = tokens[-10:]
            self._save()

    def session(self, device_id: Any) -> Optional[Dict[str, Any]]:
        with self._lock:
            if type(device_id) is not str:
                return None
            record = self._devices.get(device_id)
            if type(record) is not dict:
                return None
            return clean_session(dict.get(record, "session"))

    def list(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = []
            for key in list(dict.keys(self._devices))[:10000]:
                raw = dict.get(self._devices, key)
                record = clean_device_record(key, raw)
                if record is None:
                    continue
                items.append(
                    {
                        "id": record.get("id"),
                        "name": record.get("name"),
                        "ip": record.get("ip"),
                        "paired_at": record.get("paired_at"),
                        "last_seen_at": record.get("last_seen_at"),
                        "tokens": len(record["tokens"]),
                    }
                )
            return sorted(items, key=lambda item: item["last_seen_at"], reverse=True)

    def pop(self, device_id: Any) -> Optional[Dict[str, Any]]:
        with self._lock:
            if type(device_id) is not str:
                return None
            record = self._devices.pop(device_id, None)
            if record is not None:
                self._save()
            return clean_device_record(device_id, record) if record else None

    def clear(self) -> List[Dict[str, Any]]:
        with self._lock:
            records = [cleaned for key, item in self._devices.items()
                       if (cleaned := clean_device_record(key, item))]
            self._devices = {}
            self._save()
            return records


def _judged_guard_maps(failures: Any, blocked: Any):
    """限流表篡改判定：exact dict/deque/epoch，垃圾行丢弃不崩。

    篡改成字符串/巨 epoch 此前 register_failure 直接崩、限流失效
    （lan-check-b）。"""
    # 封顶 1000 键：此前无界且每调用全表重建，3000 个来源 IP
    # 即二次方挂死限流面本身（relay-check-c）。未来时刻不采信
    # （锁定 retry 此前可达 1e9 秒），过期失败行一并剪掉。
    now = time.time()
    clean_failures: Dict[str, deque] = {}
    if type(failures) is dict:
        for key in list(dict.keys(failures))[:1000]:
            value = dict.get(failures, key)
            if type(key) is str and len(key) <= 256 \
                    and type(value) is deque:
                recent = deque(
                    item for item in list(value)[-100:]
                    if (epoch := judged_epoch(item)) is not None
                    and now - PAIR_FAIL_WINDOW_SECONDS <= epoch <= now)
                if recent:
                    clean_failures[key] = recent
    clean_blocked: Dict[str, float] = {}
    if type(blocked) is dict:
        for key in list(dict.keys(blocked))[:1000]:
            until = judged_epoch(dict.get(blocked, key))
            if type(key) is str and len(key) <= 256 \
                    and until is not None and until > now:
                # 未来巨值钳到冷却上限，不丢弃放行、retry 不巨。
                clean_blocked[key] = min(
                    until, now + FAIL_COOLDOWN_SECONDS + 60)
    return clean_failures, clean_blocked



class LoginGuard:
    """按 设备 + 来源 IP 的登录失败计数与冷却（与网关的按账号限流并存）。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._failures: Dict[str, deque] = {}
        self._blocked_until: Dict[str, float] = {}

    @staticmethod
    def _key(device_id: Any, ip: Any) -> str:
        device = device_id[:128] if type(device_id) is str else "?"
        addr = ip[:100] if type(ip) is str else "?"
        return f"{device}|{addr}"

    def _prune(self, now: float) -> None:
        self._failures, self._blocked_until = _judged_guard_maps(
            self._failures, self._blocked_until)
        for key in [k for k, v in self._blocked_until.items() if v <= now]:
            self._blocked_until.pop(key, None)
        for key in [k for k, v in self._failures.items() if not v]:
            self._failures.pop(key, None)

    def blocked_for(self, device_id: str, ip: str) -> int:
        key = self._key(device_id, ip)
        with self._lock:
            self._failures, self._blocked_until = _judged_guard_maps(
                self._failures, self._blocked_until)
            until = judged_epoch(self._blocked_until.get(key)) or 0.0
            if until <= time.time():
                self._blocked_until.pop(key, None)
                return 0
            return int(until - time.time()) + 1

    def register_failure(self, device_id: str, ip: str) -> None:
        key = self._key(device_id, ip)
        now = time.time()
        with self._lock:
            self._prune(now)
            if key not in self._failures and len(self._failures) >= 1000:
                return  # 表满不新增键（全局计数面另行 fail-closed）
            recent = self._failures.setdefault(key, deque())
            while recent and (judged_epoch(recent[0]) is None
                              or now - recent[0] > FAIL_WINDOW_SECONDS):
                recent.popleft()
            recent.append(now)
            if len(recent) >= FAIL_MAX:
                self._blocked_until[key] = now + FAIL_COOLDOWN_SECONDS
                recent.clear()

    def clear(self, device_id: str, ip: str) -> None:
        key = self._key(device_id, ip)
        with self._lock:
            self._failures, self._blocked_until = _judged_guard_maps(
                self._failures, self._blocked_until)
            self._failures.pop(key, None)
            self._blocked_until.pop(key, None)


class PairGuard:
    """配对码失败锁定：同一 Wi-Fi 里有人暴力猜码时，把窗口和次数都收紧。

    6 位码只有一百万种，5 分钟内放开猜等于给同一网段的人一台没有锁的保险柜。
    这里做两件事：

    * 按来源 IP 计数：10 分钟内错 5 次 → 该 IP 锁 15 分钟；
    * 全局计数：当前配对码累计错 20 次 → 直接作废，必须回电脑重新生成。

    成功配对会清空全部计数（那说明码本来就是对的，不应该牵连后来的人）。
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._failures: Dict[str, deque] = {}
        self._locked_until: Dict[str, float] = {}
        self._global_failures = 0

    def blocked_for(self, ip: Any) -> int:
        ip = ip[:100] if type(ip) is str else "?"
        with self._lock:
            self._failures, self._locked_until = _judged_guard_maps(
                self._failures, self._locked_until)
            until = judged_epoch(self._locked_until.get(ip)) or 0.0
            if until <= time.time():
                self._locked_until.pop(ip, None)
                return 0
            return int(until - time.time()) + 1

    def register_failure(self, ip: Any) -> None:
        ip = ip[:100] if type(ip) is str else "?"
        now = time.time()
        with self._lock:
            self._failures, self._locked_until = _judged_guard_maps(
                self._failures, self._locked_until)
            for key in [k for k, v in self._locked_until.items()
                        if v <= now]:
                self._locked_until.pop(key, None)
            if ip in self._failures or len(self._failures) < 1000:
                recent = self._failures.setdefault(ip, deque())
            else:
                recent = deque()  # 表满不新增键，全局计数仍累计
            while recent and (judged_epoch(recent[0]) is None
                              or now - recent[0] > PAIR_FAIL_WINDOW_SECONDS):
                recent.popleft()
            recent.append(now)
            if len(recent) >= PAIR_FAIL_MAX:
                self._locked_until[ip] = now + PAIR_LOCK_SECONDS
                recent.clear()
            # 篡改计数读耗尽（fail-closed），不崩、不清零放行。
            current = judged_count(self._global_failures)
            self._global_failures = (
                PAIR_GLOBAL_FAIL_MAX if current is None else current + 1)

    def global_exhausted(self) -> bool:
        with self._lock:
            current = judged_count(self._global_failures)
            return current is None or current >= PAIR_GLOBAL_FAIL_MAX

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()
            self._locked_until.clear()
            self._global_failures = 0


class RelayState:
    def __init__(
        self,
        *,
        backend_host: str,
        backend_port: int,
        lan_host: str,
        lan_port: int,
        admin_port: int,
        devices: DeviceStore,
        admin_token: str,
    ) -> None:
        # 后端只认 exact 回环（中继共享密钥只发给本机网关）；
        # evil eq 子类冒充回环不算，判定值落存不用原值。
        judged_backend = loopback_backend_or_none(backend_host, backend_port)
        if judged_backend is None:
            raise ValueError("backend_host 只允许回环地址")
        backend_host, backend_port = judged_backend
        lan_port = port_or_none(lan_port, allow_zero=True)
        if lan_port is None:
            raise ValueError("lan_port 不合法")
        admin_port = port_or_none(admin_port, allow_zero=True)
        if admin_port is None:
            raise ValueError("admin_port 不合法")
        if clean_token(admin_token) is None:
            raise ValueError("admin_token 不合法")
        # 监听地址判定归 remote_value：公网/主机名/容器不绑、不进
        # urls；通配只留给 CLI 显式运行，inline 另行收紧。
        judged_host = lan_host_or_none(
            lan_host, allow_wildcard=True, allow_loopback=True)
        if judged_host is None:
            raise ValueError("lan_host 不合法")
        lan_host = judged_host
        self.backend_host = backend_host
        self.backend_port = backend_port
        self.lan_host = lan_host
        self.lan_port = lan_port
        self.admin_port = admin_port
        self.devices = devices
        self.admin_token = admin_token
        self.guard = LoginGuard()
        self.pair_guard = PairGuard()
        # Cookie 校验失败按来源 IP 计数（设备 ID 此时本来就不可信）。
        self.token_guard = LoginGuard()
        # 每台设备当前打开的连接：踢设备 / 关开关时要能立刻把它们掐断，
        # 而不是等浏览器自觉断开。
        self.connections: Dict[str, set] = {}
        self.stopping = False
        # 可重入：rotate_pair_code() 持锁时会再调用 pair_snapshot()，普通 Lock 会自锁死。
        self._lock = threading.RLock()
        # 局域网地址只在启动时探测一次：DNS / 网卡枚举在某些网络下会阻塞十几秒，
        # 放进请求路径会让管理面的 /status 直接超时。
        probed = _lan_ipv4_addresses()
        if lan_host and lan_host not in ("0.0.0.0", "::"):
            # 显式绑定了某个网卡地址：只报这一个地址。其它网卡（WSL/Hyper-V 虚拟
            # 网卡等）根本没在监听，报出去只会让用户扫了打不开。
            self._lan_urls = [lan_host]
        else:
            self._lan_urls = probed
        # 网关撤销名单同步缓存：桌面撤销设备后，中继数秒内 pop 掉该设备，
        # Cookie 随之失效。缓存 3 秒，避免每个手机请求都打网关。
        self._revoked_cache: set = set()
        self._revoked_cache_at = 0.0
        self._revoked_lock = threading.Lock()
        self.pair_code = self._new_code()
        self.pair_expires_at = time.time() + PAIR_TTL_SECONDS
        self.started_at = time.time()
        self._server: Optional[ThreadingHTTPServer] = None

    def _backend(self):
        """使用时再判定后端目标：篡改成局域网主机读 None，
        共享密钥/设备令牌绝不外发（lan-check-b）。"""
        return loopback_backend_or_none(
            getattr(self, "backend_host", None),
            getattr(self, "backend_port", None))

    def _new_code(self) -> str:
        # 不以 0 开头，避免被某些输入法当成空值吞掉。
        first = secrets.choice("123456789")
        rest = "".join(secrets.choice("0123456789") for _ in range(PAIR_CODE_DIGITS - 1))
        return first + rest

    def rotate_pair_code(self) -> Dict[str, Any]:
        with self._lock:
            self.pair_code = self._new_code()
            self.pair_expires_at = time.time() + PAIR_TTL_SECONDS
            snapshot = self.pair_snapshot()
        # 新码新计数：旧码的全局失败不牵连新码（此前手动轮换后仍被判耗尽）。
        self.pair_guard.reset()
        return snapshot

    def _judged_pair_code(self) -> str:
        code = self.pair_code
        if type(code) is str and len(code) == PAIR_CODE_DIGITS \
                and all("0" <= ch <= "9" for ch in code):
            return code
        return ""

    def pair_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            expires = judged_epoch(self.pair_expires_at)
            remaining = 0 if expires is None else max(
                0, int(expires - time.time()))
            return {
                "pair_code": self._judged_pair_code(),
                "pair_expires_in": remaining,
            }

    def consume_code(self, code: Any) -> bool:
        with self._lock:
            expires = judged_epoch(self.pair_expires_at)
            if expires is None or time.time() > expires:
                return False
            supplied = code.strip() if type(code) is str else None
            if not secret_equal(supplied, self._judged_pair_code()):
                return False
            # 一次性：无论后续绑定是否成功，这个码都不再可用。
            self.pair_code = self._new_code()
            self.pair_expires_at = time.time() + PAIR_TTL_SECONDS
            return True

    def lan_urls(self) -> List[str]:
        port = port_or_none(self.lan_port, allow_zero=True)
        if port is None:
            return []
        urls = []
        raw_urls = self._lan_urls if type(
            self._lan_urls) in (list, tuple) else []
        for ip in list(raw_urls)[:64]:
            judged = private_lan_ipv4_or_none(ip)
            if judged and f"http://{judged}:{port}" not in urls:
                urls.append(f"http://{judged}:{port}")
        return urls

    # ---- 活动连接 ---------------------------------------------------------
    def register_connection(self, device_id: str, connection) -> None:
        judged = clean_device_id(device_id)
        if not judged or connection is None:
            return
        with self._lock:
            if type(self.connections) is not dict:
                self.connections = {}
            bucket = dict.get(self.connections, judged)
            if type(bucket) is not set:
                bucket = set()
                self.connections[judged] = bucket
            if len(bucket) < 10000:
                bucket.add(connection)

    def unregister_connection(self, device_id: str, connection) -> None:
        judged = clean_device_id(device_id)
        if not judged or connection is None:
            return
        with self._lock:
            if type(self.connections) is not dict:
                self.connections = {}
                return
            bucket = dict.get(self.connections, judged)
            if type(bucket) is not set:
                self.connections.pop(judged, None)
                return
            bucket.discard(connection)
            if not bucket:
                self.connections.pop(judged, None)

    def close_device_connections(self, device_id: str) -> int:
        """立刻掐断一台手机的现有连接（不等它下次请求才发现被踢）。"""
        judged = clean_device_id(device_id)
        if not judged:
            return 0
        with self._lock:
            if type(self.connections) is not dict:
                self.connections = {}
                return 0
            bucket = self.connections.pop(judged, set())
        return _shutdown_sockets(
            list(bucket)[:10000] if type(bucket) is set else [])

    def close_all_connections(self) -> int:
        with self._lock:
            buckets = [dict.get(self.connections, key)
                       for key in list(dict.keys(self.connections))[:10000]] \
                if type(self.connections) is dict else []
            self.connections = {}
        closed = 0
        for bucket in buckets:
            closed += _shutdown_sockets(
                list(bucket)[:10000]
                if type(bucket) in (list, tuple, set, frozenset) else [])
        return closed

    def online_device_ids(self) -> set:
        """60 秒内有请求，或仍有打开的连接，都算"在线"。"""
        now = time.time()
        online = set()
        for record in self.devices.list():
            last = judged_epoch(record.get("last_seen_at"))
            if last is not None and 0 <= now - last <= 60:
                judged_id = clean_device_id(record.get("id"))
                if judged_id:
                    online.add(judged_id)
        with self._lock:
            keys = list(dict.keys(self.connections))[:10000] \
                if type(self.connections) is dict else []
            for key in keys:
                judged = clean_device_id(key)
                if judged:
                    online.add(judged)
        return online

    def devices_snapshot(self) -> List[Dict[str, Any]]:
        online = self.online_device_ids()
        items = []
        for record in self.devices.list():
            items.append(
                {
                    **record,
                    "online": str(record.get("id")) in online,
                }
            )
        return items

    # ---- 网关设备注册表互通 ---------------------------------------------
    def _gateway_call(self, method: str, path: str, body: Optional[Dict[str, Any]] = None):
        """回环调网关互通端点（relay.secret 身份）；失败返回 None 不抛。"""
        backend = self._backend()
        if backend is None:
            return None
        if type(method) is not str or method not in ("GET", "POST") \
                or type(path) is not str or not path.startswith("/v1/") \
                or len(path) > 2048 or any(
                    ord(ch) < 0x21 or ord(ch) == 0x7f for ch in path):
            return None
        if body is not None and type(body) is not dict:
            return None
        raw = None
        headers = {
            "Host": f"127.0.0.1:{backend[1]}",
            "X-Jarvis-Relay": _relay_secret(),
        }
        if body is not None:
            try:
                raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            except (TypeError, ValueError, RecursionError):
                return None
            if len(raw) > 65536:
                return None
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(raw))
        connection = http.client.HTTPConnection(
            backend[0], backend[1], timeout=2
        )
        try:
            connection.request(method, path, body=raw, headers=headers)
            response = connection.getresponse()
            payload = response.read(1024 * 1024 + 1)
            if len(payload) > 1024 * 1024 or response.status >= 400:
                return None
            if not payload:
                return {}
            ok, parsed = strict_json_loads(payload.decode("utf-8"))
            return parsed if ok else None
        except (OSError, ValueError, UnicodeDecodeError,
                http.client.HTTPException):
            return None
        finally:
            connection.close()

    def sync_gateway_revocations(self) -> set:
        """拉网关撤销名单（3 秒缓存），pop 本地对应设备并掐连接。

        网关不可达时保留旧名单（转发本身也会失败）；桌面撤销后最迟
        下一次缓存过期（≤3 秒）的手机请求即被挡回配对页。
        """
        now = time.time()
        with self._revoked_lock:
            cached_at = judged_epoch(self._revoked_cache_at)
            if cached_at is not None and 0 <= now - cached_at < 3:
                return {judged for item in list(self._revoked_cache)[:10000]
                        if (judged := clean_device_id(item))} \
                    if type(self._revoked_cache) in (set, list, tuple) \
                    else set()
            self._revoked_cache_at = now
        payload = self._gateway_call("GET", "/v1/cross-device/relay-revocations")
        if type(payload) is not dict:
            with self._revoked_lock:
                return {judged for item in list(self._revoked_cache)[:10000]
                        if (judged := clean_device_id(item))} \
                    if type(self._revoked_cache) in (set, list, tuple) \
                    else set()
        revoked = revoked_ids_or_empty(payload)
        with self._revoked_lock:
            self._revoked_cache = revoked
        for device_id in revoked:
            if self.devices.pop(device_id) is not None:
                self.close_device_connections(device_id)
        return revoked

    def register_with_gateway(self, record: Any) -> None:
        """配对成功后向网关注册表登记（尽力而为；换令牌时还会自动登记）。"""
        cleaned = clean_device_record(
            record.get("id") if type(record) is dict else None, record)
        if cleaned is None:
            return
        self._gateway_call(
            "POST",
            "/v1/cross-device/relay-devices",
            {"relay_device_id": cleaned["id"],
             "device_name": cleaned["name"]},
        )

    def notify_gateway_revoked(self, device_id: str) -> None:
        """管理面撤销设备时同步网关注册表（标记 + 吊销已发令牌）。"""
        judged = clean_device_id(device_id)
        if judged:
            self._gateway_call(
                "POST",
                f"/v1/cross-device/relay-devices/{quote(judged, safe='')}/revoke",
                {},
            )

    def status(self) -> Dict[str, Any]:
        snapshot = self.pair_snapshot()
        return {
            **snapshot,
            "lan_urls": self.lan_urls(),
            "pair_urls": [
                f"{base}/__relay/pair?code={snapshot['pair_code']}"
                for base in self.lan_urls()
            ] if snapshot["pair_code"] else [],
            "backend": (
                f"{self._backend()[0]}:{self._backend()[1]}"
                if self._backend() is not None else ""),
            "device_count": len(self.devices.list()),
            "online_count": len(self.online_device_ids()),
            "devices": self.devices_snapshot(),
            "started_at": judged_epoch(self.started_at),
            "lan_host": lan_host_or_none(
                self.lan_host, allow_wildcard=True,
                allow_loopback=True) or "",
            "lan_port": port_or_none(self.lan_port, allow_zero=True),
            "admin_port": port_or_none(self.admin_port, allow_zero=True),
        }


# ---------------------------------------------------------------------------
# 管理面（只绑 127.0.0.1）
# ---------------------------------------------------------------------------


class AdminHandler(BaseHTTPRequestHandler):
    server_version = "JarvisRelayAdmin/1.0"
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, *args) -> None:  # 静默
        pass

    @property
    def relay(self) -> RelayState:
        return self.server.relay  # type: ignore[attr-defined]

    def _authorized(self) -> bool:
        values = self.headers.get_all("authorization") or []
        if type(values) not in (list, tuple) or len(values) != 1:
            return False
        header = values[0] if type(values[0]) is str else ""
        supplied = header[7:].strip() if header.lower().startswith("bearer ") else ""
        return secret_equal(supplied, getattr(self.relay, "admin_token", None))

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        # 管理请求 body 从不消费：带 body 的请求后关连接防脱节。
        length = content_length_or_none(
            self.headers.get_all("content-length"))
        close = length is None or length > 0 or bool(
            self.headers.get_all("transfer-encoding"))
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":  # HEAD 带 body 会让 keep-alive 脱节
            self.wfile.write(body)

    def _handle(self) -> None:
        if not self._authorized():
            self._json(403, {"detail": "需要本机管理令牌"})
            return
        parsed = urlsplit(self.path)
        path = (normalized_path(parsed.path) or "/__invalid__").rstrip("/") or "/"
        method = self.command.upper() if type(self.command) is str else ""

        if path == "/status" and method == "GET":
            self._json(200, self.relay.status())
            return
        if path == "/pair/new" and method == "POST":
            self._json(200, self.relay.rotate_pair_code())
            return
        if path == "/devices" and method == "GET":
            self._json(200, {"devices": self.relay.devices_snapshot()})
            return
        if path == "/devices/revoke-all" and method == "POST":
            records = self.relay.devices.clear()
            for record in records:
                _revoke_tokens(self.relay, record)
                self.relay.notify_gateway_revoked(str(record.get("id") or ""))
            self.relay.close_all_connections()
            self.relay.rotate_pair_code()
            self._json(200, {"revoked": len(records)})
            return
        match = re.fullmatch(
            r"/devices/([A-Za-z0-9][A-Za-z0-9._-]{0,127})/revoke", path)
        if match and method == "POST":
            record = self.relay.devices.pop(match.group(1))
            if record is None:
                self._json(404, {"detail": "设备不存在"})
                return
            _revoke_tokens(self.relay, record)
            self.relay.notify_gateway_revoked(str(record.get("id") or ""))
            self.relay.close_device_connections(str(record.get("id")))
            self._json(200, {"revoked": 1, "id": record.get("id")})
            return
        if path == "/shutdown" and method == "POST":
            self._json(200, {"stopping": True})
            threading.Thread(target=_hard_stop, args=(self.relay,), daemon=True).start()
            return
        self._json(404, {"detail": "未知的管理操作"})

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = \
        do_OPTIONS = do_TRACE = do_CONNECT = _handle


def _shutdown_sockets(sockets) -> int:
    """对一批已建立的连接 socket 做 shutdown：让手机的请求立刻失败。

    只关监听端口不够 —— keep-alive 连接会继续复用，手机看起来"还连着"。
    """
    closed = 0
    if type(sockets) not in (list, tuple, set, frozenset):
        return 0
    for sock in list(sockets)[:10000]:
        try:
            shutdown = getattr(sock, "shutdown", None)
            close = getattr(sock, "close", None)
        except Exception:  # noqa: BLE001 - property 钩子不崩关开关
            continue
        if not callable(shutdown) or not callable(close):
            continue
        try:
            shutdown(socket.SHUT_RDWR)
        except Exception:  # noqa: BLE001
            pass
        try:
            close()
        except Exception:  # noqa: BLE001
            continue
        closed += 1
    return closed


_LOG_LOCK = threading.Lock()


def _log_access(record: Dict[str, Any]) -> None:
    """把一条手机请求写进本机明细日志；写不进去也不能影响请求本身。"""
    bounded = judged_log_record(record)
    try:
        with _LOG_LOCK:
            path = _relay_dir() / ACCESS_LOG_FILE
            if path.is_symlink():
                return  # 符号链接不跟随追加、不覆写界外文件
            try:
                if path.stat().st_size > ACCESS_LOG_MAX_BYTES:
                    backup = path.with_suffix(".jsonl.1")
                    if not backup.is_symlink():
                        os.replace(path, backup)
            except OSError:
                pass
            line = json.dumps(bounded, ensure_ascii=False, separators=(",", ":"))
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND
                         | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
    except OSError:
        pass


def _revoke_tokens(relay: RelayState, record: Any) -> None:
    """在网关侧撤销该设备拿到的每一个令牌；中继删记录后手机立即回登录页。"""
    cleaned = clean_device_record(
        record.get("id") if isinstance(record, dict) else None, record)
    tokens = cleaned["tokens"] if cleaned else []
    session = cleaned.get("session") if cleaned else None
    if session and session["access_token"] not in tokens:
        tokens = [*tokens, session["access_token"]]
    backend = relay._backend() if isinstance(relay, RelayState) else None
    if backend is None:
        return
    for token in tokens:
        connection = None
        try:
            connection = http.client.HTTPConnection(
                backend[0], backend[1], timeout=3
            )
            connection.request(
                "POST",
                "/v1/auth/logout",
                headers={
                    "Host": f"127.0.0.1:{backend[1]}",
                    # 私有头与标准头一样要求 ``Bearer <token>``：网关只认这个格式，
                    # 裸令牌会被当成"没提供令牌"，注销静默失败而令牌仍然可用。
                    "X-Jarvis-Token": f"Bearer {token}",
                },
            )
            connection.getresponse().read(65536)
        except (OSError, ValueError, http.client.HTTPException):
            # 单个令牌撤销失败不阻断其它设备；记录是否清掉由调用方决定。
            pass
        finally:
            if connection is not None:
                connection.close()


# ---------------------------------------------------------------------------
# 局域网面
# ---------------------------------------------------------------------------


_PAIR_PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, interactive-widget=resizes-content" />
<title>连接贾维斯</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; height: 100%; overflow-x: hidden; }}
  body {{
    display: grid; place-items: safe center; padding: 20px;
    padding-bottom: calc(20px + env(safe-area-inset-bottom));
    background: #050912; color: #e8eefc;
    font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  }}
  main {{ width: 100%; max-width: 420px; }}
  h1 {{ font-size: 22px; margin: 0 0 8px; }}
  p {{ color: #93a4c4; margin: 0 0 20px; font-size: 14px; }}
  input {{
    width: 100%; min-height: {touch}px; padding: 12px 14px; font-size: 24px;
    letter-spacing: 8px; text-align: center; border-radius: 12px;
    border: 1px solid #2b3a58; background: #0c1425; color: #e8eefc;
  }}
  button {{
    width: 100%; min-height: {touch}px; margin-top: 16px; border: 0; border-radius: 12px;
    background: #4f7df3; color: #fff; font-size: 16px; font-weight: 600;
  }}
  .hint {{ margin-top: 14px; font-size: 13px; color: #93a4c4; }}
</style>
</head>
<body>
<main>
  <h1>连接贾维斯</h1>
  <p>在电脑上打开「手机访问」，把这台设备的配对码填进下面。配对码只可用一次。</p>
  <form method="post" action="/__relay/pair">
    <input name="code" inputmode="numeric" autocomplete="one-time-code"
           maxlength="6" pattern="[0-9]{{6}}" placeholder="6 位配对码" value="{code}" required />
    <button type="submit">连接</button>
  </form>
  <div class="hint">{hint}</div>
</main>
</body>
</html>
"""


class QuietHTTPServer(ThreadingHTTPServer):
    """手机断网/被踢时客户端会直接断开（WinError 10053/10054），不该刷一整页堆栈。"""

    daemon_threads = True
    request_queue_size = 64

    def __init__(self, *args, **kwargs) -> None:
        # 线程槽按服务器实例：类级共享时局域网面 64 条慢连接
        # 能占满管理面，关开关/踢设备都进不来（relay-check-c）。
        self._thread_slots = threading.BoundedSemaphore(64)
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address) -> None:
        if not self._thread_slots.acquire(blocking=False):
            try:
                request.close()
            except OSError:
                pass
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._thread_slots.release()
            raise

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._thread_slots.release()

    def handle_error(self, request, client_address) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


class RelayHandler(BaseHTTPRequestHandler):
    server_version = "JarvisRelay/1.0"
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, *args) -> None:  # 静默，避免把配对码写进日志
        pass

    @property
    def relay(self) -> RelayState:
        return self.server.relay  # type: ignore[attr-defined]

    # ---- 小工具 -----------------------------------------------------------
    def _must_close(self) -> bool:
        """请求 body 未消费/形状垃圾时响应后关连接，防 keep-alive 脱节。"""
        if getattr(self, "_body_consumed", False):
            return False
        if self.headers.get_all("transfer-encoding"):
            return True
        length = content_length_or_none(
            self.headers.get_all("content-length"))
        return length is None or length > 0

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        close = self._must_close()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        # 自生成响应可能带会话令牌/配对提示：一律不缓存。
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _html(self, status: int, body: str, extra: Optional[Dict[str, str]] = None) -> None:
        raw = body.encode("utf-8")
        close = self._must_close()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        for key, value in (extra or {}).items():
            if _safe_header(key, value):
                self.send_header(key, value)
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def _pair_page(self, code: str = "", hint: str = "") -> None:
        self._html(
            200,
            _PAIR_PAGE.format(
                touch=MIN_TOUCH_PX,
                code=html.escape(code[:20] if type(code) is str else "",
                                 quote=True),
                hint=html.escape(hint[:500] if type(hint) is str else "")),
        )

    def _client_ip(self) -> str:
        address = self.client_address
        if type(address) in (list, tuple) and address \
                and type(address[0]) is str and len(address[0]) <= 100:
            return address[0]
        return ""

    # ---- 连接跟踪 ---------------------------------------------------------
    def setup(self) -> None:
        super().setup()
        self._device_key = ""
        self._body_consumed = False

    def finish(self) -> None:
        try:
            self.relay.unregister_connection(getattr(self, "_device_key", ""), self.connection)
        finally:
            super().finish()

    def _bind_device(self, device_id: str) -> None:
        """把这条 TCP 连接记到设备名下，踢设备/关开关时能立刻掐断。"""
        if not device_id or device_id == getattr(self, "_device_key", ""):
            return
        previous = getattr(self, "_device_key", "")
        if previous:
            self.relay.unregister_connection(previous, self.connection)
        self._device_key = device_id
        self.relay.register_connection(device_id, self.connection)

    def _cookie_device(self) -> Optional[Dict[str, Any]]:
        _had, device_id, secret = parse_device_cookie(
            self.headers.get_all("cookie") or [], COOKIE_NAME)
        if device_id is None:
            return None
        return self.relay.devices.identify(device_id, secret)

    def _set_device_cookie(self, record: Dict[str, Any]) -> str:
        cleaned = clean_device_record(
            record.get("id") if type(record) is dict else None, record)
        if cleaned is None:
            return f"{COOKIE_NAME}=; Path=/; HttpOnly; Max-Age=0"
        value = f"{cleaned['id']}:{cleaned['secret']}"
        return (
            f"{COOKIE_NAME}={value}; Path=/; HttpOnly; SameSite=Lax; "
            f"Max-Age={60 * 60 * 24 * 365}"
        )

    # ---- 入口 -------------------------------------------------------------
    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_HEAD(self) -> None:
        self._handle()

    def do_OPTIONS(self) -> None:
        self._handle()

    def do_TRACE(self) -> None:
        self._json(405, {"detail": "中继不支持该方法。"})

    def do_CONNECT(self) -> None:
        self._json(405, {"detail": "中继不支持该方法。"})

    def _handle(self) -> None:
        self._body_consumed = False
        if not isinstance(self.path, str) or len(self.path) > 8192:
            self._json(414, {"detail": "请求地址过长。"})
            return
        parsed = urlsplit(self.path)
        path = parsed.path or "/"
        normalized = normalized_path(path)
        if normalized is None:
            self._json(400, {"detail": "请求地址不合法。"})
            return
        # 转发目标只留 path+query：绝对形/fragment 不原样送网关。
        self.path = path + (f"?{parsed.query}" if parsed.query else "")
        if self.headers.get_all("transfer-encoding"):
            self._json(400, {"detail": "中继不支持分块请求体。"})
            return
        if content_length_or_none(
                self.headers.get_all("content-length")) is None:
            self._json(413, {"detail": "请求体过大或长度不合法。"})
            return

        if normalized.startswith("/__relay/"):
            self._relay_route(normalized, parsed.query)
            return

        # 开发接口对局域网一律「不存在」：未配对也不能通过 401/404 的差异探测出它们。
        if _is_blocked_path(path):
            self._json(404, {"detail": "局域网访问不提供开发接口。"})
            return

        ip = self._client_ip()
        # 拿着无效 Cookie 反复试：同一 IP 1 分钟 10 次 → 429（防止在配对页之外爆破设备 secret）。
        had_cookie = parse_device_cookie(
            self.headers.get_all("cookie") or [], COOKIE_NAME)[0]
        device = self._cookie_device()
        if device is None and had_cookie:
            blocked = self.relay.token_guard.blocked_for("cookie", ip)
            if blocked:
                self._json(
                    429,
                    {"detail": "设备校验失败次数过多，请稍后再试。", "retry_after": blocked},
                )
                return
            self.relay.token_guard.register_failure("cookie", ip)

        # 手机端不做账号管理：密码登录、设备换令牌、恢复码、账号增删与「手机访问」本身
        # 都只能在电脑上完成。中继先拦一层，网关侧还有来源校验兜底。
        if self._blocked_for_lan(path):
            self._json(
                403,
                {
                    "detail": (
                        "手机端不支持这项操作：管理员密码、恢复码与账号管理只在电脑上可用。"
                        "手机通过配对码获得自己的设备令牌，不需要也不会输入密码。"
                    )
                },
            )
            return

        if device is not None:
            # 桌面刚撤销了这台设备：同步名单 pop 掉它，Cookie 立即失效。
            revoked = self.relay.sync_gateway_revocations()
            if str(device.get("id") or "") in revoked or not self.relay.devices.has(
                str(device.get("id") or "")
            ):
                device = None
                had_cookie = True

        if device is None:
            if self.command in ("GET", "HEAD") and normalized in ("/", "/index.html"):
                # 带着已失效的设备 Cookie 回来，多半是电脑端刚把它踢了。
                hint = (
                    "这台设备已经被电脑端移除，请让电脑重新生成配对码后再配对。"
                    if had_cookie
                    else "配对后才会进入登录页。"
                )
                self._pair_page(hint=hint)
                return
            self._json(401, {"detail": "设备未配对：请先在电脑端生成配对码，并在手机上完成配对。"})
            return

        self.relay.devices.touch(str(device["id"]), ip)
        self._bind_device(str(device["id"]))
        # 校验通过就清掉失败计数，避免正常用户在弱网下被自己之前的重试拖累。
        self.relay.token_guard.clear("cookie", ip)

        if self.command in ("POST", "PUT", "PATCH", "DELETE") and not self._origin_is_own():
            self._json(403, {"detail": "跨站写请求被中继拒绝：来源与当前地址不同。"})
            return

        if normalized == "/v1/health" and self.command in ("GET", "HEAD"):
            self._forward_health(device)
            return

        session = self._ensure_session(device)
        if session is None and not self.relay.devices.has(str(device.get("id") or "")):
            self._json(401, {"detail": "这台设备已被电脑端撤销，请重新配对。"})
            return
        if session is None:
            self._json(
                502,
                {
                    "detail": (
                        "本地服务没有给出设备会话：请确认电脑上的贾维斯正在运行，"
                        "并在设置里重新开启手机访问。"
                    )
                },
            )
            return

        _log_access(
            {
                "ts": time.time(),
                "device_id": device.get("id"),
                "device": device.get("name"),
                "ip": ip,
                "method": self.command,
                "path": normalized[:500],
                "ua": (self.headers.get("user-agent") or "")[:200]
                if type(self.headers.get("user-agent")) is str else "",
            }
        )

        if self.command in ("GET", "HEAD") and normalized in ("/", "/index.html"):
            self._forward_index(device, session)
            return

        self._forward(device, session)

    def _blocked_for_lan(self, path: str) -> bool:
        # 规范路径段边界判定：编码/双斜杠/点段形同封锁，子串形不误伤。
        for prefix in ("/v1/auth/login", "/v1/auth/device",
                       "/v1/auth/recovery", "/v1/accounts",
                       "/v1/lan-access"):
            if path_at_or_under(path, prefix):
                return True
        return False

    # ---- 配对 -------------------------------------------------------------
    def _relay_route(self, path: str, query: str) -> None:
        if path == "/__relay/session":
            self._relay_session()
            return
        if path != "/__relay/pair":
            self._json(404, {"detail": "未知的中继入口"})
            return
        code = ""
        if self.command == "GET":
            values = parse_qs(query).get("code") or [""]
            # 重复 code 不先胜：歧义按失败计（relay-check-c）。
            code = values[0] if len(values) == 1 else None
        elif self.command == "POST":
            if not self._origin_is_own():
                self._json(403, {"detail": "跨站配对请求被中继拒绝。"})
                return
            code = self._read_form_code()
        else:
            self._json(405, {"detail": "配对只接受 GET / POST"})
            return

        ip = self._client_ip()
        blocked = self.relay.pair_guard.blocked_for(ip)
        if blocked:
            self._pair_page(
                hint=f"配对失败次数过多，请 {max(1, blocked // 60)} 分钟后再试；或在电脑上重新生成配对码。"
            )
            return

        if code is None:
            self.relay.pair_guard.register_failure(ip)
            self._pair_page(hint="配对码无效或已过期。请在电脑端重新生成。")
            return
        if not code:
            self._pair_page()
            return

        # 全局失败次数达到上限：这个码已经不能再用，直接换一个新的并提示回电脑查看。
        if self.relay.pair_guard.global_exhausted():
            self.relay.rotate_pair_code()
            self.relay.pair_guard.reset()
            self._pair_page(hint="配对失败次数过多，当前配对码已作废。请在电脑上重新生成。")
            return

        if not self.relay.consume_code(code):
            self.relay.pair_guard.register_failure(ip)
            self._pair_page(hint="配对码无效或已过期。请在电脑端重新生成。")
            return

        self.relay.pair_guard.reset()
        record = self.relay.devices.add(
            name=_device_name(self.headers.get("user-agent", "")),
            ip=ip,
        )
        self.relay.register_with_gateway(record)
        cookie = self._set_device_cookie(record)
        close = self._must_close()
        self.send_response(303)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Location", "/")
        self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", "0")
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()

    def _relay_session(self) -> None:
        """已配对设备换一份浏览器可用的会话（bootstrap 之外的人工排查入口）。"""
        if self.command not in ("GET", "HEAD"):
            self._json(405, {"detail": "会话入口只接受 GET。"})
            return
        device = self._cookie_device()
        if device is not None:
            revoked = self.relay.sync_gateway_revocations()
            if str(device.get("id") or "") in revoked:
                device = None
        if device is None:
            self._json(401, {"detail": "设备未配对。"})
            return
        session = self._ensure_session(device)
        if session is None:
            self._json(502, {"detail": "本地服务没有给出设备会话。"})
            return
        self._json(200, _session_payload(session))

    def _read_form_code(self) -> Optional[str]:
        length = content_length_or_none(
            self.headers.get_all("content-length"))
        if length is None or length <= 0 or length > MAX_FORM_BYTES:
            # 未消费 body：响应后关连接（_must_close），不脱节。
            self.close_connection = True
            return ""
        raw = self.rfile.read(length).decode("utf-8", "replace")
        self._body_consumed = True
        values = parse_qs(raw)
        codes = values.get("code") or [""]
        if len(codes) != 1:
            return None  # 重复 code 歧义，调用方按失败计
        code = codes[0]
        return code.strip()[:64] if isinstance(code, str) else ""

    # ---- 转发 -------------------------------------------------------------
    def _upstream_headers(
        self,
        session: Optional[Dict[str, Any]] = None,
        device: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        headers: Dict[str, str] = {}
        seen = set()
        conn_tokens = connection_tokens(
            self.headers.get_all("connection") or [])
        for name in list(self.headers.keys())[:1000]:
            if len(headers) >= MAX_HEADER_COUNT:
                break
            lowered = name.lower() if type(name) is str else ""
            if lowered in seen or strip_upstream_header(name, conn_tokens):
                continue
            value = self.headers[name]
            if not _safe_header(name, value):
                continue
            seen.add(lowered)
            headers[name] = value
        backend = self.relay._backend()
        port = backend[1] if backend is not None else 0
        # 关键：让网关看到「本机回环来源」。Origin 已在入口校验后剥掉；
        # 跨站写已经在 _origin_is_own 处拒绝，这一层就是新的信任边界。
        # 手机自带身份/鉴权/转发头已全剥（大小写变体同剥），下面只写真值。
        headers["Host"] = f"127.0.0.1:{port}"
        cleaned_session = clean_session(session) if session else None
        if cleaned_session is not None:
            token = cleaned_session["access_token"]
            # 手机只持有设备 Cookie，业务令牌由中继代持。
            headers["X-Jarvis-Token"] = f"Bearer {token}"
            headers["Authorization"] = f"Bearer {token}"
        device_id = clean_device_id(
            device.get("id") if type(device) is dict else None)
        if device_id is not None:
            headers["X-Jarvis-Channel"] = "lan"
            headers["X-Jarvis-Device"] = device_id
            headers["X-Jarvis-Client-IP"] = self._client_ip()
        # 共享密钥：网关只在「回环 + 密钥匹配」时采信上面的来源头。
        headers["X-Jarvis-Relay"] = _relay_secret()
        return headers

    # ---- 设备会话 ---------------------------------------------------------
    def _ensure_session(self, device: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """取这台设备当前可用的网关令牌；没有就向回环网关换一张。

        手机上不会出现密码输入框：换令牌靠的是「设备 ID + 中继共享密钥」，
        两者都只在本机流转（Cookie 里的 secret 由中继校验，共享密钥手机没有）。
        """
        device_id = device.get("id") if isinstance(device, dict) else None
        cached = self.relay.devices.session(device_id)
        if session_fresh(cached):
            return clean_session(cached)
        payload = clean_session(self._mint_session(device))
        if payload is None:
            return None
        self.relay.devices.remember_session(device_id, payload)
        return payload

    def _mint_session(self, device: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        cleaned = clean_device_record(
            device.get("id") if isinstance(device, dict) else None, device)
        if cleaned is None:
            return None
        body = json.dumps(
            {"device_id": cleaned["id"], "device_name": cleaned["name"]},
            ensure_ascii=False,
        ).encode("utf-8")
        connection = self._connect()
        try:
            connection.request(
                "POST",
                "/v1/auth/device",
                body=body,
                headers={
                    "Host": "127.0.0.1:%d" % (
                        self.relay._backend()[1]
                        if self.relay._backend() else 0),
                    "Content-Type": "application/json",
                    "Content-Length": str(len(body)),
                    "X-Jarvis-Relay": _relay_secret(),
                },
            )
            response = connection.getresponse()
            raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                return None
        except (OSError, ValueError, http.client.HTTPException):
            return None
        finally:
            connection.close()
        try:
            ok, payload = judged_json_loads(raw.decode("utf-8"))
            if not ok:
                payload = None
        except UnicodeDecodeError:
            payload = None
        if response.status != 200:
            # 网关注册表已撤销这台设备：本地设备表同步 pop，Cookie 失效，
            # 不再拿着旧 Cookie 反复换令牌。
            # 网关结构化错误体把 code 摊平到顶层（detail 是文案字符串）；
            # 兼容 detail 为 dict 的形状。
            code = ""
            if type(payload) is dict:
                raw_code = dict.get(payload, "code")
                code = raw_code if type(raw_code) is str else ""
                detail = dict.get(payload, "detail")
                if not code and type(detail) is dict:
                    raw_code = dict.get(detail, "code")
                    code = raw_code if type(raw_code) is str else ""
            if code == "device_revoked":
                device_id = cleaned["id"]
                # 只 pop 不掐连接：当前这条连接还要回 401，掐了客户端只看到断开；
                # 其它连接在下一次撤销名单同步时被掐。
                self.relay.devices.pop(device_id)
            return None
        return clean_session(payload)

    def _origin_is_own(self) -> bool:
        """拒绝跨站写：判定归 relay_value（Origin/Referer/Sec-Fetch）。"""
        return _origin_is_own_value(
            self.headers.get_all("origin") or [],
            self.headers.get_all("host") or [],
            self.headers.get_all("sec-fetch-site") or [],
            self.headers.get_all("referer") or [],
            self.headers.get_all("referrer") or [])

    def _read_body(self) -> Optional[bytes]:
        """读请求体：长度垃圾/超限抛 ValueError（调用方回 413 并关连接）。"""
        length = content_length_or_none(
            self.headers.get_all("content-length"))
        if length is None:
            self.close_connection = True
            raise ValueError("content-length 不合法或请求体过大")
        if length == 0:
            self._body_consumed = True
            return None
        body = self.rfile.read(length)
        self._body_consumed = True
        if len(body) != length:
            self.close_connection = True
            raise ValueError("请求体不完整")
        return body

    def _connect(self) -> http.client.HTTPConnection:
        backend = self.relay._backend()
        if backend is None:
            raise OSError("backend target not loopback")
        return http.client.HTTPConnection(backend[0], backend[1], timeout=60)

    def _send_response_headers(self, response, *, skip_length: bool = False,
                               skip_names=()) -> None:
        raw_headers = response.getheaders()
        if type(raw_headers) not in (list, tuple):
            raw_headers = []
        conn_tokens = connection_tokens(
            [v for k, v in list(raw_headers)[:1000]
             if type(k) is str and k.lower() == "connection"])
        seen = set()
        count = 0
        for name, value in list(raw_headers)[:1000]:
            if type(name) is not str or type(value) is not str:
                continue
            if count >= MAX_HEADER_COUNT:
                break
            lowered = name.lower()
            # Set-Cookie 可多条；其余同名只发第一条，防重复头歧义。
            if lowered != "set-cookie" and lowered in seen:
                continue
            if strip_response_header(name, value, conn_tokens, COOKIE_NAME):
                continue
            if skip_length and lowered == "content-length":
                continue
            if lowered in skip_names:
                continue
            if _safe_header(name, value):
                seen.add(lowered)
                count += 1
                self.send_header(name, value)

    def _forward_index(self, device: Dict[str, Any], session: Dict[str, Any]) -> None:
        """首页 HTML 在发出去之前注入会话：手机不再看到登录页，也不需要输密码。

        为什么注入而不是改前端：``App.tsx`` / ``lib/auth.ts`` / ``Login.tsx``
        当前有别人未提交的改动，不能碰。注入点选在第一个 ``<script type="module">``
        之前，保证 ``main.tsx`` 执行时 ``sessionStorage`` 里已经有会话。
        """
        connection = self._connect()
        try:
            connection.request("GET", self.path, headers=self._upstream_headers(session, device))
            response = connection.getresponse()
            raw = response.read(16 * 1024 * 1024 + 1)
            if len(raw) > 16 * 1024 * 1024:
                self._json(502, {"detail": "本地服务首页过大。"})
                return
        except (OSError, ValueError, http.client.HTTPException):
            self._json(502, {"detail": "本地服务没有响应。"})
            return
        finally:
            connection.close()

        status = judged_upstream_status(response.status)
        if status is None:
            self._json(502, {"detail": "本地服务返回了不合法的状态。"})
            return
        raw_type = response.getheader("Content-Type")
        content_type = raw_type.split(";", 1)[0].strip().lower() \
            if type(raw_type) is str else ""
        if status == 200 and content_type in (
                "text/html", "application/xhtml+xml"):
            page = raw.decode("utf-8", "replace")
            raw = self._inject_bootstrap(page, session).encode("utf-8")

        self.send_response(status)
        # 上游 Cache-Control 不与 no-store 双发（令牌页缓存歧义）。
        self._send_response_headers(
            response, skip_length=True, skip_names={"cache-control"})
        # 页面里带着设备令牌：不允许缓存，换设备/踢掉后不能从缓存里恢复。
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        if self._must_close():
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def _inject_bootstrap(self, page: str, session: Dict[str, Any]) -> str:
        payload = json.dumps(_session_payload(session), ensure_ascii=False)
        # 防止账号昵称里出现 "</script>" 把注入脚本提前闭合。
        payload = payload.replace("<", "\\u003c").replace(
            "\u2028", "\\u2028").replace("\u2029", "\\u2029")
        script = (
            "<script>window.__JARVIS_LAN__=true;try{"
            "var s=" + payload + ";"
            "sessionStorage.setItem('jarvis.session.tab',JSON.stringify(s));"
            "sessionStorage.setItem('jarvis.session',JSON.stringify(s));"
            "}catch(e){}</script>"
        )
        lowered = page.lower()
        index = lowered.find('<script type="module"')
        if index < 0:
            index = lowered.find("</body>")
        if index < 0:
            return page + script
        return page[:index] + script + page[index:]

    def _forward_health(
            self, device: Optional[Dict[str, Any]] = None) -> None:
        connection = self._connect()
        try:
            connection.request(
                "GET", "/v1/health",
                headers=self._upstream_headers(None, device))
            response = connection.getresponse()
            raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                self._json(502, {"detail": "本地服务的健康探针返回过大。"})
                return
        except (OSError, ValueError, http.client.HTTPException):
            self._json(502, {"detail": "本地服务没有响应。"})
            return
        finally:
            connection.close()

        try:
            ok, payload = judged_json_loads(raw.decode("utf-8"))
            if not ok:
                payload = None
        except UnicodeDecodeError:
            payload = None
        cleaned = clean_health(payload, response.status)
        if cleaned is None:
            self._json(502, {"detail": "本地服务的健康探针返回了无法解析的内容。"})
            return
        # 只留必要字段：版本、AI provider、trace 回显一律不给局域网；
        # 上游非 200 不假报 200，时间戳只认有限数（不发 Infinity）。
        status, minimal = cleaned
        body = json.dumps(minimal, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if self._must_close():
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _forward(self, device: Dict[str, Any], session: Dict[str, Any]) -> None:
        try:
            body = self._read_body()
        except ValueError:
            self._json(413, {"detail": "请求体过大或长度不合法。"})
            return
        headers = self._upstream_headers(session, device)
        if body is not None:
            headers["Content-Length"] = str(len(body))
        connection = self._connect()
        try:
            connection.request(
                self.command, self.path, body=body, headers=headers)
            response = connection.getresponse()
        except (OSError, ValueError, http.client.HTTPException):
            connection.close()
            self._json(502, {"detail": "本地服务没有响应。"})
            return

        status = judged_upstream_status(response.status)
        if status is None:
            connection.close()
            self._json(502, {"detail": "本地服务返回了不合法的状态。"})
            return
        lengths = [v for k, v in list(response.getheaders())[:1000]
                   if type(k) is str and k.lower() == "content-length"]
        length = content_length_or_none(lengths) if lengths else None
        if lengths and length is None:
            connection.close()
            self._json(502, {"detail": "本地服务返回了不合法的长度。"})
            return
        self.send_response(status)
        self._send_response_headers(response, skip_length=True)

        if self.command == "HEAD" or status in (204, 304):
            self.send_header("Content-Length", "0")
            self.end_headers()
            connection.close()
            return

        try:
            if length is not None:
                self.send_header("Content-Length", str(length))
                self.end_headers()
                remaining = length
                while remaining > 0:
                    chunk = response.read(min(4096, remaining))
                    if not chunk:
                        self.close_connection = True
                        break
                    remaining -= len(chunk)
                    self.wfile.write(chunk)
                    self.wfile.flush()
            else:
                # 未知长度（SSE / 流式回复）：分块写回，避免整段缓冲。
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                while True:
                    chunk = response.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(b"%x\r\n" % len(chunk))
                    self.wfile.write(chunk)
                    self.wfile.write(b"\r\n")
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
        except (OSError, http.client.HTTPException):
            self.close_connection = True
        finally:
            connection.close()


def _session_payload(session: Any) -> Dict[str, Any]:
    """网关令牌响应 → 前端 ``parseSession`` 认识的形状（字段名必须完全对上）。"""
    cleaned = clean_session(session) or {}
    return {
        "token": cleaned.get("access_token") or "",
        "principal": cleaned.get("principal"),
        "displayName": cleaned.get("display_name"),
        "scope": cleaned.get("scope"),
        "permissions": cleaned.get("permissions") or [],
        "expiresAt": cleaned.get("expires_at"),
        "client": "mobile",
        "isRoot": cleaned.get("is_root") is True,
        "canRotateRecovery": cleaned.get("can_rotate_recovery"),
    }


class RelayRuntime:
    """进程内运行的中继（网关的「手机访问」开关直接用它）。

    与 CLI 模式的区别只有生命周期：这里没有独立进程，关闭是同步的，
    不需要 ``--parent-pid`` 看门狗，也不会出现"父进程退了、子进程还在监听"。
    """

    def __init__(self, relay: RelayState, lan_server, admin_server) -> None:
        self.relay = relay
        self._lan = lan_server
        self._admin = admin_server
        self._threads: List[threading.Thread] = []
        self._stopped = False

    # 网关侧只依赖这三个只读入口，不直接摸 relay 内部字段。
    @property
    def lan_host(self) -> str:
        return self.relay.lan_host

    @property
    def lan_port(self) -> int:
        return self.relay.lan_port

    def status(self) -> Dict[str, Any]:
        return self.relay.status()

    def start(self) -> None:
        for name, server in (("relay-lan", self._lan), ("relay-admin", self._admin)):
            thread = threading.Thread(
                target=server.serve_forever,
                kwargs={"poll_interval": 0.25},
                name=name,
                daemon=True,
            )
            thread.start()
            self._threads.append(thread)

    def stop(self) -> int:
        """同步关闭：先掐断已建立的连接，再关监听端口。返回断开的连接数。"""
        if self._stopped:
            return 0
        self._stopped = True
        self.relay.stopping = True
        closed = self.relay.close_all_connections()
        for server in (self._lan, self._admin):
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        for thread in self._threads:
            thread.join(timeout=2)
        return closed


def start_inline(
    *,
    backend_host: str = "127.0.0.1",
    backend_port: int = 8080,
    lan_host: str,
    lan_port: int,
) -> RelayRuntime:
    """绑定 ``lan_host:lan_port`` 并返回运行句柄；端口占用会抛 ``OSError``。

    只绑一个显式网卡地址（不是 ``0.0.0.0``）：换 Wi-Fi / 断网时这个地址会消失，
    连接自然进不来，不会顺带监听新网络的地址。
    """
    # 网关开关只绑一个私有/CGNAT 地址：通配/回环/公网/主机名
    # 一律拒绝，判定在落盘/绑定之前（lan-check）。
    judged_host = lan_host_or_none(lan_host)
    if judged_host is None:
        raise ValueError("lan_host 只允许局域网私有地址")
    judged_port = port_or_none(lan_port)
    if judged_port is None:
        raise ValueError("lan_port 不合法")
    devices = DeviceStore(_relay_dir() / DEVICE_FILE)
    relay = RelayState(
        backend_host=backend_host,
        backend_port=backend_port,
        lan_host=judged_host,
        lan_port=judged_port,
        admin_port=0,
        devices=devices,
        admin_token="",
    )
    lan_server = QuietHTTPServer((judged_host, judged_port), RelayHandler)
    lan_server.relay = relay  # type: ignore[attr-defined]
    # 管理面仍然起在回环的随机端口：CLI/排查脚本可以复用，手机碰不到。
    admin_server = QuietHTTPServer(("127.0.0.1", 0), AdminHandler)
    admin_server.relay = relay  # type: ignore[attr-defined]
    relay.admin_port = int(admin_server.server_address[1])
    relay._server = lan_server
    runtime = RelayRuntime(relay, lan_server, admin_server)
    runtime.start()
    _write_state(relay)
    return runtime


def _hard_stop(relay: RelayState) -> None:
    """关掉开关立刻断开所有手机连接。"""
    server = relay._server
    relay.close_all_connections()
    if server is not None:
        try:
            server.shutdown()
            server.server_close()
        except OSError:
            pass
    # 已有 keep-alive 连接由进程退出兜底断开，不留给手机继续复用。
    time.sleep(0.2)
    os._exit(0)


def _write_state(relay: RelayState) -> None:
    backend = relay._backend()
    payload = {
        "admin_port": port_or_none(relay.admin_port, allow_zero=True),
        "lan_port": port_or_none(relay.lan_port, allow_zero=True),
        "backend": f"{backend[0]}:{backend[1]}" if backend else "",
        "pid": os.getpid(),
        "started_at": judged_epoch(relay.started_at),
        "lan_urls": relay.lan_urls(),
    }
    _write_private(_relay_dir() / STATE_FILE, json.dumps(payload, ensure_ascii=False, indent=2))


def _serve(relay: RelayState, lan_host: str, lan_port: int, admin_port: int) -> int:
    # 绑定判定值不用原参：空格/篡改形不原样进 bind。
    lan_host = lan_host_or_none(
        relay.lan_host, allow_wildcard=True, allow_loopback=True) or ""
    lan_port = port_or_none(relay.lan_port, allow_zero=True) or 0
    admin_port = port_or_none(relay.admin_port, allow_zero=True) or 0
    lan_server = QuietHTTPServer((lan_host, lan_port), RelayHandler)
    lan_server.relay = relay  # type: ignore[attr-defined]

    admin_server = QuietHTTPServer(("127.0.0.1", admin_port), AdminHandler)
    admin_server.relay = relay  # type: ignore[attr-defined]

    relay._server = lan_server

    def _admin_forever() -> None:
        # 管理面死掉会让 start/stop/kick 全部失灵，而且没有任何提示；
        # 这里兜住异常并记录，线程意外退出时能立刻从日志看出来。
        while True:
            try:
                admin_server.serve_forever(poll_interval=0.5)
                return
            except Exception:  # pragma: no cover - 仅防御
                traceback.print_exc()
                time.sleep(0.3)

    threading.Thread(target=_admin_forever, name="relay-admin", daemon=True).start()

    def stop(*_args) -> None:
        threading.Thread(target=_hard_stop, args=(relay,), daemon=True).start()

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    print("[relay] 局域网中继已开启", flush=True)
    for base in relay.lan_urls() or ["（未探测到局域网地址）"]:
        print(f"[relay]   手机打开：{base}", flush=True)
    snapshot = relay.pair_snapshot()
    print(f"[relay]   配对码：{snapshot['pair_code']}（{PAIR_TTL_SECONDS // 60} 分钟内一次有效）", flush=True)
    for url in relay.status().get("pair_urls") or []:
        print(f"[relay]   一步配对：{url}", flush=True)
    backend = relay._backend()
    print(f"[relay]   转发到：http://{backend[0]}:{backend[1]}"
          if backend else "[relay]   转发到：（后端目标不合法）", flush=True)
    print(f"[relay]   管理面：http://127.0.0.1:{admin_port}", flush=True)

    try:
        lan_server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            lan_server.server_close()
            admin_server.shutdown()
        except OSError:
            pass
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="贾维斯局域网手机中继（默认关闭，显式运行才开启）")
    parser.add_argument("--lan-host", default="0.0.0.0", help="局域网监听地址（默认 0.0.0.0）")
    def _port(text: str) -> int:
        value = port_or_none(int(text)) if type(text) is str \
            and text.isascii() and text.isdigit() and len(text) <= 5 else None
        if value is None:
            raise argparse.ArgumentTypeError("端口须为 1..65535")
        return value

    parser.add_argument("--lan-port", type=_port, default=8090, help="局域网监听端口（默认 8090）")
    parser.add_argument(
        "--admin-port", type=_port, default=8091, help="管理面端口（只绑 127.0.0.1，默认 8091）"
    )
    parser.add_argument(
        "--backend-host", default="127.0.0.1", help="回环网关地址（默认 127.0.0.1）"
    )
    parser.add_argument("--backend-port", type=_port, default=8080, help="回环网关端口（默认 8080）")
    args = parser.parse_args(argv)
    if args.backend_host not in ("127.0.0.1", "::1", "localhost"):
        parser.error("--backend-host 只允许回环地址")

    devices = DeviceStore(_relay_dir() / DEVICE_FILE)
    relay = RelayState(
        backend_host=args.backend_host,
        backend_port=args.backend_port,
        lan_host=args.lan_host,
        lan_port=args.lan_port,
        admin_port=args.admin_port,
        devices=devices,
        admin_token=_admin_token(),
    )
    _write_state(relay)
    return _serve(relay, args.lan_host, args.lan_port, args.admin_port)


if __name__ == "__main__":
    raise SystemExit(main())
