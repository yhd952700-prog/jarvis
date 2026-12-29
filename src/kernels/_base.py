"""贾维斯智能中枢 内核标准化基座（Phase 2，增量引入）。

为全部 14 个 kernel 建立统一契约：
- ``KernelLifecycle``：标准生命周期状态机。
- ``KernelError`` 层次：标准异常族。
- ``Kernel`` (ABC)：可选基类，提供生命周期脚手架（opt-in，不改既有行为）。
- ``KernelInterface`` (Protocol)：结构性合规目标。

本模块**纯粹增量、导入安全**：不引入任何对既有 kernel 的运行时行为变更。
各 kernel 通过 ``from src.kernels._base import ...`` 选择性接入。所有注解均为惰性
（配合各 kernel 的 ``from __future__ import annotations``），不触发运行时求值。
"""
from __future__ import annotations

from enum import Enum
from typing import Optional, Protocol, runtime_checkable

from src.common.kernel_value import (
    NON_SERVABLE_VALUES,
    lifecycle_state,
    safe_text,
)


class KernelLifecycle(Enum):
    """内核标准生命周期状态。"""

    UNINITIALIZED = "uninitialized"
    INITIALIZING = "initializing"
    READY = "ready"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


class KernelError(Exception):
    """所有内核级错误的基类。"""


class KernelNotInitializedError(KernelError):
    """在内核进入 READY 之前调用了需要就绪状态的操作。"""


class KernelStateError(KernelError):
    """非法生命周期状态转换。"""


class KernelPermissionError(KernelError):
    """动作被 policy / security 拒绝。"""


class KernelNotServableError(KernelStateError):
    """内核处于 PAUSED / STOPPED，某个受门禁保护的操作被拒绝。

    与 :class:`KernelStateError` 同族（现有 409 映射因此继续成立），但单独成类
    是为了让「生命周期门禁拒绝」与「非法状态迁移」在日志与测试里可区分：前者是
    门禁**按设计生效**，后者是调用方**用错了状态**。
    """


#: 只有这两个状态真正关门。``UNINITIALIZED`` **不**关门 —— 见
#: :func:`is_servable` 的说明。
_NON_SERVABLE = (KernelLifecycle.PAUSED, KernelLifecycle.STOPPED)


def _judged_state(kernel: object) -> Optional[str]:
    """Lifecycle 形状判定唯一权威 ``src/common/kernel_value.py``
    （kernel-check 20261226）：枚举按身份、字符串 ``"paused"``
    归一同关门、垃圾读 ``""``、缺失/None 读 None、属性爆炸读
    ``""``，绝不让变异形状把门禁读成 fail-open 或崩面。"""
    try:
        value = getattr(kernel, "lifecycle", None)
    except Exception:
        return ""
    if isinstance(value, KernelLifecycle):
        return value.value
    return lifecycle_state(value)


def _lifecycle_echo(kernel: object) -> str:
    """Bounded lifecycle echo for transition errors.

    Exact enum keeps its historic ``KernelLifecycle.PAUSED``
    form and ``None`` stays ``None``; a judged string state
    echoes its canonical value; secret/giant/garbage mutated
    lifecycle never rides the error text (kernel-check-d).
    """
    try:
        value = getattr(kernel, "lifecycle", None)
    except Exception:
        return "invalid"
    if isinstance(value, KernelLifecycle):
        return str(value)
    if value is None:
        return "None"
    return _judged_state(kernel) or "invalid"


def is_servable(kernel: object) -> bool:
    """该内核此刻是否应当接受受门禁保护的操作。

    只有 ``PAUSED`` / ``STOPPED`` 关门。``UNINITIALIZED`` **有意不关门**：
    仓库里大量代码直接 ``SecurityEngine()`` / ``AuditStore()`` 构造实例而从不调
    ``initialize()``（``tests/`` 有 100+ 处，生产也有 ``src/ai/network_gateway.py``
    这类直接构造），若把 ``UNINITIALIZED`` 也关掉，这些路径会在**从未被 pause 过**
    的情况下直接失败 —— 那是把门禁变成停产事故，而不是收紧语义。

    这个取舍是刻意的：``UNINITIALIZED`` 的诚实性由 ``/v1/kernels`` 的
    ``uninitialized_but_present`` 负责暴露（可观测），而门禁只负责
    ``PAUSED``/``STOPPED`` 这两个**有人明确下达**的状态（可执行）。
    """
    state = _judged_state(kernel)
    if state is None:
        return True
    if state == "":
        return False
    return state not in NON_SERVABLE_VALUES


def assert_servable(kernel: object, operation: str) -> None:
    """门禁：``PAUSED`` / ``STOPPED`` 时抛 :class:`KernelNotServableError`。

    供返回值形状无法承载「拒绝」语义的入口使用（写操作、无返回值操作）。

    **不要**在「返回值本身能表达拒绝」的入口用它 —— 那种场合应返回拒绝值并
    记录原因，否则调用方若宽泛地 catch 异常，会把「拒绝」变成「无主异常」，
    在 security / policy 这类内核上**方向恰好是 fail-open**。见
    ``SecurityEngine.check_rbac``（返回 DENY）与 ``NetworkBus.route``
    （标 FAILED）两种正确写法。
    """
    if not is_servable(kernel):
        # Class name judged like operation text: a secret-shaped
        # or evil-metaclass class name never echoes
        # (kernel-check-d).
        from src.common.kernel_value import target_class_name_or_none

        class_name = target_class_name_or_none(type(kernel)) \
            or "kernel"
        raise KernelNotServableError(
            f"{class_name}.{safe_text(operation, 64)} "
            f"refused: kernel is {_judged_state(kernel) or 'invalid'}"
        )


