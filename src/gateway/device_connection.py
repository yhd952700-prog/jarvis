"""设备断连/恢复的吉祥物状态真实生产者（device-disconnect）。

背景：mascot-producers2 补了模型断连，但设备侧
（``device_registry`` / ``cross_device``）没有员工绑定字段，设备
断连一直无生产者。本模块加法式补齐，不改既有配对/撤销语义：

* 绑定：设备记录新增 ``employee_bindings``（不可变 Agent ID +
  绑定时员工实际 ``space_id`` 快照）。绑/解绑走 cross_device 的
  绑定 API；这里只负责生产者侧的归属校验——发事件前复核员工仍
  存在、未归档、且当前 Space 与绑定快照一致（员工已迁 Space
  的旧绑定不发事件、丢弃计数，不猜新归属）。
* 断连信号（只认真实信号，无定时器冒充）：
  - 撤销：桌面 DELETE / relay 管理面 revoke 成功后调用
    ``note_device_disconnected(reason="revoked")``；
  - 心跳超时：设备没有心跳端点，有效 ``last_seen_at`` 取网关
    注册表与 relay 设备表两处真实 touch 的较新者，内嵌 relay
    仍有打开连接（online_device_ids）视为新鲜。超时评估是
    机会式的，挂在真实请求路径（列设备 / relay 撤销名单同步）
    上执行，不起后台定时器假装探活。
* 恢复信号：claim / verify / relay 登记 / auth 换令牌真实成功
  后调用 ``note_device_connected``。沿用 mascot-producers2 模型
  断连语义：只对「这台设备确曾断连并通知过、且员工当前
  offline」的绑定员工发 ``connection.restored``，绝不把
  working / 锁定态员工打回 idle；已撤销设备的任何信号都不
  恢复（tombstone 不复活）。
* 多设备聚合：员工绑多台设备时，一台断连而另一台仍新鲜在线
  不标 offline；全部断连才发 ``connection.lost``。任一台真实
  恢复即可 restored。
* 无绑定 / 绑定失效：不发事件，丢弃计数（本模块 stats +
  适配层 dropped_unattributed 双可见）。

状态字段（加法，旧记录缺失按 unknown 处理）：
``connection_state`` connected/disconnected/unknown、
``disconnect_reason``、``connection_changed_at``、
``disconnect_notified_agent_ids``（本次断连实际通知过的员工，
恢复时据此对位，不为模型/归档等其他原因的 offline 误发
restored）。
"""
from __future__ import annotations

import logging
import os
import threading
from typing import Any, Dict, List, Optional

from src.common.device_value import audit_text, clean_id_list, online_id_set
from src.common.heartbeat_value import (
    device_timeout_seconds,
    heartbeat_text,
    last_seen_or_none,
    now_or_default,
)

from . import device_registry

logger = logging.getLogger(__name__)

#: 心跳超时阈值（秒）：relay 在线口径是 60 秒内有请求或有打开
#: 连接；吉祥物 offline 不宜因手机熄屏一分钟就翻转，取 300 秒
#: 宽限。可用环境变量调，但不低于 relay 在线口径 60 秒。
# 默认/下限/上限判定归 src.common.heartbeat_value 唯一权威。

_stats_lock = threading.Lock()
_stats: Dict[str, int] = {
    "lost_emitted": 0,
    "restored_emitted": 0,
    "dropped_unbound": 0,
    "dropped_invalid_binding": 0,
    "dropped_revoked_signal": 0,
    "suppressed_other_device_online": 0,
    "blocked_locked": 0,
}


def _bump(key: str, amount: int = 1) -> None:
    with _stats_lock:
        _stats[key] = _stats.get(key, 0) + amount


def get_device_connection_stats() -> Dict[str, int]:
    with _stats_lock:
        return dict(_stats)


def reset_device_connection_stats() -> None:
    with _stats_lock:
        for key in _stats:
            _stats[key] = 0


def heartbeat_timeout_seconds() -> float:
    # 判定归 heartbeat_value：inf/天文 env 不得关掉超时检测。
    return device_timeout_seconds(
        os.environ.get("JARVIS_DEVICE_HEARTBEAT_TIMEOUT_SECONDS"))


def bindings_of(device: Dict[str, Any]) -> List[Dict[str, Any]]:
    """规范化设备上的员工绑定列表（旧记录无字段 -> 空）。"""
    out: List[Dict[str, Any]] = []
    if not isinstance(device, dict):
        return out
    raw_bindings = device.get("employee_bindings")
    if not isinstance(raw_bindings, (list, tuple)):
        return out
    for entry in raw_bindings:
        if not isinstance(entry, dict):
            continue
        # 容器身份绝不 repr 骑行（heartbeat_value 判定）。
        agent_id = heartbeat_text(entry.get("agent_id"))
        if not agent_id or any(b["agent_id"] == agent_id for b in out):
            continue
        out.append({
            "agent_id": agent_id,
            "space_id": heartbeat_text(entry.get("space_id")),
            "bound_at": last_seen_or_none(entry.get("bound_at")),
            "bound_by": heartbeat_text(entry.get("bound_by")),
        })
    return out


