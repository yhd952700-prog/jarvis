"""内核生命周期可观测 + 主权驱动端点（受人类主权闸门保护）。

- ``GET /v1/kernels``：返回 ``src.kernels._registry.snapshot()`` 的实时快照
  （14 内核 lifecycle，含 context / execution 的「无规范实例」诚实标注）。
- ``POST /v1/kernels/init``：对**已存在**实例调用 ``initialize_all()``。
- ``POST /v1/kernels/shutdown``：对**已存在**实例调用 ``shutdown_all()``。
- ``POST /v1/kernels/{name}/pause``：暂停指定内核（合法前置 READY / UNINITIALIZED）。
- ``POST /v1/kernels/{name}/resume``：恢复指定内核（合法前置 PAUSED）。

全部路由挂在带 ``require_human_principal`` 闸门的 router 上（main.get_app 统一
挂一次；这里每条再显式加一次依赖，确保挂载方式变化也不会漏闸门），未持有效人类
令牌的请求会得到 401。``init`` / ``shutdown`` / ``pause`` / ``resume`` 会改变全局
内核状态，额外要求管理员权限（非管理员 403）；只读的 ``GET /v1/kernels`` 不要求。

**绝不伪造成功**：factory-only 的 context / execution 没有规范单例，pause/resume
它们会如实返回 409 + 原因；实例不存在的内核也如实返回 409 + 原因，而不是假装
已暂停。非法状态转换（如对 PAUSED 再 pause）由内核抛 ``KernelStateError``，这里
映射成 409 并把内核自己的错误信息原样带出。
"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from .policy import require_admin_principal, require_human_principal
from src.common.kernel_value import lifecycle_state, safe_text
from src.common.lifecycle_value import kernels_verdict_or_none
from src.kernels._base import KernelLifecycle, KernelStateError
from src.kernels._registry import (
    get_entry,
    initialize_all,
    shutdown_all,
    snapshot,
    uninitialized_but_present,
    KERNEL_ENTRIES,
)

# 与其他受保护业务路由保持一致：prefix="/v1"，由 main.get_app 统一挂闸门。
kernels_router = APIRouter(prefix="/v1", tags=["kernels"])


@kernels_router.get("/kernels")
def get_kernels(_: str = Depends(require_human_principal)) -> Dict[str, Any]:
    """返回 14 个内核的实时生命周期快照（需有效人类令牌）。"""
    return {
        "kernels": snapshot(),
        "uninitialized_but_present": uninitialized_but_present(),
        "total": len(KERNEL_ENTRIES),
    }


@kernels_router.post("/kernels/init")
def post_kernels_init(_: str = Depends(require_admin_principal)) -> Dict[str, Any]:
    """主权主体显式驱动「已存在实例」进入 READY。

    只操作已存在的实例（绝不创建）。返回做了什么 / 跳过了什么 / 失败了的什么。
    """
    return initialize_all()


@kernels_router.post("/kernels/shutdown")
def post_kernels_shutdown(_: str = Depends(require_admin_principal)) -> Dict[str, Any]:
    """主权主体显式驱动「已存在实例」进入 STOPPED。"""
    return shutdown_all()


#: No-instance reason text stays local (never crosses
#: IPC); the TS core selects the code per action.
_NO_INSTANCE_REASONS = (
    "该模块已登记但尚未启用。请先在运维页完成初始化后再试。",
    "该模块已登记但尚未启用，无法恢复。请先在运维页完成初始化后再试。",
)


def _drive_kernel_lifecycle(
    name: str, action: str
) -> Dict[str, Any]:
    """pause/resume 唯一判定在 TS 核心
    ``kernels-lifecycle-judgement.ts``（dual275 A）：
    未知 404、factory-only/无实例 409、非法转换
    409+原文、成功 done_key 选取均由 TS 判定，
    Python 旧判定已删除；本函数只按旧序分段探针
    （get_entry → entry.reason 两次访问分别探针 →
    accessor → 动作调用 → lifecycle 本地回填），
    内核名、reason 原文、异常原文不进 IPC，核心
    不可用在动作前 fail-closed，绝不伪造成功。"""
    from src.dual_engine import (
        kernels_lifecycle_judgement as contract,
    )

    def _judge(phase: str, **facts: Any) -> dict[str, Any]:
        # lifecycle-check-c: a tampered verdict refilled raw
        # (non-mapping/missing outcome crashed, garbage
        # status/error rode, reason_code -1 wrapped to the
        # other action's reason, container done_key crashed).
        # Only the TS core's real shape per phase/facts/action
        # refills; garbage fails closed neutral before any
        # further probe or action.
        verdict = kernels_verdict_or_none(
            phase, action, facts,
            contract.judge(
                "drive", contract.GLOBAL_SPACE,
                {"phase": phase, "action": action, **facts}))
        if verdict is None:
            raise contract.KernelsLifecycleContractError(
                "kernels lifecycle core refused: malformed verdict")
        return verdict

    entry = get_entry(name)
    verdict = _judge("entry", entry_present=entry is not None)
    if verdict["outcome"] == "unknown_kernel":
        raise HTTPException(
            status_code=int(verdict["status_code"]),
            detail={"error": verdict["error"], "name": name},
        )
    verdict = _judge(
        "reason", reason_present=bool(entry.reason))
    if verdict["outcome"] == "factory_only":
        raise HTTPException(
            status_code=int(verdict["status_code"]),
            detail={
                "error": verdict["error"],
                "name": name,
                "reason": entry.reason,
            },
        )
    try:
        inst = entry.accessor()  # 不创建
    except Exception as exc:  # 形状判定 kernel_value 同批
        raise HTTPException(
            status_code=409,
            detail={
                "error": "kernel_accessor_error",
                "name": name,
                "reason": safe_text(exc),
            },
        )
    verdict = _judge(
        "instance", instance_present=inst is not None)
    if verdict["outcome"] == "no_instance":
        raise HTTPException(
            status_code=int(verdict["status_code"]),
            detail={
                "error": verdict["error"],
                "name": name,
                "reason": _NO_INSTANCE_REASONS[
                    int(verdict["reason_code"])],
            },
        )
    try:
        getattr(inst, action)()
    except KernelStateError as exc:
        current = getattr(inst, "lifecycle", None)
        verdict = _judge("outcome", kind="illegal")
        raise HTTPException(
            status_code=int(verdict["status_code"]),
            detail={
                "error": verdict["error"],
                "name": name,
                # 枚举必须先取 .value：应用的 HTTPException
                # 处理器直接 json.dumps，原始 Enum 会让
                # 409 变成 TypeError/500。
                "current": (
                    current.value
                    if isinstance(current, KernelLifecycle)
                    else lifecycle_state(current) or None),
                "detail": safe_text(exc),
            },
        )
    try:
        _lc = getattr(inst, "lifecycle", None)
    except Exception:
        _lc = None
    lifecycle_value = (
        _lc.value if isinstance(_lc, KernelLifecycle)
        else lifecycle_state(_lc) or None)
    verdict = _judge("outcome", kind="success")
    return {
        "name": name,
        "lifecycle": lifecycle_value,
        verdict["done_key"]: True,
    }


@kernels_router.post("/kernels/{name}/pause")
def post_kernels_pause(
    name: str, _: str = Depends(require_admin_principal)
) -> Dict[str, Any]:
    """暂停指定内核。合法前置：READY / UNINITIALIZED。

    诚实失败语义：
    - 未知内核 -> 404。
    - factory-only（context / execution，无规范单例）-> 409 + 原因。
    - 实例尚不存在（惰性单例未被使用）-> 409 + 原因。
    - 非法状态转换（如已 PAUSED 再 pause）-> 409 + 内核的 KernelStateError 原文。
    """
    return _drive_kernel_lifecycle(name, "pause")


@kernels_router.post("/kernels/{name}/resume")
def post_kernels_resume(
    name: str, _: str = Depends(require_admin_principal)
) -> Dict[str, Any]:
    """恢复指定内核。合法前置：PAUSED。

    失败语义与 pause 对称（未知 -> 404；factory-only / 无实例 -> 409；非法转换
    -> 409 + KernelStateError 原文）。
    """
    return _drive_kernel_lifecycle(name, "resume")
