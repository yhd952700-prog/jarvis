"""网关侧设备注册表（配对码 + 设备 + 已发令牌索引）的存储层。

为什么与 relay 设备表分家
--------------------------
上一轮网关注册表与 relay（``scripts/ops/lan_relay.py``）共用
``mobile_access/devices.json``，但格式不兼容：网关写
``{pairing_codes: [], devices: []}``，relay 写
``{<relay_id>: {id, secret, tokens, session}}``。relay 每次保存
（配对、touch、记令牌、撤销）只写自己的设备表，会把网关的配对码与
设备整表抹掉；网关保存则保留 relay 的顶层键。结果是两套配对不互通
之外还互相踩文件。

本模块把网关注册表改写 ``mobile_access/gateway_devices.json``，
首次加载时从旧 ``devices.json`` 的 ``pairing_codes`` / ``devices``
键一次性迁移（relay 的设备键原样留在旧文件里，relay 侧保存也已改
为保留未知顶层键，过渡期两边都不抹对方）。

互通口径（撤销真正生效的三条腿，见 cross_device / device_sessions /
lan_relay）：
* 每台设备记录 ``relay_device_id``（relay Cookie 里的 ID）与
  ``token_jtis``（网关为它签发的 access/refresh JTI）；
* 撤销设备时逐个吊销已记 JTI（持久吊销表），已发令牌立即失效；
* relay 同步网关撤销名单后 pop 自己的设备表，Cookie 随之失效；
  ``/v1/auth/device`` 对已撤销 relay 设备拒绝再换令牌（tombstone）；
* 配对码 claim 经 relay 到达时绑定 relay 设备（bind_pairing_claim），
  配对码身份与 relay 身份统一为一条记录，桌面撤销与 relay 管理面
  撤销作用于同一条：都踢 Cookie、都吊销已发令牌、verify 都失败。

明文配对码与 device_secret 永不落盘，只存 sha256 哈希；列表永不回哈希。
"""
from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..common.pairing_value import (
    clean_public_device,
    device_id_or_none,
    device_name_or_default,
    epoch_or_none,
    principal_or_none,
)
from ..common.atomic_value import strict_json_loads
from ..common.device_value import device_now, secret_hash_or_raise
from ..common.remote_value import bounded_text_file_or_none
from ..common.token_value import jti_or_none
from .device_sessions import relay_dir

STORE_FILE = "gateway_devices.json"
LEGACY_STORE_FILE = "devices.json"
MAX_TOKEN_JTIS_PER_DEVICE = 20
MAX_STORE_BYTES = 16 * 1024 * 1024
MAX_DEVICE_ROWS = 10000

_lock = threading.Lock()


def store_path() -> Path:
    return relay_dir() / STORE_FILE


def _legacy_path() -> Path:
    return relay_dir() / LEGACY_STORE_FILE


def hash_value(value: str) -> str:
    if type(value) is not str or len(value) > 4096:
        raise ValueError("hash input must be text")
    try:
        raw = value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("hash input must be text") from None
    return hashlib.sha256(raw).hexdigest()


def _clean_token_jtis(value: Any) -> List[Dict[str, Any]]:
    """Stored token_jtis cleaned fail-closed (token-check-b):
    a bare string / garbage rows never crash record/revoke
    and never str()-ify into repr JTIs."""
    if type(value) is not list:
        return []
    out: List[Dict[str, Any]] = []
    for entry in value[-200:]:
        if type(entry) is not dict:
            continue
        access = jti_or_none(entry.get("access_jti")) or ""
        refresh = jti_or_none(entry.get("refresh_jti")) or ""
        if not access and not refresh:
            continue
        out.append({
            "access_jti": access,
            "refresh_jti": refresh,
            "issued_at": epoch_or_none(entry.get("issued_at")),
        })
    return out[-MAX_TOKEN_JTIS_PER_DEVICE:]


def _empty() -> Dict[str, Any]:
    return {"pairing_codes": [], "devices": []}


def _isolate_corrupt(path: Path) -> None:
    """损坏注册表先隔离保留再空表，绝不静默覆盖证据/设备。"""
    try:
        if path.is_file() and path.stat().st_size:
            path.replace(path.with_name(
                f"{path.name}.corrupt-{int(time.time())}"))
    except OSError:
        pass


