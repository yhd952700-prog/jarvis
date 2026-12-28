"""ACP 外部 agent 驱动托管协议核心子集（开关关，2026-12-26）。

语义适配自 OpenMausBot drivers/acp 设计面（Apache-2.0，enterprise/
禁区未读未用）：一驱动一登记、未知驱动降级 unavailable、approval-
matrix 只作映射、capabilities 自报不信。Jarvis 服务端审批/Space/
预算为唯一裁定，本模块不作第二判定、不绕审批。

开关 JARVIS_ACP_ENABLED 默认关：关时一切派发 fail-closed unavailable。
本批只落协议核心（登记/能力交集/审批映射/JSON-RPC stdio 帧编解码/
session 状态机）；真子进程托管与试点驱动待开关开批，jcode 先登记
为一驱动描述，旧面等价证明后才删。

会话身份/形状判定委托 ``src/common/session_value.py`` 唯一权威
（session-check-b续 2026-12-26）：此前 list session_id 撞
unhashable 崩、list space_id 照存、空白/换行 session 照开、
裸字符串 capabilities 逐字拆/崩、裸字符串 command 照登记、
显式空 env 回落 os.environ。
"""
from __future__ import annotations

__all__ = ["MAX_FRAME_BYTES"]  # re-exported protocol cap (test surface)

import os
import re
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, Mapping, Optional

from src.common.money_amount import finite_nonnegative
from src.common.protocol_value import (
    MAX_FRAME_BYTES as MAX_FRAME_BYTES, decode_jsonrpc_frame,
    encode_jsonrpc_frame)
from src.common.session_value import (
    session_command_or_none, session_epoch_or_none,
    session_id_or_none, session_token_set_clean,
    session_token_set_or_none)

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
SESSION_STATES = frozenset(
    {"idle", "running", "background", "closed", "error"})
MAX_SESSIONS = 1000


def _fold(value: Any) -> Optional[str]:
    # Exact str only: evil subclass hooks must not run in
    # identity/state/switch judgement (acp-check 2026-12-28).
    if type(value) is not str or len(value) > 256:
        return None
    return unicodedata.normalize("NFKC", value).strip()


def acp_enabled(env: Optional[Mapping[str, str]] = None) -> bool:
    # An explicitly passed env (even empty) is authoritative;
    # only None reads os.environ.  Garbage reads disabled.
    # Only a plain dict (or os.environ itself) is read: an evil
    # Mapping get hook crashed the switch judgement.
    source = os.environ if env is None else env
    if type(source) is not dict and source is not os.environ:
        return False
    return _fold(source.get("JARVIS_ACP_ENABLED")) == "1"


@dataclass(frozen=True)
class DriverDescriptor:
    name: str
    command: tuple
    registered_capabilities: FrozenSet[str]
    approval_actions: FrozenSet[str] = frozenset()

    def __post_init__(self) -> None:
        name = _fold(self.name)
        if name is None or not _NAME_RE.match(name.lower()):
            raise ValueError("bad driver name")
        object.__setattr__(self, "name", name.lower())
        command = session_command_or_none(self.command)
        if command is None:
            raise ValueError("bad driver command")
        capabilities = session_token_set_or_none(
            self.registered_capabilities, allowed=KNOWN_CAPABILITIES)
        if capabilities is None:
            raise ValueError("unknown capabilities")
        actions = session_token_set_or_none(
            self.approval_actions, allowed=frozenset(_APPROVAL_MAP))
        if actions is None:
            raise ValueError("unknown approval actions")
        object.__setattr__(self, "command", command)
        object.__setattr__(
            self, "registered_capabilities", capabilities)
        object.__setattr__(self, "approval_actions", actions)


@dataclass
class AcpSession:
    session_id: str
    driver: str
    space_id: str
    state: str = "idle"  # idle|running|background|closed|error
    created_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)
    spent_usd: float = 0.0

    def __post_init__(self) -> None:
        session_id = session_id_or_none(self.session_id)
        driver = session_id_or_none(self.driver, 64)
        space_id = session_id_or_none(self.space_id)
        if session_id is None or driver is None or space_id is None:
            raise ValueError("invalid session identity")
        state = _fold(self.state)
        if state is None or state.lower() not in SESSION_STATES:
            raise ValueError("invalid session state")
        self.state = state.lower()
        created = session_epoch_or_none(self.created_at)
        activity = session_epoch_or_none(self.last_activity)
        spent = finite_nonnegative(self.spent_usd)
        if created is None or activity is None or spent is None:
            raise ValueError("invalid session numbers")
        self.session_id = session_id
        self.driver = driver
        self.space_id = space_id
        self.created_at = created
        self.last_activity = activity
        self.spent_usd = spent + 0.0  # -0.0 canonical