class KernelCapabilityError(KernelError):
    """缺少所需能力，或能力超出 scope。"""


class KernelConfigurationError(KernelError):
    """内核配置缺失或非法（env / store / 依赖）。"""


@runtime_checkable
class KernelInterface(Protocol):
    """每个内核管理器应当满足的结构性契约。

    规范文档 ``docs/kernel-spec/*.md`` 的「生命周期 / 错误处理 / 权限边界」章节
    必须与本 Protocol 对齐。
    """

    lifecycle: KernelLifecycle

    def initialize(self) -> None:
        """进入 READY（或幂等地确认已就绪）。"""
        ...

    def shutdown(self) -> None:
        """进入 STOPPED，释放资源。"""
        ...


class Kernel:
    """可选基类：提供标准化生命周期脚手架。

    既有 manager 类**可选择性**继承以免费获得 ``lifecycle`` 状态与
    no-op 的 ``initialize`` / ``shutdown`` / ``pause`` / ``resume`` 钩子。
    继承是可选的，且不改变既有公有方法签名与行为。
    """

    def __init__(self) -> None:
        self.lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def initialize(self) -> None:
        """initialize 转换判定唯一权威在 TS 核心
        ``kernels-init-shutdown-judgement.ts``
        （dual279 A）：目标态选取由 TS 判定，
        Python 旧判定已删除；本方法不读
        lifecycle（旧无条件赋值语义），仅传
        action typed fact，lifecycle 值不进 IPC，
        裁定在状态变更前请求、核心不可用
        fail-closed，绝不伪造成功。"""
        from src.dual_engine import (
            kernels_init_shutdown_judgement as contract,
        )

        verdict = contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "initialize"})
        self.lifecycle = KernelLifecycle(verdict["target_state"])

    def shutdown(self) -> None:
        """shutdown 转换判定唯一权威在 TS 核心
        ``kernels-init-shutdown-judgement.ts``
        （dual279 A）：目标态选取由 TS 判定，
        Python 旧判定已删除；本方法不读
        lifecycle（旧无条件赋值语义），仅传
        action typed fact，lifecycle 值不进 IPC，
        裁定在状态变更前请求、核心不可用
        fail-closed，绝不伪造成功。"""
        from src.dual_engine import (
            kernels_init_shutdown_judgement as contract,
        )

        verdict = contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "shutdown"})
        self.lifecycle = KernelLifecycle(verdict["target_state"])

    def pause(self) -> None:
        """pause 转换判定唯一权威在 TS 核心
        ``kernels-transition-judgement.ts``
        （dual278 A）：合法前置（READY /
        UNINITIALIZED）与目标态选取均由 TS 判定，
        Python 旧判定已删除；本方法只按旧序探针
        （pause 旧语义是元组相等成员探针：与 READY
        相等的探针对象照过、字符串 "ready" 经
        _judged_state 归一同过（kernel-check）；探针爆炸按不在合法集 fail-closed。
        _judged_state 的字符串归一同管转换合法集，
        垃圾形状仍 fail-closed），
        lifecycle 值与错误原文不进 IPC 本地回填，
        裁定在状态变更前请求、核心不可用
        fail-closed，绝不伪造成功。"""
        from src.dual_engine import (
            kernels_transition_judgement as contract,
        )

        try:
            in_legal_set = self.lifecycle in (
                KernelLifecycle.READY,
                KernelLifecycle.UNINITIALIZED)
        except Exception:  # noqa: BLE001 - 探针爆炸 fail-closed
            in_legal_set = False
        if not in_legal_set:
            # kernel-check: a judged string lifecycle ("ready") is the
            # same state the servable gate reads; garbage stays refused.
            in_legal_set = _judged_state(self) in (
                "ready", "uninitialized")
        verdict = contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "pause",
             "in_legal_set": in_legal_set})
        if verdict["outcome"] == "refuse":
            raise KernelStateError(
                f"cannot pause from {_lifecycle_echo(self)}")
        self.lifecycle = KernelLifecycle(verdict["target_state"])

    def resume(self) -> None:
        """resume 转换判定唯一权威在 TS 核心
        ``kernels-transition-judgement.ts``
        （dual278 A）：合法前置（仅 PAUSED）与
        目标态选取均由 TS 判定，Python 旧判定
        已删除；本方法只按旧序探针（resume 旧语义是
        身份探针：只有 PAUSED 本尊照过，与 PAUSED 相等
        的探针对象照拒、字符串 "paused" 经
        _judged_state 归一同过），lifecycle
        值与错误原文不进 IPC 本地回填，裁定在
        状态变更前请求、核心不可用 fail-closed，
        绝不伪造成功。"""
        from src.dual_engine import (
            kernels_transition_judgement as contract,
        )

        verdict = contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "resume",
             "is_paused": self.lifecycle
             is KernelLifecycle.PAUSED
             or _judged_state(self) == "paused"})
        if verdict["outcome"] == "refuse":
            raise KernelStateError(
                f"cannot resume from {_lifecycle_echo(self)}")
        self.lifecycle = KernelLifecycle(verdict["target_state"])