def _load_locked() -> Dict[str, Any]:
    path = store_path()
    raw = bounded_text_file_or_none(path, MAX_STORE_BYTES)
    data = None
    if raw is not None:
        ok, parsed = strict_json_loads(raw)
        if ok and type(parsed) is dict:
            # Only the two registry keys survive: extra keys
            # (secret-shaped or not) never ride or re-save.
            data = {
                "pairing_codes": parsed.get("pairing_codes")
                if type(parsed.get("pairing_codes")) is list else [],
                "devices": parsed.get("devices")
                if type(parsed.get("devices")) is list else [],
            }
            return data
        _isolate_corrupt(path)
    elif path.is_symlink() or path.exists():
        # Symlink/oversized/non-regular store: isolate the
        # link/file itself, never follow it outside.
        _isolate_corrupt(path)
    # 一次性迁移：旧版网关注册表与 relay 共用 devices.json，
    # 只取网关自己的两个键，relay 设备键不动。
    legacy = None
    legacy_raw = bounded_text_file_or_none(
        _legacy_path(), MAX_STORE_BYTES)
    if legacy_raw is not None:
        ok, parsed = strict_json_loads(legacy_raw)
        if ok and type(parsed) is dict:
            legacy = parsed
    data = _empty()
    if type(legacy) is dict:
        if type(legacy.get("pairing_codes")) is list:
            data["pairing_codes"] = legacy["pairing_codes"][:MAX_DEVICE_ROWS]
        if type(legacy.get("devices")) is list:
            data["devices"] = [
                d for d in legacy["devices"][:MAX_DEVICE_ROWS]
                if type(d) is dict and device_id_or_none(d.get("device_id"))
            ]
    if data["pairing_codes"] or data["devices"]:
        _save_locked(data)
    return data


def _save_locked(data: Dict[str, Any]) -> None:
    path = store_path()
    from src.common.atomic_write import atomic_write_text

    # temp-check: atomic authority (new file 0600, no symlink follow).
    atomic_write_text(path, json.dumps(data, ensure_ascii=False))


def load() -> Dict[str, Any]:
    with _lock:
        return _load_locked()


def mutate(fn):
    """在锁内读-改-写注册表；fn(data) 的返回值透传，fn 抛异常则不落盘。"""
    with _lock:
        data = _load_locked()
        result = fn(data)
        _save_locked(data)
        return result


def public_device(d: Dict[str, Any]) -> Dict[str, Any]:
    # 形状判定归 pairing_value 唯一权威：存量垃圾行清洗
    # fail-closed，容器名字/主体/时间戳不骑行、不崩列表。
    return clean_public_device(d)


