"""运行期依赖缺失探针（健康面诚实降级唯一权威，2026-12-21 审计 P0-2）。

背景：rouge-score / sacrebleu / pycasbin / wcmatch / tantivy 都是
pyproject 核心依赖，但各自只服务一块能力，且都已改成懒加载 /
fail-closed（缺包网关能起、对应能力如实报错或降级）。审计实测的
故障是「带病运行且健康检查仍报 ok」：成员 Space 判定被 casbin
缺失全拒、备份导出因 wcmatch 缺失 500、health 却报 ok。

本模块只回答「装没装」（find_spec 不执行包代码）；健康面
（/v1/health、/v1/ready）据此降级列明缺失组件，绝不报 ok 掩盖。
可选 extra（duckdb / graphifyy / onnxruntime 等）不在清单内：
未装是设计内分档，各自状态面已如实标 unavailable，不算降级。

Dual-engine 246A moved the judgement bundle to the TS sole authority
``sidecar/src/dependency-probe-judgement.ts`` (IPC ``dependency.probe``,
global_legacy envelope, Paperclip MIT validator judgement form,
upstream not copied, enterprise/ee untouched): find_spec
present/missing per probed dependency, ImportError/ValueError
swallowing to missing while anything else propagates, the missing
list in probed order, the healthy/degraded health verdict and the
blocks_readiness any-blocking short-circuit, in old short-circuit
order. The former Python judgement was deleted; this module is a
thin adapter probing staged in the old order
(probe/health_missing/health_names/health_blocking) and extracting
typed facts only (spec-is-None/exception-class/truthiness booleans,
entry index, probe error sources). Module/package/capability text,
exception text/reprs and display strings never cross IPC and are
refilled locally; find_spec execution stays Python probe work.
Core unavailable fails closed -- no dependency verdict is
fabricated locally.
"""

from __future__ import annotations

import importlib.util
from typing import Any, Dict, List

#: (导入名, 包名, 受影响能力, 是否阻断就绪)
#: 阻断级 = 安全判定面 fail-closed，缺失时核心路径实际断裂；
#: 告警级 = 能力降级但有回落或只影响评估面，不拉网关出轮换。
_PROBED_DEPENDENCIES = (
    ("casbin", "pycasbin", "Space 成员权限判定（缺失时成员访问全拒）", True),
    ("wcmatch", "wcmatch", "受保护路径判定与备份/升级归档", True),
    ("rouge_score", "rouge-score", "ROUGE 文本评估指标", False),
    ("sacrebleu", "sacrebleu", "BLEU 文本评估指标", False),
    ("tantivy", "tantivy", "知识库全文检索（降级为 FTS5）", False),
)


def _judge(params, errors):
    from src.common.probe_value import (
        dependency_probe_verdict_or_none,
    )
    from src.dual_engine.dependency_probe_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    # probe-check-b: only the exact TS verdict shape
    # consistent with the staged facts is accepted; a
    # tampered missing/present/healthy/no_block verdict,
    # non-mapping verdict and container action/source
    # reprs fail closed, nothing echoes.
    verdict = dependency_probe_verdict_or_none(
        judge("dependency_probe", GLOBAL_SPACE, params), params)
    if verdict is None:
        raise TypeError(
            "dependency_probe verdict unexpected: malformed")
    if verdict["action"] == "raise":
        source = verdict["source"]
        if source in errors:
            raise errors[source]
        raise TypeError(
            "dependency_probe probe failed "
            "without a captured error")
    return verdict


def _unexpected(phase, verdict):
    action = verdict.get("action") if isinstance(verdict, dict) \
        else None
    if type(action) is not str or len(action) > 32:
        action = "malformed"
    return TypeError(
        f"dependency_probe {phase} verdict unexpected: "
        f"{action}")


def missing_dependencies() -> List[Dict[str, Any]]:
    """返回缺失的核心依赖清单（全装时为空列表）。"""
    missing: List[Dict[str, Any]] = []
    for module, package, capability, blocking in _PROBED_DEPENDENCIES:
        errors: dict[str, BaseException] = {}
        params: dict[str, Any] = {
            "phase": "probe",
            "spec_is_none": False,
            "is_swallowed_error": False,
            "error_source": None,
        }
        try:
            params["spec_is_none"] = (
                importlib.util.find_spec(module) is None)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["probe"] = exc
            params["is_swallowed_error"] = isinstance(
                exc, (ImportError, ValueError))
            params["error_source"] = "probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "missing":
            missing.append(
                {
                    "module": module,
                    "package": package,
                    "capability": capability,
                    "blocks_readiness": blocking,
                }
            )
        elif action != "present":
            raise _unexpected("probe", verdict)
    return missing


def dependency_health_check() -> Dict[str, Any]:
    """健康面检查项：全装 healthy，缺失 degraded 并逐项列明。"""
    missing = missing_dependencies()
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "health_missing",
        "missing_truthy": False,
        "error_source": None,
    }
    try:
        params["missing_truthy"] = bool(missing)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["missing_probe"] = exc
        params["error_source"] = "missing_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "healthy":
        return {
            "status": "healthy",
            "display_status": "运行依赖完整",
            "user_message": "核心运行依赖已全部安装。",
            "missing": [],
        }
    if action != "degraded":
        raise _unexpected("health_missing", verdict)

    errors = {}
    params = {"phase": "health_names", "error_source": None}
    names: Any = None
    try:
        names = "、".join(item["package"] for item in missing)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["names_probe"] = exc
        params["error_source"] = "names_probe"
    verdict = _judge(params, errors)
    if verdict.get("action") != "continue":
        raise _unexpected("health_names", verdict)

    # Legacy any(item["blocks_readiness"] for item in missing):
    # staged per entry so the TS core owns the short-circuit;
    # later entries are never touched after a truthy one.
    blocks_readiness: Any = None
    index = 0
    iterator = iter(missing)
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            break
        errors = {}
        params = {
            "phase": "health_blocking",
            "index": index,
            "blocking_truthy": False,
            "is_last": False,
            "error_source": None,
        }
        try:
            try:
                value = item["blocks_readiness"]
            except StopIteration as exc:
                # Legacy generator expression: PEP 479 turns a
                # StopIteration from the item access into
                # RuntimeError before any() ever sees it.
                raise RuntimeError(
                    "generator raised StopIteration") from exc
            params["blocking_truthy"] = bool(value)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["blocking_probe"] = exc
            params["error_source"] = "blocking_probe"
        verdict = _judge(params, errors)
        action = verdict.get("action")
        if action == "blocks":
            blocks_readiness = True
            break
        if action != "continue":
            raise _unexpected("health_blocking", verdict)
        index += 1
    if blocks_readiness is None:
        verdict = _judge(
            {
                "phase": "health_blocking",
                "index": index,
                "blocking_truthy": False,
                "is_last": True,
                "error_source": None,
            },
            {},
        )
        if verdict.get("action") != "no_block":
            raise _unexpected("health_blocking", verdict)
        blocks_readiness = False

    return {
        "status": "degraded",
        # 任一阻断级缺失即阻断就绪；只有告警级缺失时不拉出轮换，
        # 但总览与 health 必须看得见（advisories）。
        "blocks_readiness": blocks_readiness,
        "display_status": f"缺少运行依赖：{names}",
        "user_message": (
            f"缺少 {len(missing)} 个核心运行依赖（{names}），"
            "对应能力已降级或不可用；请按锁文件补装后重启。"
        ),
        "missing": missing,
    }