def validate_binding(agent_id: str, space_id: str) -> bool:
    """发事件前复核绑定仍成立：员工存在、未归档、Space 未迁。

    jarvis 本体无员工行、无 Space，绑定快照 space_id 须为空。
    查不到员工库一律不成立（不猜归属）。
    """
    if agent_id == "jarvis":
        return not space_id
    try:
        from src.workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot_unscoped(agent_id)
    except Exception:  # noqa: BLE001 - 员工库不可用不猜归属
        logger.warning("device binding lookup failed", exc_info=True)
        return False
    if bot is None or bot.get("archived"):
        return False
    return str(bot.get("space_id") or "") == str(space_id or "")


def _effective_last_seen(device: Dict[str, Any],
                         relay_last_seen: Dict[str, float]) -> Optional[float]:
    candidates = []
    own = last_seen_or_none(device.get("last_seen_at"))
    if own is not None:
        candidates.append(own)
    relay_id = heartbeat_text(device.get("relay_device_id"))
    if relay_id and relay_id in relay_last_seen:
        relay_seen = last_seen_or_none(relay_last_seen[relay_id])
        if relay_seen is not None:
            candidates.append(relay_seen)
    return max(candidates) if candidates else None


def _relay_last_seen_map() -> Dict[str, float]:
    out: Dict[str, float] = {}
    try:
        entries = device_registry.relay_store_devices()
    except Exception:  # noqa: BLE001 - relay 表不可读按无信号处理
        logger.warning("relay last_seen read failed", exc_info=True)
        return out
    if not isinstance(entries, (list, tuple)):
        return out
    for entry in entries:
        # 单条坏行只跳过自己，不拖垮整表信号。
        if not isinstance(entry, dict):
            continue
        relay_id = heartbeat_text(entry.get("relay_device_id"))
        last = last_seen_or_none(entry.get("last_seen_at"))
        if relay_id and last is not None:
            out[relay_id] = last
    return out


def _inline_relay_online_ids() -> set:
    """内嵌 relay 仍有打开连接/60 秒内请求的设备（真实在线信号）。"""
    try:
        from . import lan_access

        runtime = lan_access._state._current()
        if runtime is None:
            return set()
        return online_id_set(runtime.relay.online_device_ids())
    except Exception:  # noqa: BLE001 - 内嵌 relay 不可用按无信号处理
        return set()


def _other_device_online(data: Dict[str, Any], device: Dict[str, Any],
                         agent_id: str, now: float,
                         relay_last_seen: Dict[str, float],
                         online_ids: set) -> bool:
    """该员工是否还有另一台绑定设备新鲜在线（则不标 offline）。"""
    timeout = heartbeat_timeout_seconds()
    rows = data.get("devices") if isinstance(data, dict) else None
    for other in rows if isinstance(rows, list) else []:
        if not isinstance(other, dict) or other is device \
                or other.get("revoked_at"):
            continue
        if not any(b["agent_id"] == agent_id for b in bindings_of(other)):
            continue
        relay_id = heartbeat_text(other.get("relay_device_id"))
        if relay_id and relay_id in online_ids:
            return True
        if str(other.get("connection_state") or "") != "connected":
            continue
        last = _effective_last_seen(other, relay_last_seen)
        if last is not None and now - last <= timeout:
            return True
    return False


def _emit_lost(agent_id: str, device: Dict[str, Any], reason: str) -> bool:
    from src.avatar_state_adapters import notify_connection_lost

    applied = notify_connection_lost(agent_id, payload={
        "source_event": "connection.lost",
        "source": "device",
        "device_id": str(device.get("device_id") or ""),
        "reason": reason,
    })
    if applied:
        _bump("lost_emitted")
    else:
        # 锁定态（awaiting/paused 等）由引擎拦截不覆盖，计数可见。
        _bump("blocked_locked")
    return applied


def _drop_unbound() -> None:
    """无绑定断连/恢复：不发事件，丢弃计数双通道可见。"""
    _bump("dropped_unbound")
    try:
        from src.avatar_state_adapters import notify_connection_lost

        # 空归属走适配层统一丢弃计数（received+dropped_unattributed）。
        notify_connection_lost("")
    except Exception:  # noqa: BLE001 - 计数失败不拖垮设备流程
        logger.warning("unbound drop count failed", exc_info=True)


