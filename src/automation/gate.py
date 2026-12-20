"""四重闸门：装配闸 / 后端闸 / 主体闸 / Space 闸。

任一闸未打开都视为**关闭**，调用方不得注册任何自动化工具（fail-closed）。
默认状态全是关闭：未显式配置时工具列表必须为空，而不是"注册了但拒绝执行"。
Space 闸（backend-five 第三批）：本机桌面控制默认关闭、逐 Space 开启，
开关登记在 src.computer.lease 的唯一登记表；缺 space_id 或该 Space
未显式开启即关闭（fail-closed）。第十一批补 membership：自报已开启
的他人 Space 不构成权限——非 root 调用者须本人是该 Space 成员，
否则与未开启同形关闭（不泄漏开关态）；root/零账号本地不限域。
"""

from __future__ import annotations
from src.common.env_parse import truthy_in
from functools import partial

import os
from dataclasses import dataclass
from typing import Callable, Mapping, Optional, Sequence, Tuple

from .contracts import BackendKind

ASSEMBLY_ENV = "JARVIS_AUTOMATION_ENABLED"
BACKEND_ENV = "JARVIS_AUTOMATION_BACKEND"
BACKEND_KIND_ENV = "JARVIS_AUTOMATION_BACKEND_KIND"

#: 生产只允许 native 真后端；fake 仅测试注入（env 写 fake 闸门关闭，
#: 不冒充真机）。browser / android 未实现不放行。
SUPPORTED_BACKENDS: Tuple[str, ...] = (BackendKind.NATIVE.value,)

_TRUTHY = frozenset({"1", "true", "yes", "on"})


_truthy = partial(truthy_in, values=_TRUTHY)
@dataclass(frozen=True)
class GateDecision:
    """闸门判决。``allowed`` 仅在四个闸同时打开时为 True。"""

    allowed: bool
    reason: str
    assembly_open: bool
    backend_open: bool
    principal_open: bool
    backend_kind: Optional[BackendKind] = None
    principal_kind: str = "unknown"
    space_open: bool = False
    space_id: str = ""

    def as_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "reason": self.reason,
            "assembly_open": self.assembly_open,
            "backend_open": self.backend_open,
            "principal_open": self.principal_open,
            "space_open": self.space_open,
            "space_id": self.space_id,
            "backend_kind": self.backend_kind.value if self.backend_kind else None,
            "principal_kind": self.principal_kind,
        }


class AutomationGate:
    """读取配置并判定是否允许自动化能力上线。

    Args:
        env: 可注入的环境映射（测试用）；None 时读真实进程环境。
        backend_kinds: 允许的后端名；默认只有 ``native``。
        principal_kind_resolver: 主体类型解析器；默认查身份内核，查不到即
            ``unknown``（因此主体闸关闭）。
        space_desktop_checker: ``(space_id) -> bool`` 逐 Space 本机桌面
            开关查询；默认查 src.computer.lease 唯一登记（默认关）。
            查询异常即关闭，绝不失败开放。
        space_member_checker: ``(principal, space_id) -> bool`` 调用者
            是否可进入该 Space；默认服务端验 space_memberships
            （root/零账号本地不限域），异常即关闭。
    """

    def __init__(
        self,
        *,
        env: Optional[Mapping[str, str]] = None,
        backend_kinds: Sequence[str] = SUPPORTED_BACKENDS,
        principal_kind_resolver: Optional[Callable[[str], Optional[str]]] = None,
        space_desktop_checker: Optional[Callable[[str], bool]] = None,
        space_member_checker: Optional[Callable[[str, str], bool]] = None,
    ) -> None:
        self._env = env
        self._backend_kinds = tuple(str(k).strip().lower() for k in backend_kinds)
        self._resolver = principal_kind_resolver
        self._space_checker = space_desktop_checker
        self._member_checker = space_member_checker

    def _get(self, key: str) -> Optional[str]:
        if self._env is not None:
            return self._env.get(key)
        return os.environ.get(key)

    def evaluate(
        self,
        principal: str,
        *,
        metadata: Optional[Mapping[str, object]] = None,
        space_id: str = "",
    ) -> GateDecision:
        assembly_open = _truthy(self._get(ASSEMBLY_ENV))

        raw_backend = str(self._get(BACKEND_ENV) or self._get(BACKEND_KIND_ENV) or "")
        raw_backend = raw_backend.strip().lower()
        backend_open = raw_backend in self._backend_kinds
        backend_kind: Optional[BackendKind] = None
        if backend_open:
            try:
                backend_kind = BackendKind(raw_backend)
            except ValueError:
                backend_open = False

        principal_kind = self._principal_kind(principal, metadata)
        principal_open = bool(str(principal or "").strip()) and principal_kind == "human"

        space = str(space_id or "").strip()
        space_open = (bool(space) and self._space_member_ok(principal, space)
                      and self._space_desktop_open(space))

        reasons = []
        if not assembly_open:
            reasons.append("assembly_closed")
        if not backend_open:
            reasons.append("backend_closed")
        if not principal_open:
            reasons.append("principal_closed")
        if not space_open:
            reasons.append("space_closed" if space else "space_missing")

        return GateDecision(
            allowed=(assembly_open and backend_open and principal_open
                     and space_open),
            reason=";".join(reasons) or "open",
            assembly_open=assembly_open,
            backend_open=backend_open,
            principal_open=principal_open,
            backend_kind=backend_kind,
            principal_kind=principal_kind,
            space_open=space_open,
            space_id=space,
        )

    def _space_member_ok(self, principal: str, space_id: str) -> bool:
        try:
            if self._member_checker is not None:
                return bool(self._member_checker(principal, space_id))
            from ..gateway.space_guard import (
                entity_space_member_ok, principal_is_root)

            return entity_space_member_ok(
                principal, space_id,
                is_root=principal_is_root(principal))
        except Exception:  # noqa: BLE001 - 查询失败即关闭
            return False

    def _space_desktop_open(self, space_id: str) -> bool:
        try:
            if self._space_checker is not None:
                return bool(self._space_checker(space_id))
            from ..computer.lease import get_default_registry

            return get_default_registry().is_space_desktop_enabled(space_id)
        except Exception:  # noqa: BLE001 - 查询失败即关闭
            return False

    def _principal_kind(
        self,
        principal: str,
        metadata: Optional[Mapping[str, object]],
    ) -> str:
        if metadata is not None:
            kind = str(metadata.get("kind") or "").strip().lower()
            return kind or "unknown"
        if self._resolver is not None:
            try:
                kind = self._resolver(principal)
            except Exception:  # noqa: BLE001 - 解析失败即关闭，绝不失败开放
                return "unknown"
            return str(kind or "").strip().lower() or "unknown"
        return self._kernel_principal_kind(principal)

    @staticmethod
    def _kernel_principal_kind(principal: str) -> str:
        """从身份内核解析 metadata.kind；任何异常都回落到 unknown（关闭）。"""

        try:
            from ..kernels.identity import get_identity_manager

            manager = get_identity_manager()
            identity = manager.get_identity(principal) or manager.get_identity_by_principal(
                principal
            )
            if identity is None:
                return "unknown"
            return str((identity.metadata or {}).get("kind") or "").strip().lower() or "unknown"
        except Exception:  # noqa: BLE001
            return "unknown"
