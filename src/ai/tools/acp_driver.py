"""ACP 外部 agent 驱动托管协议核心子集（开关关，2026-12-26）。

语义适配自 OpenMausBot drivers/acp 设计面（Apache-2.0，enterprise/
禁区未读未用）：一驱动一登记、未知驱动降级 unavailable、approval-
matrix 只作映射、capabilities 自报不信。Jarvis 服务端审批/Space/
预算为唯一裁定，本模块不作第二判定、不绕审批。

开关 JARVIS_ACP_ENABLED 默认关：关时一切派发 fail-closed unavailable。
本批只落协议核心（登记/能力交集/审批映射/JSON-RPC stdio 帧编解码/
session 状态机）；真子进程托管与试点驱动待开关开批，jcode 先登记
为一驱动描述，旧面等价证明后才删。
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, Mapping, Optional

_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
KNOWN_CAPABILITIES = frozenset({
    "prompt", "cancel", "session_load", "fs_read", "fs_write",
    "terminal", "background_work",
})
# 驱动 approval-matrix 动作 -> Jarvis 审批类别（只映射，不裁定）
_APPROVAL_MAP = {
    "fs_write": "file_write", "terminal": "command",
    "network": "network", "prompt": "external_agent_prompt",
}


def acp_enabled(env: Optional[Mapping[str, str]] = None) -> bool:
    return (env or os.environ).get("JARVIS_ACP_ENABLED", "") == "1"


@dataclass(frozen=True)
class DriverDescriptor:
    name: str
    command: tuple
    registered_capabilities: FrozenSet[str]
    approval_actions: FrozenSet[str] = frozenset()


@dataclass
class AcpSession:
    session_id: str
    driver: str
    space_id: str
    state: str = "idle"  # idle|running|background|closed|error
    created_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)
    spent_usd: float = 0.0


class AcpRegistry:
    """唯一外部 agent 驱动登记面。"""

    def __init__(self) -> None:
        self._drivers: Dict[str, DriverDescriptor] = {}
        self._sessions: Dict[str, AcpSession] = {}

    def register(self, d: DriverDescriptor) -> None:
        if not _NAME_RE.match(d.name):
            raise ValueError("bad driver name")
        unknown = d.registered_capabilities - KNOWN_CAPABILITIES
        if unknown:
            raise ValueError(f"unknown capabilities {sorted(unknown)}")
        if d.name in self._drivers:
            raise ValueError("duplicate driver")
        self._drivers[d.name] = d

    def driver_status(self, name: str) -> str:
        return "registered" if name in self._drivers else "unavailable"

    def effective_capabilities(
            self, name: str, self_reported) -> FrozenSet[str]:
        """自报能力与登记白名单取交集，超报截断。"""
        d = self._drivers.get(name)
        if d is None:
            return frozenset()
        return frozenset(self_reported) & d.registered_capabilities \
            & KNOWN_CAPABILITIES

    def approval_category(self, name: str, action: str) -> Optional[str]:
        """映射到 Jarvis 审批类别；未登记动作 fail-closed None（拒）。"""
        d = self._drivers.get(name)
        if d is None or action not in d.approval_actions:
            return None
        return _APPROVAL_MAP.get(action)

    def open_session(self, name: str, session_id: str, space_id: str,
                     env: Optional[Mapping[str, str]] = None
                     ) -> Optional[AcpSession]:
        if not acp_enabled(env) or name not in self._drivers \
                or not space_id or session_id in self._sessions:
            return None
        s = AcpSession(session_id, name, space_id)
        self._sessions[session_id] = s
        return s

    def get_session(self, session_id: str, space_id: str
                    ) -> Optional[AcpSession]:
        s = self._sessions.get(session_id)
        return s if s is not None and s.space_id == space_id else None

    def reap_idle(self, idle_s: float, now: Optional[float] = None) -> list:
        """idle 回收不误杀 running/background。"""
        now = time.time() if now is None else now
        dead = [sid for sid, s in self._sessions.items()
                if s.state == "idle" and now - s.last_activity > idle_s]
        for sid in dead:
            self._sessions[sid].state = "closed"
            del self._sessions[sid]
        return dead

    def charge(self, session_id: str, space_id: str, amount: float,
               cap_usd: float) -> bool:
        """预算超限自动停（关 session），返回是否放行。"""
        s = self.get_session(session_id, space_id)
        if s is None:
            return False
        from src.common.money_amount import finite_nonnegative

        amt = finite_nonnegative(amount)
        cap = finite_nonnegative(cap_usd)
        spent = finite_nonnegative(s.spent_usd)
        if amt is None:
            return False
        # A NaN/Inf cap compares False against everything and
        # would read as unlimited; a poisoned spent total does
        # the same. Both stop the session (fail-closed).
        if cap is None or spent is None:
            s.state = "closed"
            return False
        if spent + amt > cap:
            s.state = "closed"
            return False
        s.spent_usd = spent + amt
        return True


def encode_frame(obj: Mapping[str, Any]) -> bytes:
    """JSON-RPC over stdio：一行一帧，拒内嵌换行注入。"""
    line = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return (line + "\n").encode("utf-8")


def decode_frame(line: bytes) -> Optional[Dict[str, Any]]:
    try:
        obj = json.loads(line.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(obj, dict) or obj.get("jsonrpc") != "2.0":
        return None
    return obj


def builtin_registry() -> AcpRegistry:
    """jcode 收编登记为一驱动（旧执行面等价后删，本批不双写判定）。"""
    r = AcpRegistry()
    r.register(DriverDescriptor(
        name="jcode", command=("jcode",),
        registered_capabilities=frozenset({"prompt", "cancel"}),
        approval_actions=frozenset({"prompt", "fs_write", "terminal"})))
    return r