def _transition_disconnected(device: Dict[str, Any], reason: str,
                             now: float) -> bool:
    """把设备置 disconnected；已是该状态返回 False（不重复通知）。"""
    if str(device.get("connection_state") or "") == "disconnected":
        return False
    device["connection_state"] = "disconnected"
    device["disconnect_reason"] = reason
    device["connection_changed_at"] = now
    device["disconnect_notified_agent_ids"] = []
    return True


def _notify_disconnect(device_snapshot: Dict[str, Any],
                       data_snapshot: Dict[str, Any], reason: str,
                       now: float) -> List[str]:
    """对一次断连跃迁发 connection.lost，返回实际通知的员工 ID。"""
    bindings = bindings_of(device_snapshot)
    if not bindings:
        _drop_unbound()
        return []
    relay_last_seen = _relay_last_seen_map()
    online_ids = _inline_relay_online_ids()
    notified: List[str] = []
    for binding in bindings:
        agent_id = binding["agent_id"]
        if not validate_binding(agent_id, binding["space_id"]):
            _bump("dropped_invalid_binding")
            continue
        if _other_device_online(data_snapshot, device_snapshot, agent_id,
                                now, relay_last_seen, online_ids):
            _bump("suppressed_other_device_online")
            continue
        _emit_lost(agent_id, device_snapshot, reason)
        notified.append(agent_id)
    return notified


def _record_notified(device_id: str, notified: List[str]) -> None:
    if not notified:
        return

    def _record(data):
        device = device_registry.find_device(data, device_id)
        if device is not None and (
                str(device.get("connection_state") or "")
                == "disconnected"):
            device["disconnect_notified_agent_ids"] = list(notified)

    try:
        device_registry.mutate(_record)
    except Exception:  # noqa: BLE001 - 记录失败不拖垮设备流程
        logger.warning("record notified agents failed", exc_info=True)


def note_device_disconnected(device_id: str, *, reason: str,
                             now: Optional[float] = None) -> Dict[str, Any]:
    """真实断连信号（撤销）后的生产者入口。永不抛异常。"""
    now = now_or_default(now)
    reason = audit_text(reason, 128) or "disconnected"
    result: Dict[str, Any] = {"transitioned": False, "notified": []}
    try:
        # 只读预检：已 disconnected 不重复落盘/通知。
        existing = device_registry.load()
        device = device_registry.find_device(existing, device_id) or (
            device_registry.find_by_relay_id(existing, device_id))
        if device is None or str(
                device.get("connection_state") or "") == "disconnected":
            return result
        captured: Dict[str, Any] = {}

        def _mutate(data):
            device = device_registry.find_device(data, device_id) or (
                device_registry.find_by_relay_id(data, device_id))
            if device is None:
                return
            if not _transition_disconnected(device, reason, now):
                return
            captured["device"] = dict(device)
            captured["data"] = {"devices": [dict(d) for d in data["devices"]]}

        device_registry.mutate(_mutate)
        if "device" not in captured:
            return result
        result["transitioned"] = True
        notified = _notify_disconnect(
            captured["device"], captured["data"], reason, now)
        _record_notified(str(captured["device"].get("device_id") or ""),
                         notified)
        result["notified"] = notified
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮撤销流程
        logger.warning("note_device_disconnected failed", exc_info=True)
    return result