class AcpRegistry:
    """唯一外部 agent 驱动登记面。"""

    def __init__(self) -> None:
        self._drivers: Dict[str, DriverDescriptor] = {}
        self._sessions: Dict[str, AcpSession] = {}

    def register(self, d: DriverDescriptor) -> None:
        if not isinstance(d, DriverDescriptor):
            raise ValueError("bad driver descriptor")
        if d.name in self._drivers:
            raise ValueError("duplicate driver")
        self._drivers[d.name] = d

    def _driver(self, name: Any) -> Optional[DriverDescriptor]:
        folded = _fold(name)
        if folded is None:
            return None
        return self._drivers.get(folded.lower())

    def driver_status(self, name: str) -> str:
        return "registered" if self._driver(name) else "unavailable"

    def effective_capabilities(
            self, name: str, self_reported) -> FrozenSet[str]:
        """自报能力与登记白名单取交集，超报截断。"""
        d = self._driver(name)
        if d is None:
            return frozenset()
        return session_token_set_clean(self_reported) \
            & d.registered_capabilities & KNOWN_CAPABILITIES

    def approval_category(self, name: str, action: str) -> Optional[str]:
        """映射到 Jarvis 审批类别；未登记动作 fail-closed None（拒）。"""
        d = self._driver(name)
        token = session_id_or_none(action, 64)
        if d is None or token is None \
                or token.lower() not in d.approval_actions:
            return None
        return _APPROVAL_MAP.get(token.lower())

    def open_session(self, name: str, session_id: str, space_id: str,
                     env: Optional[Mapping[str, str]] = None
                     ) -> Optional[AcpSession]:
        sid = session_id_or_none(session_id)
        space = session_id_or_none(space_id)
        driver = self._driver(name)
        if not acp_enabled(env) or driver is None \
                or sid is None or space is None \
                or sid in self._sessions:
            return None
        if len(self._sessions) >= MAX_SESSIONS:
            closed = [key for key, s in self._sessions.items()
                      if s.state == "closed"]
            for key in closed:
                del self._sessions[key]
            if len(self._sessions) >= MAX_SESSIONS:
                return None
        s = AcpSession(sid, driver.name, space)
        self._sessions[sid] = s
        return s

    def get_session(self, session_id: str, space_id: str
                    ) -> Optional[AcpSession]:
        sid = session_id_or_none(session_id)
        space = session_id_or_none(space_id)
        if sid is None or space is None:
            return None
        s = self._sessions.get(sid)
        return s if s is not None and s.space_id == space else None

    def reap_idle(self, idle_s: float, now: Optional[float] = None) -> list:
        """idle 回收不误杀 running/background；垃圾参数不回收。"""
        idle = session_epoch_or_none(idle_s)
        if idle is None or idle <= 0:
            return []
        moment = time.time() if now is None \
            else session_epoch_or_none(now)
        if moment is None:
            return []
        dead = []
        for sid, s in self._sessions.items():
            activity = session_epoch_or_none(s.last_activity)
            if type(s.state) is str and s.state == "idle" \
                    and activity is not None \
                    and moment - activity > idle:
                dead.append(sid)
        for sid in dead:
            self._sessions[sid].state = "closed"
            del self._sessions[sid]
        return dead

    def charge(self, session_id: str, space_id: str, amount: float,
               cap_usd: float) -> bool:
        """预算超限自动停（关 session），返回是否放行。"""
        s = self.get_session(session_id, space_id)
        if s is None or type(s.state) is not str \
                or s.state not in ("idle", "running", "background"):
            # Closed/error/garbage sessions must not keep
            # accruing spend (acp-check 2026-12-28).
            return False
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
        s.spent_usd = spent + amt + 0.0
        return True


def encode_frame(obj: Mapping[str, Any]) -> bytes:
    """JSON-RPC over stdio：一行一帧，形状/大小判定委托 protocol_value。"""
    return encode_jsonrpc_frame(obj)


def decode_frame(line: bytes) -> Optional[Dict[str, Any]]:
    return decode_jsonrpc_frame(line)


def builtin_registry() -> AcpRegistry:
    """jcode 收编登记为一驱动（旧执行面等价后删，本批不双写判定）。"""
    r = AcpRegistry()
    r.register(DriverDescriptor(
        name="jcode", command=("jcode",),
        registered_capabilities=frozenset({"prompt", "cancel"}),
        approval_actions=frozenset({"prompt", "fs_write", "terminal"})))
    return r