def _device_rows(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = data.get("devices") if type(data) is dict else None
    if type(rows) is not list:
        return []
    return [d for d in rows[:MAX_DEVICE_ROWS]
            if type(d) is dict and device_id_or_none(d.get("device_id"))]


def _row_matches_id(row: Dict[str, Any], judged: str) -> bool:
    """Stored row identity matches on the judged spelling.

    A padded stored id (``" relay-1 "``) judged as a valid
    row yet never matched the bare id, so register/bind
    created a live second row beside a revoked tombstone
    (pairing-check-d).
    """
    return device_id_or_none(row.get("relay_device_id")) == judged \
        or device_id_or_none(row.get("device_id")) == judged


def find_device(data: Dict[str, Any], device_id: str) -> Optional[Dict[str, Any]]:
    judged = device_id_or_none(device_id)
    if judged is None:
        return None
    return next(
        (d for d in _device_rows(data)
         if device_id_or_none(d.get("device_id")) == judged), None
    )


def find_by_relay_id(data: Dict[str, Any], relay_device_id: str) -> Optional[Dict[str, Any]]:
    judged = device_id_or_none(relay_device_id)
    if judged is None:
        return None
    return next(
        (d for d in _device_rows(data) if _row_matches_id(d, judged)),
        None,
    )


def register_relay_device(
    data: Dict[str, Any],
    *,
    relay_device_id: str,
    name: str,
    principal: str,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """relay 配对/换令牌时登记设备；已撤销的 tombstone 不复活。"""
    now = device_now(now)
    judged_relay = device_id_or_none(relay_device_id)
    if judged_relay is None:
        raise ValueError("relay_device_id must be a bounded id")
    relay_device_id = judged_relay
    judged_principal = principal_or_none(principal)
    if judged_principal is None:
        raise ValueError("device principal must be a bounded label")
    principal = judged_principal
    name = device_name_or_default(name)
    if type(data) is not dict:
        raise ValueError("device registry must be a dict")
    if type(data.get("devices")) is not list:
        data["devices"] = []
    matches = [
        d for d in _device_rows(data)
        if _row_matches_id(d, relay_device_id)
    ]
    # A duplicate revoked tombstone anywhere wins: register /
    # token issue must never revive via the first live row.
    existing = next(
        (d for d in matches if d.get("revoked_at")),
        matches[0] if matches else None)
    if existing is not None:
        if not existing.get("revoked_at"):
            existing["last_seen_at"] = now
            if name and not existing.get("name"):
                existing["name"] = name
            # 配对码 claim 先行绑定的记录被 relay 登记/换令牌复用时，
            # 来源升级为双入口同一条（撤销任一入口都作用于这条）。
            if existing.get("secret_hash"):
                existing["source"] = "pairing-code+relay"
            if not existing.get("relay_device_id"):
                existing["relay_device_id"] = relay_device_id
        return existing
    device = {
        "device_id": "dev-" + secrets.token_hex(8),
        "name": name,
        "principal": principal,
        "source": "relay",
        "relay_device_id": relay_device_id,
        # relay 设备没有网关 device_secret（身份靠 relay Cookie），
        # secret_hash 留空，verify 永远不通过这一条。
        "secret_hash": "",
        "created_at": now,
        "last_seen_at": now,
        "revoked_at": None,
        "token_jtis": [],
        "employee_bindings": [],
        "connection_state": "connected",
        "disconnect_reason": None,
        "connection_changed_at": now,
        "disconnect_notified_agent_ids": [],
    }
    data["devices"].append(device)
    return device


def bind_pairing_claim(
    data: Dict[str, Any],
    *,
    relay_device_id: str,
    principal: str,
    name: str,
    secret_hash: str,
    device_principal_value: Optional[str] = None,
    now: Optional[float] = None,
):
    """配对码 claim 绑定 relay 设备：统一为一条记录。

    返回 ``(device, None)`` 或 ``(None, error_code)``，error_code 为
    ``device_revoked`` / ``pairing_principal_mismatch``；出错时不改
    注册表（调用方据此不烧配对码）。

    * 已有同 relay id 记录（同主体、未撤销）：合并进最早一条，保留
      device_id / token_jtis / created_at，写入配对码的 secret_hash；
      同 relay id 的重复记录一并吸收（token_jtis 并入后删除重复行），
      保证一台物理设备在注册表里恰好一条。
    * 无已有记录：新建即带 relay_device_id，后续 relay 登记/换令牌
      按 relay id 复用同一条。此时配对码主体必须等于设备主体
      （device_principal_value，relay 令牌的签发主体），否则统一记录
      会出现「A 的设备记着 B 的令牌」且 B 在列表里看不见它。
    * 已撤销 tombstone 不复活；主体不一致不跨主体合并、不回对方
      设备任何信息（跨主体不可见口径保持）。
    """
    now = device_now(now)
    judged_relay = device_id_or_none(relay_device_id)
    if judged_relay is None:
        raise ValueError("relay_device_id must be a bounded id")
    relay_device_id = judged_relay
    if type(data) is not dict:
        raise ValueError("device registry must be a dict")
    if type(data.get("devices")) is not list:
        data["devices"] = []
    judged_principal = principal_or_none(principal)
    if judged_principal is None:
        raise ValueError("device principal must be a bounded label")
    principal = judged_principal
    name = device_name_or_default(name)
    secret_hash = secret_hash_or_raise(secret_hash)
    matches = [
        d for d in _device_rows(data)
        if _row_matches_id(d, relay_device_id)
    ]
    if any(d.get("revoked_at") for d in matches):
        return None, "device_revoked"
    # Judged principal spelling: a fullwidth stored principal
    # is the same person, not a mismatch (pairing-check-d).
    if any(principal_or_none(d.get("principal")) != principal
           for d in matches):
        return None, "pairing_principal_mismatch"
    if not matches:
        if device_principal_value and principal_or_none(
                device_principal_value) != principal:
            return None, "pairing_principal_mismatch"
        device = {
            "device_id": "dev-" + secrets.token_hex(8),
            "name": name,
            "principal": principal,
            "source": "pairing-code+relay",
            "relay_device_id": relay_device_id,
            "secret_hash": secret_hash,
            "created_at": now,
            "last_seen_at": now,
            "revoked_at": None,
            "token_jtis": [],
            "employee_bindings": [],
            "connection_state": "connected",
            "disconnect_reason": None,
            "connection_changed_at": now,
            "disconnect_notified_agent_ids": [],
        }
        data["devices"].append(device)
        return device, None
    matches.sort(key=lambda d: epoch_or_none(d.get("created_at"))
                 if epoch_or_none(d.get("created_at")) is not None
                 else float("inf"))
    device = matches[0]
    merged_jtis = _clean_token_jtis(device.get("token_jtis"))
    for dup in matches[1:]:
        merged_jtis.extend(_clean_token_jtis(dup.get("token_jtis")))
        if not device.get("secret_hash") and dup.get("secret_hash"):
            device["secret_hash"] = dup["secret_hash"]
        data["devices"].remove(dup)
    device["token_jtis"] = merged_jtis[-MAX_TOKEN_JTIS_PER_DEVICE:]
    device["relay_device_id"] = relay_device_id
    device["secret_hash"] = secret_hash
    device["source"] = "pairing-code+relay"
    if name and not device.get("name"):
        device["name"] = name
    device["last_seen_at"] = now
    return device, None


def record_token_jtis(
    data: Dict[str, Any],
    device: Dict[str, Any],
    *,
    access_jti: str = "",
    refresh_jti: str = "",
    now: Optional[float] = None,
) -> None:
    if not access_jti and not refresh_jti:
        return
    access_jti = jti_or_none(access_jti) or ""
    refresh_jti = jti_or_none(refresh_jti) or ""
    if not access_jti and not refresh_jti:
        return
    now = device_now(now)
    jtis = _clean_token_jtis(device.get("token_jtis"))
    jtis.append(
        {"access_jti": access_jti, "refresh_jti": refresh_jti, "issued_at": now}
    )
    device["token_jtis"] = jtis[-MAX_TOKEN_JTIS_PER_DEVICE:]
    device["last_seen_at"] = now


def revoke_token_jtis(access_jti: str = "", refresh_jti: str = "") -> int:
    """吊销一对刚签发的令牌 JTI（撤销竞态兜底）；失败如实少计。"""
    revoked = 0
    access_jti = jti_or_none(access_jti) or ""
    refresh_jti = jti_or_none(refresh_jti) or ""
    if not access_jti and not refresh_jti:
        return 0
    try:
        from ..security.jwt_handler import get_jwt_handler

        handler = get_jwt_handler()
        if access_jti:
            handler.revoke_token_by_jti(access_jti)
            revoked += 1
        if refresh_jti:
            handler.revoke_refresh_token(refresh_jti)
            revoked += 1
    except Exception:  # noqa: BLE001 - 吊销表异常时如实少计
        pass
    return revoked


def revoke_device_record(device: Dict[str, Any], now: Optional[float] = None) -> int:
    """标记撤销并吊销已记的全部令牌 JTI；返回吊销的 JTI 数。

    吊销走 jwt_handler 的持久吊销表，进程重启后仍生效。吊销失败
    （吊销表不可用）不阻断标记撤销——relay 同步与 auth/device 拒绝
    仍会挡住后续使用，但这里如实少计，不假装吊销成功。
    """
    now = device_now(now)
    if type(device) is not dict:
        return 0
    if not device.get("revoked_at"):
        device["revoked_at"] = now
    revoked = 0
    jtis = _clean_token_jtis(device.get("token_jtis"))
    if jtis:
        for entry in jtis:
            revoked += revoke_token_jtis(
                entry["access_jti"], entry["refresh_jti"])
        device["token_jtis"] = []
    return revoked


def revoked_relay_ids(data: Dict[str, Any]) -> List[str]:
    return sorted(
        {
            judged
            for d in _device_rows(data)
            if d.get("revoked_at")
            for judged in [device_id_or_none(d.get("relay_device_id"))]
            if judged
        }
    )


def relay_store_devices() -> List[Dict[str, Any]]:
    """只读 relay 设备表（旧 devices.json 的 relay 键），永不回 secret/令牌。

    用于设备列表合并「已配对 relay 但还没登记到网关」的存量设备，
    以及撤销时拿到 relay 存的令牌逐个吊销。读不到按空处理。
    Bounded strict read: duplicate keys never swap a device,
    a symlinked/oversized table reads empty, rows/tokens capped.
    """
    raw_text = bounded_text_file_or_none(
        _legacy_path(), MAX_STORE_BYTES)
    if raw_text is None:
        return []
    ok, raw = strict_json_loads(raw_text)
    if not ok or type(raw) is not dict:
        return []
    out = []
    for key, value in list(dict.items(raw))[:MAX_DEVICE_ROWS]:
        if key in ("pairing_codes", "devices"):
            continue
        if type(value) is dict and value.get("secret"):
            relay_id = device_id_or_none(value.get("id")) or \
                device_id_or_none(key)
            if relay_id is None:
                continue
            tokens = value.get("tokens")
            out.append(
                {
                    "relay_device_id": relay_id,
                    "name": device_name_or_default(value.get("name")),
                    "paired_at": epoch_or_none(value.get("paired_at")),
                    "last_seen_at": epoch_or_none(value.get("last_seen_at")),
                    # 裸串 tokens 绝不逐字拆成单字符令牌。
                    "tokens": [
                        t for t in tokens[:100]
                        if type(t) is str and t.strip()
                        and len(t) <= 4096
                    ] if type(tokens) is list else [],
                }
            )
    return out
