"""四重闸门：装配闸 / 后端闸 / 主体闸 / Space 闸。

任一闸未打开都视为**关闭**，调用方不得注册任何自动化工具（fail-closed）。
默认状态全是关闭：未显式配置时工具列表必须为空，而不是"注册了但拒绝执行"。
Space 闸（backend-five 第三批）：本机桌面控制默认关闭、逐 Space 开启，
开关登记在 src.computer.lease 的唯一登记表；缺 space_id 或该 Space
未显式开启即关闭（fail-closed）。第十一批补 membership：自报已开启
的他人 Space 不构成权限——非 root 调用者须本人是该 Space 成员，
否则与未开启同形关闭（不泄漏开关态）；root/零账号本地不限域。

判定唯一权威（双引擎第四十批 A）：四闸判定在 TS 核
sidecar/src/automation-gate.ts（IPC automation.gate），本模块只
采集 typed facts（env 配置值/后端名/主体存在与 kind/Space 存在与
member+desktop 布尔，member→desktop 短路顺序保旧；principal 名/
space_id 不进 IPC，global_legacy 桶）并适配回 GateDecision。
Python 旧公式已删；核心不可用 allowed=False、
reason=core_unavailable fail-closed，绝不编造开闸。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, Mapping, Optional, Sequence, Tuple

from src.common.automation_value import (
    clean_label, decision_open, identity_or_none, kind_or_unknown,
    verdict_flag)

from .contracts import BackendKind

ASSEMBLY_ENV = "JARVIS_AUTOMATION_ENABLED"
BACKEND_ENV = "JARVIS_AUTOMATION_BACKEND"
BACKEND_KIND_ENV = "JARVIS_AUTOMATION_BACKEND_KIND"

#: 生产只允许 native 真后端；fake 仅测试注入（env 写 fake 闸门关闭，
#: 不冒充真机）。browser / android 未实现不放行。
SUPPORTED_BACKENDS: Tuple[str, ...] = (BackendKind.NATIVE.value,)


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

    def __post_init__(self) -> None:
        # automation-check-b: direct construction meets the same
        # judgement as evaluate() -- allowed="false"/1/container
        # or a sub-gate closed never reads as an open gate, and
        # garbage kind/space/reason never repr-rides downstream.
        for name in ("assembly_open", "backend_open",
                     "principal_open", "space_open"):
            object.__setattr__(
                self, name, verdict_flag(getattr(self, name)))
        kind = self.backend_kind
        object.__setattr__(
            self, "backend_kind",
            kind if isinstance(kind, BackendKind) else None)
        object.__setattr__(
            self, "principal_kind", kind_or_unknown(self.principal_kind))
        object.__setattr__(
            self, "space_id", identity_or_none(self.space_id) or "")
        reason_ok = type(self.reason) is str
        object.__setattr__(self, "reason", clean_label(self.reason, 200))
        object.__setattr__(self, "allowed", reason_ok and decision_open(self, (
            "allowed", "assembly_open", "backend_open",
            "principal_open", "space_open"))
            and self.backend_kind is not None
            and self.principal_kind == "human" and bool(self.space_id))

    def as_dict(self) -> dict:
        # Tampered fields clean on read too.
        kind = self.backend_kind
        return {
            "allowed": type(self.reason) is str and decision_open(self, (
                "allowed", "assembly_open", "backend_open",
                "principal_open", "space_open"))
            and isinstance(kind, BackendKind)
            and kind_or_unknown(self.principal_kind) == "human"
            and bool(identity_or_none(self.space_id)),
            "reason": clean_label(self.reason, 200),
            "assembly_open": verdict_flag(self.assembly_open),
            "backend_open": verdict_flag(self.backend_open),
            "principal_open": verdict_flag(self.principal_open),
            "space_open": verdict_flag(self.space_open),
            "space_id": identity_or_none(self.space_id) or "",
            "backend_kind": kind.value
            if isinstance(kind, BackendKind) else None,
            "principal_kind": kind_or_unknown(self.principal_kind),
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
        self._backend_kinds = (
            tuple(k for k in (identity_or_none(k) for k in backend_kinds) if k)
            if isinstance(backend_kinds, (list, tuple))
            else ()
        )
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
        # Facts only, gathered in the old short-circuit order:
        # principal kind always resolves; member check runs only
        # with a Space, desktop check only after member passes.
        principal_kind = self._principal_kind(principal, metadata)
        space = identity_or_none(space_id) or ""
        member_ok: bool | None = None
        desktop_open: bool | None = None
        if space:
            member_ok = self._space_member_ok(principal, space)
            if member_ok:
                desktop_open = self._space_desktop_open(space)
        try:
            from src.dual_engine.automation_gate import (
                GLOBAL_SPACE,
                default_client,
            )

            facts = {
                "assembly_value": self._get(ASSEMBLY_ENV),
                "backend_value": identity_or_none(
                    self._get(BACKEND_ENV)
                    or self._get(BACKEND_KIND_ENV)) or "",
                "backend_kinds": list(self._backend_kinds),
                "principal_present": bool(
                    identity_or_none(principal)),
                "principal_kind": principal_kind,
                "space_present": bool(space),
                "member_ok": member_ok,
                "desktop_open": desktop_open,
            }
            # gate-check-c: verdict backfill judged against
            # the staged facts; a tampered allowed=True with
            # every sub-gate closed opened the gate before.
            from src.common.gate_value import (
                automation_verdict_or_none)

            verdict = automation_verdict_or_none(
                default_client().call(
                    "evaluate_gate", GLOBAL_SPACE, facts),
                facts)
            if verdict is None:
                raise ValueError("garbage_verdict")
            backend_kind = (
                BackendKind(verdict["backend_kind"])
                if verdict["backend_kind"] is not None
                else None
            )
            return GateDecision(
                allowed=verdict["allowed"],
                reason=verdict["reason"],
                assembly_open=verdict["assembly_open"],
                backend_open=verdict["backend_open"],
                principal_open=verdict["principal_open"],
                backend_kind=backend_kind,
                principal_kind=verdict["principal_kind"],
                space_open=verdict["space_open"],
                space_id=space,
            )
        except Exception:  # noqa: BLE001 - core down: fail closed
            return GateDecision(
                allowed=False,
                reason="core_unavailable",
                assembly_open=False,
                backend_open=False,
                principal_open=False,
                backend_kind=None,
                principal_kind=principal_kind,
                space_open=False,
                space_id=space,
            )

    def principal_kind(
        self,
        principal: str,
        metadata: Optional[Mapping[str, object]] = None,
    ) -> str:
        """Resolved principal kind (identity lookup stays Python)."""
        return self._principal_kind(principal, metadata)

    def _space_member_ok(self, principal: str, space_id: str) -> bool:
        try:
            if self._member_checker is not None:
                return verdict_flag(self._member_checker(principal, space_id))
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
                return verdict_flag(self._space_checker(space_id))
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
            if not isinstance(metadata, Mapping):
                return "unknown"
            return kind_or_unknown(metadata.get("kind"))
        if self._resolver is not None:
            try:
                kind = self._resolver(principal)
            except Exception:  # noqa: BLE001 - 解析失败即关闭，绝不失败开放
                return "unknown"
            return kind_or_unknown(kind)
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
            meta = identity.metadata if isinstance(identity.metadata, Mapping) else {}
            return kind_or_unknown(meta.get("kind"))
        except Exception:  # noqa: BLE001
            return "unknown"