def note_device_connected(device_id: str, *, source: str,
                          now: Optional[float] = None) -> Dict[str, Any]:
    """真实恢复信号（claim/verify/登记/换令牌成功）后的生产者入口。

    只在 disconnected -> connected 跃迁时考虑 restored，且只对
    本次断连通知过、当前 offline 的绑定员工发（不踩 working /
    锁定态）。已撤销设备不恢复。永不抛异常。
    """
    now = now_or_default(now)
    source = audit_text(source, 128) or "connected"
    result: Dict[str, Any] = {"transitioned": False, "restored": []}
    try:
        # 只读预检：已 connected 的高频信号（换令牌/verify）不
        # 重复落盘，last_seen 已由信号路径本身更新。
        existing = device_registry.load()
        device = device_registry.find_device(existing, device_id) or (
            device_registry.find_by_relay_id(existing, device_id))
        if device is None:
            return result
        if device.get("revoked_at"):
            _bump("dropped_revoked_signal")
            return result
        if str(device.get("connection_state") or "") == "connected":
            return result
        captured: Dict[str, Any] = {}

        def _mutate(data):
            device = device_registry.find_device(data, device_id) or (
                device_registry.find_by_relay_id(data, device_id))
            if device is None:
                return
            if device.get("revoked_at"):
                captured["revoked"] = True
                return
            previous = str(device.get("connection_state") or "unknown")
            device["last_seen_at"] = now
            if previous == "connected":
                return
            device["connection_state"] = "connected"
            device["disconnect_reason"] = None
            device["connection_changed_at"] = now
            captured["previous"] = previous
            captured["device"] = dict(device)
            captured["notified"] = clean_id_list(
                device.get("disconnect_notified_agent_ids"))
            device["disconnect_notified_agent_ids"] = []

        device_registry.mutate(_mutate)
        if captured.get("revoked"):
            _bump("dropped_revoked_signal")
            return result
        if "device" not in captured:
            return result
        result["transitioned"] = True
        if captured.get("previous") != "disconnected":
            # unknown -> connected 是首次确证在线，此前没发过
            # lost，不补发 restored（员工 offline 若有其他原因，
            # 不冒充设备恢复治愈）。
            return result
        device = captured["device"]
        bindings = {b["agent_id"]: b for b in bindings_of(device)}
        if not bindings:
            _drop_unbound()
            return result
        from src.avatar_state import AvatarState
        from src.avatar_state_adapters import (
            get_avatar_engine,
            notify_connection_restored,
        )

        restored: List[str] = []
        for agent_id in clean_id_list(captured.get("notified")):
            binding = bindings.get(agent_id)
            if binding is None:
                # 断连后已解绑：恢复不再归属该员工。
                _bump("dropped_invalid_binding")
                continue
            if not validate_binding(agent_id, binding["space_id"]):
                _bump("dropped_invalid_binding")
                continue
            snapshot = get_avatar_engine().snapshot(agent_id)
            if (snapshot.state is not AvatarState.OFFLINE
                    and snapshot.base_state is not AvatarState.OFFLINE):
                # working/锁定态不踩（模型断连同语义）。但聚合
                # 锁定态（awaiting 等优先级高于 offline）下员工
                # 作用域可能潜伏 offline：此时发 restored 只清
                # 员工作用域，锁定作用域不受影响，否则审批解除
                # 后会冒出已恢复设备的过期 offline。
                continue
            applied = notify_connection_restored(agent_id, payload={
                "source_event": "connection.restored",
                "source": "device",
                "device_id": str(device.get("device_id") or ""),
                "reason": source,
            })
            if applied:
                _bump("restored_emitted")
                restored.append(agent_id)
            else:
                _bump("blocked_locked")
        result["restored"] = restored
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮设备流程
        logger.warning("note_device_connected failed", exc_info=True)
    return result


def evaluate_heartbeat_timeouts(
        now: Optional[float] = None) -> Dict[str, Any]:
    """机会式心跳超时评估（挂真实请求路径，无后台定时器）。

    有效 last_seen 超阈值、未撤销、非 disconnected 的设备跃迁
    为 disconnected 并按绑定发 connection.lost；内嵌 relay 仍
    在线的设备跳过。无 last_seen 信号的设备不猜、不跃迁。
    永不抛异常。
    """
    now = now_or_default(now)
    result: Dict[str, Any] = {"timed_out": [], "notified": []}
    try:
        relay_last_seen = _relay_last_seen_map()
        online_ids = _inline_relay_online_ids()
        timeout = heartbeat_timeout_seconds()
        # 只读预检：无超时候选不落盘（relay 名单同步是高频路径）。
        snapshot = device_registry.load()
        has_candidate = False
        snap_rows = snapshot.get("devices") \
            if isinstance(snapshot, dict) else None
        for device in snap_rows if isinstance(snap_rows, list) else []:
            if not isinstance(device, dict) or device.get("revoked_at") or str(
                    device.get("connection_state") or "") == "disconnected":
                continue
            relay_id = heartbeat_text(device.get("relay_device_id"))
            if relay_id and relay_id in online_ids:
                continue
            last = _effective_last_seen(device, relay_last_seen)
            if last is not None and now - last > timeout:
                has_candidate = True
                break
        if not has_candidate:
            return result
        captured: List[Dict[str, Any]] = []

        def _mutate(data):
            rows = data.get("devices") if isinstance(data, dict) else None
            for device in rows if isinstance(rows, list) else []:
                if not isinstance(device, dict) or device.get("revoked_at"):
                    continue
                if str(device.get("connection_state") or "") == (
                        "disconnected"):
                    continue
                relay_id = heartbeat_text(device.get("relay_device_id"))
                if relay_id and relay_id in online_ids:
                    continue
                last = _effective_last_seen(device, relay_last_seen)
                if last is None or now - last <= timeout:
                    continue
                if _transition_disconnected(
                        device, "heartbeat_timeout", now):
                    captured.append({
                        "device": dict(device),
                        "data": {"devices": [dict(d)
                                             for d in data["devices"]
                                             if isinstance(d, dict)]},
                    })

        device_registry.mutate(_mutate)
        for item in captured:
            device = item["device"]
            result["timed_out"].append(str(device.get("device_id") or ""))
            notified = _notify_disconnect(
                device, item["data"], "heartbeat_timeout", now)
            _record_notified(str(device.get("device_id") or ""), notified)
            result["notified"].extend(notified)
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮请求路径
        logger.warning("heartbeat timeout evaluation failed",
                       exc_info=True)
    return result
