"""技能中心的产品面接口 —— ``/v1/skills``。

为什么是**新接口**而不是复用 ``/v1/plugins`` / ``/v1/employees/capabilities``
--------------------------------------------------------------------------
* ``/v1/plugins`` 的实体是内核插件：激活 = importlib 导入一个真实 Python 模块
  （``src/kernels/plugin/load_plugin``），登记项由代码写入，没有权限/风险/使用
  员工字段，也没有创建/导入/编辑/删除。把"创建技能"映射成它，只能靠伪造成功。
* ``/v1/employees/capabilities`` 是**执行器工具目录**（id/name/tool_id/risk），
  只读、无技能包、无来源、无员工关联 —— 它是"工具"，不是"技能"。
* 仓库内不存在任何技能注册表或技能包格式（``organization`` 里的 ``skills``
  只是成员标签）。因此技能是新概念，需要新接口。

但下面三件事完全复用既有约定，不另起一套：
1. 落盘：``skill_store.SkillStore`` 走 ``resolve_store_path``，写工作区数据目录。
2. 鉴权：读 = ``require_human_principal``，写 = ``require_admin_principal``，
   与 ``src/gateway/plugins.py`` 完全一致。
3. 风险/权限/占用：由**现有数据**推导，不采信前端与导入清单的自报 ——
   风险与所需权限来自已 ACTIVE 执行器工具的 ``risk`` / ``permission``；
   "被哪些员工绑定"来自真实绑定表 ``jarvis_skill_bindings.json``（读不到就
   返回 ``null``，前端据此显示"未提供"，绝不假装"没人用"）。旧的"能力交集"
   只保留为 ``related_employees``，并明确标注是推导。

挂载位置（本模块**不**自己改 ``main.py``，那一行留给统一集成）：

    from .skills import router as skills_router
    app.include_router(skills_router)
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import os
import threading
from typing import Any, Dict, List, Optional, Tuple

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
)
from pydantic import BaseModel, StrictBool

from .account_context import AccountContext, require_account_principal
from .golden_gate_http import enforce_golden_gate
from .policy import (
    require_admin_principal,
    require_human_principal,
    require_write_principal,
)
from .skill_bindings import (
    SkillBindingConflict,
    SkillBindingError,
    SkillBindingStore,
)
from .skill_import import McpConfigDetected, SkillImportError, ImportedSkill, parse_upload, resolve_source_tier
from .skill_manifest import approval_problems, manifest_from_declared
from .skill_packages import (
    SkillPackageError,
    _rollback_record as _rollback_record_impl,
    dependency_problems,
    enforce_skill_guard,
    find_dependents,
    inspect_upload as _inspect_skill_upload,
)
from .skill_install import (
    SkillInstallError,
    SkillPackageCoreError,
    package_limits,
    installed_dir,
    read_installed_files,
    stage_path,
    stage_upload,
    uninstall,
)
from .skill_share import (
    SkillShareError,
    build_share_package,
    is_share_package,
    load_or_create_signer,
    signer_fingerprint,
    verify_share_package,
)
from .skill_runtime import (
    SkillApprovalStore,
    SkillRunRefused,
    SkillRuntime,
    SkillRuntimeError,
    append_audit,
    data_root,
    read_audit,
    read_run,
    resolve_interpreter,
    sha256_file,
)
from src.common.bool_value import parse_bool
from .skill_store import (
    SkillConflict,
    SkillNotFound,
    SkillStore,
    SkillStoreError,
    normalize_capabilities,
)
from .spaces import require_visible_space_actor
from src.kernels._crosscutting import bind_request_principal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/skills", tags=["skills"])

#: 导入文件的体积上限（256 KiB）。技能包是文本，超出多半是误传了大文件。
_IMPORT_LIMIT_BYTES = 256 * 1024


def _upload_read_limit(suffix: str) -> int:
    """Upload read cap; zip cap derives from the TS package limits.

    Core unavailable fails closed with an honest 503 -- the limit
    judgement lives in the TS core, never a Python copy.
    """
    if suffix != "zip":
        return _IMPORT_LIMIT_BYTES
    try:
        return package_limits()["max_total_bytes"] + 4 * 1024 * 1024
    except SkillPackageCoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# Async upload endpoints must not run package parsing / signature
# verification / install (file + DB + TS-core subprocess) on the
# gateway loop: one slow package stalled every other request.
# Bounded admission on a dedicated pool; full fails fast 503
# retryable before touching disk/DB, and the slot is released
# only when the worker thread truly ends (timeout/cancel of the
# awaiting request cannot free it early or double-install).
_SKILL_BLOCKING_LOCK = threading.Lock()
_SKILL_BLOCKING_INFLIGHT = 0
_SKILL_BLOCKING_POOL: concurrent.futures.ThreadPoolExecutor | None = None


def _max_skill_blocking_in_flight() -> int:
    raw = (os.environ.get("JARVIS_SKILL_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def _run_skill_blocking(fn):
    global _SKILL_BLOCKING_INFLIGHT, _SKILL_BLOCKING_POOL
    with _SKILL_BLOCKING_LOCK:
        if _max_skill_blocking_in_flight() <= _SKILL_BLOCKING_INFLIGHT:
            raise HTTPException(status_code=503, detail={
                "code": "skill_import_busy", "retryable": True,
                "message": "技能包处理繁忙，稍后再试。"})
        if _SKILL_BLOCKING_POOL is None:
            _SKILL_BLOCKING_POOL = \
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=64,
                    thread_name_prefix="jarvis-skill-blocking")
        _SKILL_BLOCKING_INFLIGHT += 1
        pool = _SKILL_BLOCKING_POOL

    def _release(_future):
        global _SKILL_BLOCKING_INFLIGHT
        with _SKILL_BLOCKING_LOCK:
            _SKILL_BLOCKING_INFLIGHT = max(
                0, _SKILL_BLOCKING_INFLIGHT - 1)

    future = pool.submit(fn)
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)


#: 风险等级排序。``unknown`` 最高：无法核对时按最保守处理。
_RISK_ORDER = {"low": 0, "medium": 1, "high": 2, "unknown": 3}
_RISK_LABEL = {
    "low": "低",
    "medium": "中",
    "high": "高",
    "unknown": "未知",
}

#: 启用前必须显式确认的风险档位。
_CONFIRM_REQUIRED = ("high", "unknown")


# ---------------------------------------------------------------------- #
# 真实能力目录（风险 / 所需权限的唯一来源）
# ---------------------------------------------------------------------- #
def _load_capability_index() -> Tuple[Dict[str, Dict[str, Any]], Optional[str]]:
    """读已 ACTIVE 的执行器工具，按能力聚合出 ``risk`` 与 ``permission``。

    返回 ``(index, error)``：``error`` 非空表示目录不可用（不是"没有能力"），
    调用方必须据此把风险降级为 ``unknown`` 并如实告知，不能当作"低风险"。
    """
    index: Dict[str, Dict[str, Any]] = {}
    try:
        from src.ai.tool_registry import ToolStatus
        from src.ai.tools_local import build_local_tool_registry

        registry = build_local_tool_registry()
        for tool in registry._tools.values():
            if registry._status.get(tool.tool_id) != ToolStatus.ACTIVE:
                continue
            capability = str(getattr(tool, "capability", "") or "")
            if not capability:
                continue
            entry = index.setdefault(
                capability, {"risk": "low", "permissions": set(), "tools": []}
            )
            entry["risk"] = _max_risk(entry["risk"], str(tool.risk or "low"))
            permission = str(getattr(tool, "permission", "") or "").strip()
            if permission:
                entry["permissions"].add(permission)
            entry["tools"].append(tool.tool_id)
    except Exception as exc:  # noqa: BLE001 - 目录不可用时不伪造能力
        logger.warning("skills: capability catalog unavailable: %s", exc)
        return {}, "能力目录暂时不可用"
    return index, None


def _max_risk(left: str, right: str) -> str:
    a = str(left or "").strip().lower()
    b = str(right or "").strip().lower()
    a = a if a in _RISK_ORDER else "unknown"
    b = b if b in _RISK_ORDER else "unknown"
    return a if _RISK_ORDER[a] >= _RISK_ORDER[b] else b


def _employee_name_to_id() -> Dict[str, str]:
    """员工名 -> 不可变 id（旧绑定行/能力分配只有名时解析绑定键）。"""
    try:
        from src.ai.employee_store import EmployeeStore

        return {
            str(row.get("name") or ""): str(row.get("employee_id") or "")
            for row in EmployeeStore().list_summaries()
            if row.get("name")
        }
    except Exception:  # noqa: BLE001 - 解析不到按无绑定证据处理
        return {}


def _space_visible_employee_rows(principal, rows, *, id_key, name_key):
    """十七批：绑定/分配行按员工 Space 绑定过滤（单权威
    space_guard.agent_space_member_ok）。principal=None 为内部调用
    不过滤；root/standalone 本地全通；未绑员工（legacy）保留；
    名解析不到的旧行无绑定证据保留。"""
    if principal is None or rows is None:
        return rows
    from .space_guard import agent_space_member_ok, principal_is_root

    if principal_is_root(str(principal)):
        return rows
    name_to_id = None
    kept = []
    for row in rows:
        agent_id = str(row.get(id_key) or "").strip() if id_key else ""
        if not agent_id:
            if name_to_id is None:
                name_to_id = _employee_name_to_id()
            agent_id = name_to_id.get(str(row.get(name_key) or ""), "")
        if agent_space_member_ok(str(principal), agent_id):
            kept.append(row)
    return kept


def _load_assignments(strict: bool, principal=None) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """员工 → 默认能力。``None`` 表示读不出来（与"确实没人用"严格区分）。"""
    try:
        from src.ai.employee_store import EmployeeStore

        rows = EmployeeStore().capability_assignments(strict=strict)
        return _space_visible_employee_rows(
            principal, rows, id_key=None, name_key="name"), None
    except Exception as exc:  # noqa: BLE001 - 读不到就返回 None，由调用方如实说明
        logger.warning("skills: employee assignments unavailable: %s", exc)
        return None, "员工能力分配暂时不可用"


def _binding_store() -> SkillBindingStore:
    return SkillBindingStore()


def _load_bindings(principal=None) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """读真实绑定表。``None`` 表示读不出来，不能当成"没人绑定"。
    principal 给定时按员工 Space 绑定过滤（十七批）；删除冲突
    检查等内部完整性判定不传 principal、仍看全集。"""
    try:
        return _space_visible_employee_rows(
            principal, _binding_store().list_all(),
            id_key="employee_id", name_key="employee"), None
    except SkillBindingError as exc:
        logger.warning("skills: bindings unavailable: %s", exc)
        return None, "技能绑定暂时不可用"


def _evaluate_current(record: Dict[str, Any], principal=None) -> Dict[str, Any]:
    """按当前能力目录 / 员工默认能力 / 绑定表重新评估一条技能。
    principal 给定时 used_by/related 只含其 Space 可见员工。"""
    capability_index, capability_error = _load_capability_index()
    assignments, _ = _load_assignments(strict=False, principal=principal)
    bindings, bindings_error = _load_bindings(principal)
    return _evaluate(
        record,
        capability_index,
        capability_error,
        assignments,
        bindings=bindings,
        bindings_error=bindings_error,
    )


# ---------------------------------------------------------------------- #
# 序列化：风险 / 权限 / 占用一律在读取时现算
# ---------------------------------------------------------------------- #
def _runtime_view(record: Dict[str, Any]) -> Dict[str, Any]:
    """运行时真实状态：有没有包、声明了哪些入口、哪些已授权。

    读不出来时 ``state="unavailable"`` 且 ``allowed=False``，不假装可运行。
    """
    try:
        runtime = SkillRuntime()
        status = runtime.execution_status(record)
        package = runtime.package(str(record.get("id") or "")) or {}
    except Exception as exc:  # noqa: BLE001 - 运行时坏了要如实告知
        logger.warning("skills: runtime unavailable for %s: %s", record.get("id"), exc)
        return {
            "declared": False,
            "installed": False,
            "state": "unavailable",
            "allowed": False,
            "approved_entrypoints": [],
            "entrypoints": [],
            "limits": {},
            "package_hash": "",
            "detail": "技能运行时不可用。",
        }
    declared = (package.get("runtime") or {}).get("entrypoints") or []
    approved = set(status.get("approved_entrypoints") or [])
    entrypoints = [
        {
            "id": entry.get("id"),
            "label": entry.get("label") or entry.get("id"),
            "interpreter": entry.get("interpreter"),
            "script": entry.get("script"),
            "network": parse_bool(entry.get("network")),
            "approved": str(entry.get("id") or "") in approved,
        }
        for entry in declared
    ]
    return {
        "declared": bool(entrypoints),
        "installed": bool(installed_dir(str(record.get("id") or ""))),
        "state": status.get("state"),
        "allowed": parse_bool(status.get("allowed")),
        "approved_entrypoints": sorted(approved),
        "entrypoints": entrypoints,
        "limits": dict((package.get("runtime") or {}).get("limits") or {}),
        "package_hash": package.get("package_hash") or "",
        "installed_at": package.get("installed_at") or "",
        "detail": status.get("detail") or "",
    }


def _evaluate(
    record: Dict[str, Any],
    capability_index: Dict[str, Dict[str, Any]],
    capability_error: Optional[str],
    assignments: Optional[List[Dict[str, Any]]],
    bindings: Optional[List[Dict[str, Any]]] = None,
    bindings_error: Optional[str] = None,
) -> Dict[str, Any]:
    capabilities = [str(c) for c in (record.get("capabilities") or [])]
    missing: List[str] = []
    derived_permissions: List[str] = []
    risk = "low"
    for capability in capabilities:
        entry = capability_index.get(capability)
        if entry is None:
            missing.append(capability)
            continue
        risk = _max_risk(risk, str(entry.get("risk") or "low"))
        derived_permissions.extend(sorted(entry.get("permissions") or ()))
    if missing:
        # 声明了目录里不存在的能力：无法核对它能做什么，按最保守的档位处理。
        risk = "unknown"
    elif capabilities and capability_error:
        risk = "unknown"
    declared_risk = str(record.get("declared_risk") or "").strip().lower()
    if declared_risk:
        risk = _max_risk(risk, declared_risk)

    permissions = sorted(
        set(derived_permissions) | set(record.get("declared_permissions") or ())
    )

    skill_id = str(record.get("id") or "")
    if bindings is None:
        used_by: Optional[List[str]] = None
    else:
        used_by = sorted(
            {
                str(row.get("employee") or "").strip()
                for row in bindings
                if str(row.get("skill_id") or "") == skill_id
                and str(row.get("employee") or "").strip()
            }
        )

    # 能力交集只是"可能相关"，不是绑定关系。曾经它被当成 used_by 使用，
    # 会把"员工有 file_write 能力"误读成"他在用这个技能"。
    if assignments is None:
        related: Optional[List[str]] = None
    else:
        caps = set(capabilities)
        related = sorted(
            {
                str(row.get("name"))
                for row in assignments
                if caps & set(row.get("default_capabilities") or ())
            }
        )

    runtime_view = _runtime_view(record)

    return {
        "id": record.get("id"),
        "name": record.get("name"),
        "description": record.get("description") or "",
        "source": record.get("source") or "user",
        # S3-3：来源分级与分类（旧记录无字段时按保守规则现算）。
        "source_tier": resolve_source_tier(
            str(record.get("source_tier") or ""),
            record_source=str(record.get("source") or ""),
        ),
        "category": str(record.get("category") or "")
        or (capabilities[0] if capabilities else "general"),
        "version": record.get("version") or "",
        "author": record.get("author") or "",
        "dependencies": list(record.get("dependencies") or ()),
        "risk": risk,
        "risk_note": (
            "所需能力不在本机已注册的执行器目录中，风险无法核对"
            if missing
            else ("能力目录暂时不可用，风险无法核对" if (capabilities and capability_error) else "")
        ),
        "permissions": permissions,
        "permission_manifest": (
            dict(record.get("permission_manifest") or {})
            or manifest_from_declared(record.get("declared_permissions") or [])
        ),
        "capabilities": capabilities,
        "missing_capabilities": missing,
        "enabled": parse_bool(record.get("enabled")),
        # 真实绑定（员工 ↔ 技能表）；null 表示绑定表读不出来。
        "used_by": used_by,
        "bindings_error": bindings_error,
        # 推导结果：仅表示"能力上有交集，可能相关"，不是绑定。
        "related_employees": related,
        "related_employees_derived": True,
        "related_employees_note": "由员工默认能力与技能声明能力求交集推导，仅表示可能相关；实际绑定见 used_by。",
        "origin": record.get("origin"),
        "format": record.get("format") or "manual",
        "license": record.get("license") or "",
        "allowed_tools": list(record.get("allowed_tools") or ()),
        "metadata": dict(record.get("metadata") or {}),
        # E6 513/514 rating+comments stored in metadata.e6_reviews
        "rating_avg": (lambda rs: round(sum(r["stars"] for r in rs) / len(rs), 2) if rs else None)(
            [r for r in ((record.get("metadata") or {}).get("e6_reviews") or []) if isinstance(r, dict) and isinstance(r.get("stars"), (int, float))]),
        "rating_count": len([r for r in ((record.get("metadata") or {}).get("e6_reviews") or []) if isinstance(r, dict)]),
        "reviews": [r for r in ((record.get("metadata") or {}).get("e6_reviews") or []) if isinstance(r, dict)][-20:],
        "files": list(record.get("files") or ()),
        "name_source": record.get("name_source") or "",
        "has_scripts": bool(record.get("has_scripts")),
        "script_refs": list(record.get("script_refs") or ()),
        # 只有"已安装 + 已启用 + 该入口已被 Boss 授权"才为 true。
        "execution_allowed": runtime_view["allowed"],
        "runtime": runtime_view,
        "import_report": list(record.get("import_report") or ()),
        "created_at": record.get("created_at"),
        "updated_at": record.get("updated_at"),
    }


def _store() -> SkillStore:
    return SkillStore()


def _read_or_503(action: str) -> List[Dict[str, Any]]:
    try:
        return _store().list_records()
    except SkillStoreError as exc:
        logger.error("skills: %s failed: %s", action, exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def _get_or_404(skill_id: str) -> Dict[str, Any]:
    try:
        return _store().get(skill_id)
    except SkillNotFound:
        raise HTTPException(
            status_code=404, detail=f"没有找到技能「{skill_id}」。请刷新列表后重试。"
        )
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# ---------------------------------------------------------------------- #
# 请求体
# ---------------------------------------------------------------------- #
class SkillCreateRequest(BaseModel):
    name: str
    description: str = ""


class SkillUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class SkillEnableRequest(BaseModel):
    #: 高危/风险未知时必须显式确认，并复述当前风险档位（见 ``enable_skill``）。
    confirm: StrictBool = False
    acknowledge_risk: Optional[str] = None


class SkillRatingRequest(BaseModel):
    stars: int
    comment: str = ""


class SkillBindRequest(BaseModel):
    #: 绑定目标员工（真实员工名，必须存在于员工库）。
    employee: str


class SkillLocalInstallRequest(BaseModel):
    """从本机路径安装技能包（目录 / .zip / .md / .json）。"""

    path: str


class SkillRunRequest(BaseModel):
    """运行一个已声明的脚本入口。

    ``params`` 会以 JSON 写入运行目录的 ``input.json`` 并通过 stdin 交给脚本；
    只接受 JSON 值，不接受命令行拼接。
    """

    entrypoint: str
    params: Dict[str, Any] = {}
    employee: Optional[str] = None


class SkillApprovalRequest(BaseModel):
    """处理首次运行申请：``once`` 只放行本次，``always`` 记住（默认 90 天）。"""

    mode: str = "once"


# ---------------------------------------------------------------------- #
# 路由
# ---------------------------------------------------------------------- #
@router.get("")
def list_skills(
    principal: str = Depends(require_human_principal),
    q: str = Query("", max_length=500),
    category: str = Query("", max_length=100),
    source_tier: str = Query("", max_length=100),
) -> Dict[str, Any]:
    """技能清单：风险、所需权限、使用员工都在这里现算，不读缓存、不读死值。

    S3-3 技能库筛选：``q`` 关键词、``category`` 分类、``source_tier``
    来源分级，语义与 ``skill_library.filter_records`` 一致。
    """
    records = _read_or_503("list")
    if q or category or source_tier:
        from .skill_library import filter_records

        try:
            records = filter_records(
                records, q=q, category=category, source_tier=source_tier
            )
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_source_tier",
                        "message": "source_tier 只能是 own / official / "
                                   "third_party。"})
    capability_index, capability_error = _load_capability_index()
    assignments, assignment_error = _load_assignments(
        strict=False, principal=principal)
    bindings, bindings_error = _load_bindings(principal)
    items = [
        _evaluate(
            record,
            capability_index,
            capability_error,
            assignments,
            bindings=bindings,
            bindings_error=bindings_error,
        )
        for record in records
    ]
    return {
        "total": len(items),
        "enabled": sum(1 for item in items if item["enabled"]),
        "skills": items,
        "capability_catalog_error": capability_error,
        "assignments_error": assignment_error,
        "bindings_error": bindings_error,
    }


@router.get("/learning-stats")
def learning_stats(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """学习进化成效（V3 提前线）：自学草稿真实计数 + 统计判定。

    只回计数与判定，不摊草稿名单/内容。批准率判定走
    src.common.rate_judgement 唯一权威（Beta 后验），样本不足
    如实 insufficient，不冒充学习有效。
    """
    from ..common.rate_judgement import judge_rate

    records = _read_or_503("learning-stats")
    learned = [
        r for r in records
        if (r.get("metadata") or {}).get("origin") == "skill_learn"
        or r.get("source") == "learned"
    ]

    def _status(r: Dict[str, Any]) -> str:
        return str((r.get("metadata") or {}).get("status") or "")
    approved = sum(1 for r in learned if _status(r) == "approved")
    rejected = sum(1 for r in learned if _status(r) == "rejected")
    pending = sum(1 for r in learned if _status(r) == "draft")
    decided = approved + rejected
    return {
        "learned_total": len(learned),
        "approved": approved,
        "rejected": rejected,
        "pending": pending,
        "approval_judgement": judge_rate(approved, decided, 0.5),
    }


@router.get("/library/catalog")
def library_catalog(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """技能库目录面（S3-3）：本地目录里的可装包 + 安装/更新状态。

    数据源只有本地目录（``skill_library.catalog_dir``）与本机注册表，
    不连远程市场；``update_available`` 只在目录版本确实更高时出现。
    """
    from .skill_library import catalog_dir, catalog_with_install_state

    entries = catalog_with_install_state(_read_or_503("library"))
    return {
        "catalog_dir": catalog_dir(),
        "total": len(entries),
        "updates_available": sum(
            1 for e in entries if e.get("update_status") == "update_available"
        ),
        "packages": entries,
    }


@router.get("/library/categories")
def library_categories(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """技能库分类面：已装技能按分类聚合计数。"""
    from .skill_library import list_categories

    return {"categories": list_categories(_read_or_503("library"))}


@router.get("/library/usage")
def library_usage(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """技能库用量面：数据源是运行时审计日志，口径见 skill_library。"""
    from .skill_library import usage_stats

    return usage_stats()


class SkillLibraryInstallRequest(BaseModel):
    """一键安装：只给目录里的包名，路径由服务端按目录扫描结果定。"""

    name: str


@router.post("/library/install", status_code=201)
def library_install(
    payload: "SkillLibraryInstallRequest",
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """一键安装：从本地目录按名安装，走既有 install_from_path 通道。

    语义与其它安装面一致：装后未启用、首跑仍需审批；同名已装且目录
    版本更高时走升级通道（即「更新提醒」的一键更新）。
    """
    from .skill_library import catalog_with_install_state
    from .skill_packages import (
        SkillPackageError as _PkgErr,
        install_from_path as _install_path,
        upgrade_from_path as _upgrade_path,
    )

    entries = catalog_with_install_state(_read_or_503("library"))
    match = next(
        (
            e
            for e in entries
            if str(e.get("name") or "").casefold() == payload.name.strip().casefold()
        ),
        None,
    )
    if match is None:
        raise HTTPException(
            status_code=404,
            detail=f"本地技能库目录里没有名为「{payload.name}」的包。",
        )
    if match.get("error"):
        raise HTTPException(status_code=400, detail=str(match["error"]))
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            if match.get("update_status") == "update_available":
                result = _upgrade_path(
                    str(match["skill_id"]), str(match["path"]), principal="http"
                )
                result["action"] = "upgraded"
            elif match.get("installed"):
                raise HTTPException(
                    status_code=409,
                    detail=f"技能「{payload.name}」已安装且无更高版本可用。",
                )
            else:
                result = _install_path(str(match["path"]), principal="http")
                result["action"] = "installed"
    except _PkgErr as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@router.get("/chat-tools")
def list_chat_tools(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """聊天可调用的工具清单（0.4.6，5-4 一期；技能页透明化后带开关）。

    与上面“已安装技能包”清单是**同一页面的两栏**，不是两套“技能”概念：

    * 本接口：LLM 在对话里能直接调的内置工具（``make_tools`` 注册的全部
      工具 + 插件安全子集目录）。每一项都有开关（``enabled``），在
      ``POST /v1/skills/chat-tools/{tool_id}/enable|disable`` 操作，一次
      一个，没有批量启用；开关变化后下一句话起生效（注册闸 + 执行闸，
      见 ``src/ai/tools/kernel_tools.py`` 与 ``src/ai/tool_registry.py``）。
    * ``GET /v1/skills``：人手动安装/启用/运行的技能包（``/{id}/run``
      是人触发的执行面，需 Boss 授权；LLM 不能直接调包）。

    两栏共用同一张能力名（``capability``）：MCP 适配层按 capability 把
    聊天工具反向暴露出去，见 ``src/adapters/mcp/mcp_adapter.py``。
    """
    from src.ai.tools.kernel_tools import make_tools
    from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG
    from src.gateway.chat_tool_settings import grade_for, is_chat_tool_enabled

    tools = make_tools(principal, include_disabled=True)
    catalog = {entry["name"]: entry for entry in PLUGIN_TOOL_CATALOG}
    items = []
    for tool in tools:
        entry = catalog.get(tool.name) or {}
        grade = grade_for(tool.tool_id)
        items.append(
            {
                "tool_id": tool.tool_id,
                "name": tool.name,
                "description": tool.description,
                "capability": tool.capability,
                "risk": (tool.risk or "LOW").lower(),
                "source": entry.get("source", "src/ai/tools/kernel_tools.py:make_tools"),
                "source_kind": entry.get("source_kind") or grade["source_kind"],
                "permission": entry.get("permission", "内置聊天工具"),
                "permissions": entry.get("permissions") or grade["permissions"],
                "grade": grade["grade"],
                "confirm": entry.get("confirm") or grade["confirm"],
                "enabled": is_chat_tool_enabled(tool.tool_id),
                "available": entry.get("available", True),
                "unavailable_reason": entry.get("unavailable_reason"),
                "kind": "chat_tool",
            }
        )
    # 审过、刻意没接的也列出来（available=false + 原因），前端才能如实
    # 说“为什么没有二维码”，而不是让用户以为是漏了。
    wired = {tool.name for tool in tools}
    for entry in PLUGIN_TOOL_CATALOG:
        if entry["name"] in wired or entry.get("available", True):
            continue
        items.append(
            {
                "tool_id": str(entry["id"]),
                "name": str(entry["name"]),
                "description": str(entry["description"]),
                "capability": f"plugin.{entry['name']}",
                "risk": "low",
                "source": str(entry["source"]),
                "source_kind": str(entry.get("source_kind") or "plugin"),
                "permission": str(entry["permission"]),
                "permissions": list(entry.get("permissions") or []),
                "grade": str(entry.get("grade") or "B"),
                "confirm": str(entry.get("confirm") or "none"),
                # 未接线的工具没有可开关的登记，恒为关（前端放“暂未开放”区）。
                "enabled": False,
                "available": False,
                "unavailable_reason": entry.get("unavailable_reason"),
                "kind": "chat_tool",
            }
        )
    return {
        "total": len(items),
        "tools": items,
        "note": (
            "聊天工具每个都有开关（POST /v1/skills/chat-tools/{tool_id}/enable|disable，"
            "一次一个，没有批量启用）；开关变化后下一句话起生效；"
            "已安装技能包的启用/停用/运行见 GET /v1/skills 与 /{id}/run。"
        ),
    }


def _invalidate_chat_tool_cache() -> None:
    """开关变化后清掉按画像主体缓存的工具集（失败只记日志，不拦开关）。"""
    try:
        from src.ai.jarvis import invalidate_tool_cache

        invalidate_tool_cache()
    except Exception as exc:  # noqa: BLE001 - 缓存失效失败不能反噬开关本身
        logger.warning("chat tool cache invalidate failed: %s", exc)


@router.post("/chat-tools/{tool_id}/enable")
def enable_chat_tool(
    tool_id: str,
    payload: Optional[SkillEnableRequest] = None,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """启用一个聊天工具（一次一个，没有批量启用）。

    C 档（操控电脑 / 看屏幕）必须正式确认：``confirm=true`` 且
    ``acknowledge_risk`` 复述档位（``"C"``），否则 409。停用永远不需要确认。
    联网检索（``jarvis.web.search``）的开关本体在设置页的隐私设置里，
    这里只是同一个开关的另一处入口，不会做出第二套。
    """
    from src.gateway import chat_tool_settings as cts

    if tool_id not in cts.CHAT_TOOL_GRADES:
        raise HTTPException(status_code=404, detail=f"没有这个聊天工具「{tool_id}」。")
    grade = cts.grade_for(tool_id)
    if grade["confirm"] == "formal":
        request = payload or SkillEnableRequest()
        acknowledged = str(request.acknowledge_risk or "").strip().upper()
        if not request.confirm or acknowledged != str(grade["grade"]).upper():
            required_body = json.dumps(
                {"confirm": True, "acknowledge_risk": grade["grade"]},
                ensure_ascii=False,
            )
            raise HTTPException(
                status_code=409,
                detail=(
                    f"聊天工具「{tool_id}」是 C 档（操控电脑 / 看屏幕），"
                    f"启用前必须明确确认：请提交 {required_body}。本版不提供一键全开。"
                ),
            )
    previous = cts.set_chat_tool_enabled(tool_id, True)
    _invalidate_chat_tool_cache()
    append_audit(
        {
            "event": "chat_tool_enable",
            "skill_id": tool_id,
            "actor": principal,
            "grade": grade["grade"],
            "previous_enabled": previous,
            "enabled": True,
        }
    )
    logger.info("skills: chat tool enabled %s (grade=%s) by %s", tool_id, grade["grade"], principal)
    return {
        "tool_id": tool_id,
        "enabled": True,
        "previous_enabled": previous,
        "grade": grade["grade"],
        "confirm": grade["confirm"],
        "permissions": grade["permissions"],
        "source_kind": grade["source_kind"],
    }


@router.post("/chat-tools/{tool_id}/disable")
def disable_chat_tool(
    tool_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """停用一个聊天工具。停用永远不需要确认：收紧权限不该有摩擦。"""
    from src.gateway import chat_tool_settings as cts

    if tool_id not in cts.CHAT_TOOL_GRADES:
        raise HTTPException(status_code=404, detail=f"没有这个聊天工具「{tool_id}」。")
    grade = cts.grade_for(tool_id)
    previous = cts.set_chat_tool_enabled(tool_id, False)
    _invalidate_chat_tool_cache()
    append_audit(
        {
            "event": "chat_tool_disable",
            "skill_id": tool_id,
            "actor": principal,
            "grade": grade["grade"],
            "previous_enabled": previous,
            "enabled": False,
        }
    )
    logger.info("skills: chat tool disabled %s by %s", tool_id, principal)
    return {
        "tool_id": tool_id,
        "enabled": False,
        "previous_enabled": previous,
        "grade": grade["grade"],
        "confirm": grade["confirm"],
        "permissions": grade["permissions"],
        "source_kind": grade["source_kind"],
    }


@router.post("", status_code=201)
def create_skill(
    payload: SkillCreateRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """登记一个新技能（名称 + 说明）。

    新建技能不声明任何执行器能力，因此不会凭空获得执行权限；它的风险由服务端
    在读取时按"没有能力 → 低风险"判定，绝不从前端取值。
    """
    store = _store()
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            record = store.create(
                name=payload.name,
                description=payload.description,
                source="user",
            )
    except SkillConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    logger.info("skills: created %s by %s", record.get("id"), principal)
    return _evaluate_current(record, principal)


@router.post("/inspect")
async def inspect_skill(
    file: UploadFile = File(...),
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """安装前预览（V7）：解析包并摊开权限声明与依赖核对结果，**不安装**。

    给 Boss 在点"安装"之前看清楚：这个包是谁写的、声明要哪些权限、有没有
    可执行入口、依赖的技能装没装。预览不落盘、不建记录、不产生任何授权。
    """
    filename = (file.filename or "").strip()
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ("zip", "md", "json"):
        raise HTTPException(
            status_code=415,
            detail=(
                "技能预览接受 .zip（技能包）、.md（Agent Skills）或 .json（技能清单）"
                f"（收到「{filename or '未命名文件'}」）。"
            ),
        )
    limit = await _run_skill_blocking(lambda: _upload_read_limit(suffix))
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(status_code=413, detail=f"「{filename}」超过预览上限，已拒绝。")
    if not raw:
        raise HTTPException(status_code=400, detail="技能文件是空的。")

    def _inspect_sync():
        try:
            return _inspect_skill_upload(filename, raw)
        except SkillPackageError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return await _run_skill_blocking(_inspect_sync)


def _share_signer():
    return load_or_create_signer(
        os.path.join(data_root(), "skill-share-signer.pem"))


def _reject_share_package_via_plain_path(raw: bytes) -> None:
    """分享包只能走验签导入，旧 import/upgrade 入口不许绕过验签直装。"""
    if is_share_package(raw):
        raise HTTPException(
            status_code=400,
            detail="这是技能分享包，请用「导入分享包」验签后安装，不能直接导入。",
        )


@router.post("/share/import", status_code=201)
async def import_share_package(
    file: UploadFile = File(...),
    space_id: str = Form(...),
    trusted_fingerprint: str = Form(default=""),
    confirm_permissions: bool = Form(default=False),
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """导入签名分享包：Space 门 → 验哈希/签名/受信指纹 → 既有安装路径。

    装后仍为「未启用」，脚本首跑仍需 Boss 单独授权（审批不绕过）；
    跨 Space、篡改、未受信签名者一律拒绝整包。
    """
    await _run_skill_blocking(
        lambda: require_visible_space_actor(context, space_id))
    filename = (file.filename or "").strip()
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=415, detail="技能分享包只接受 .zip。")
    limit = await _run_skill_blocking(lambda: _upload_read_limit("zip"))
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(status_code=413, detail="分享包超过安装上限，已拒绝。")

    def _import_share_sync():
        trusted = {signer_fingerprint(_share_signer().public_key())}
        if trusted_fingerprint.strip():
            trusted.add(trusted_fingerprint.strip().lower())
        try:
            verified = verify_share_package(
                raw,
                expected_space_id=space_id,
                trusted_fingerprints=trusted,
                max_total_bytes=package_limits(space_id)["max_total_bytes"],
            )
        except SkillShareError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except SkillPackageCoreError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        try:
            with stage_upload(filename, verified.inner_zip, space_id) as staged:
                spec = parse_upload(staged.manifest_name, staged.read_text())
                signed_perms = list(
                    (verified.manifest.get("permission_manifest") or {}).get(
                        "permissions") or [])
                if sorted(spec.permissions) != sorted(signed_perms):
                    raise HTTPException(
                        status_code=400,
                        detail="分享包内技能声明的权限与签名清单不一致，拒绝导入。",
                    )
                result = _install_parsed(
                    spec,
                    staged,
                    principal=principal,
                    origin=f"share:{filename}",
                    overwrite=False,
                    confirm_permissions=confirm_permissions,
                )
        except McpConfigDetected as exc:
            raise HTTPException(status_code=415, detail=str(exc)) from exc
        except SkillImportError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except SkillInstallError as exc:
            raise HTTPException(
                status_code=int(getattr(exc, "status", 400) or 400),
                detail=str(exc),
            ) from exc
        result["share"] = {
            "space_id": space_id,
            "version": verified.manifest.get("version"),
            "package_digest": verified.manifest.get("package_digest"),
            "signer_fingerprint": verified.manifest["signer"]["fingerprint"],
            "permission_manifest": verified.manifest.get("permission_manifest") or {},
        }
        return result

    return await _run_skill_blocking(_import_share_sync)


@router.post("/import", status_code=201)
async def import_skill(
    file: UploadFile = File(...),
    confirm_permissions: bool = Form(default=False),
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """从技能包安装：``.zip`` / ``.md`` / ``.json``。

    zip 走 ``skill_install`` 的安全解包：路径穿越、符号链接、盘符、``..``、
    可执行文件、条目数/单文件/总量超限一律**拒绝整包**；先解到临时目录校验，
    通过后才整体移入 ``<data>/skills/<skill_id>``，失败回滚到安装前状态。

    导入的技能一律落为「未启用」，且脚本**不会**因为安装了就能跑：第一次运行
    还需要 Boss 单独授权。
    """
    filename = (file.filename or "").strip()
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ("zip", "md", "json"):
        raise HTTPException(
            status_code=415,
            detail=(
                "技能安装接受 .zip（技能包）、.md（Agent Skills）或 .json（技能清单）"
                f"（收到「{filename or '未命名文件'}」）。"
            ),
        )

    limit = await _run_skill_blocking(lambda: _upload_read_limit(suffix))
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(
            status_code=413,
            detail=(
                f"「{filename}」超过 {limit // (1024 * 1024) if limit > _IMPORT_LIMIT_BYTES else limit // 1024}"
                f" {'MB' if limit > _IMPORT_LIMIT_BYTES else 'KiB'} 上限，已拒绝安装。"
            ),
        )
    if not raw:
        raise HTTPException(status_code=400, detail="技能文件是空的。")

    def _import_sync():
        _reject_share_package_via_plain_path(raw)

        try:
            with stage_upload(filename, raw) as staged:
                text = staged.read_text()
                if suffix != "zip" and not text.strip():
                    raise HTTPException(status_code=400, detail="技能文件是空的。")
                try:
                    spec = parse_upload(staged.manifest_name, text)
                except McpConfigDetected as exc:
                    raise HTTPException(status_code=415, detail=str(exc)) from exc
                except SkillImportError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc
                materialize = suffix == "zip" or bool((spec.runtime or {}).get("entrypoints"))
                return _install_parsed(
                    spec,
                    staged if materialize else None,
                    principal=principal,
                    origin=filename,
                    overwrite=False,
                    confirm_permissions=confirm_permissions,
                )
        except SkillInstallError as exc:
            raise HTTPException(
                status_code=int(getattr(exc, "status", 400) or 400),
                detail=str(exc),
            ) from exc

    return await _run_skill_blocking(_import_sync)


def _install_parsed(
    spec: ImportedSkill,
    staged: Any,
    *,
    principal: str,
    origin: str,
    overwrite: bool,
    confirm_permissions: bool = False,
) -> Dict[str, Any]:
    """把解析结果落成技能记录（必要时连技能包一起落盘）。"""
    try:
        capabilities = normalize_capabilities(spec.capabilities)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    # V7：包声明的技能依赖必须先核对，缺失/版本不足直接拒绝，不半装。
    dep_problems = dependency_problems(spec.dependencies, _store())
    if dep_problems:
        raise HTTPException(
            status_code=400,
            detail="依赖未满足，已拒绝安装：" + "；".join(dep_problems),
        )
    perm_problems = approval_problems(
        spec.permission_manifest, confirmed=confirm_permissions)
    if perm_problems:
        raise HTTPException(status_code=400, detail="；".join(perm_problems))
    try:
        enforce_skill_guard(
            spec, staged, confirm_permissions=confirm_permissions)
    except SkillPackageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    capability_index, _ = _load_capability_index()
    missing = [cap for cap in capabilities if cap not in capability_index]
    risk = "low" if not missing else "unknown"
    if not missing:
        for capability in capabilities:
            risk = _max_risk(risk, str(capability_index[capability]["risk"]))

    files = list(staged.files) if staged is not None else list(spec.files)
    store = _store()
    record: Optional[Dict[str, Any]] = None
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            record = store.create(
                name=spec.name,
                description=spec.description,
                source="imported",
                version=spec.version,
                author=spec.author,
                dependencies=spec.dependencies,
                capabilities=capabilities,
                declared_permissions=spec.permissions,
                permission_manifest=dict(spec.permission_manifest or {}),
                declared_risk=spec.declared_risk,
                content=spec.content,
                origin=origin,
                enabled=False,
                fmt=spec.format,
                license=spec.license,
                allowed_tools=spec.allowed_tools,
                metadata=spec.metadata,
                raw_frontmatter=spec.raw_frontmatter,
                has_scripts=spec.has_scripts,
                script_refs=spec.script_refs,
                files=files,
                name_source=spec.name_source,
                import_report=spec.import_report,
                execution_allowed=spec.execution_allowed,
                source_tier=resolve_source_tier(spec.source_tier, record_source="imported"),
                category=spec.category,
            )
        skill_id = str(record.get("id") or "")
        if staged is not None:
            entrypoints = list((spec.runtime or {}).get("entrypoints") or [])
            staged.finalize(entrypoints)
            install_dir = staged.commit(skill_id, overwrite=overwrite)
            runtime = {
                "limits": dict((spec.runtime or {}).get("limits") or {}),
                "entrypoints": entrypoints,
            }
            SkillRuntime().save_package(
                skill_id,
                {
                    "skill_id": skill_id,
                    "install_dir": install_dir,
                    "origin": origin,
                    "format": spec.format,
                    "package_hash": staged.package_hash,
                    "files": staged.hashes,
                    "runtime": runtime,
                    "installed_at": record.get("updated_at") or record.get("created_at"),
                },
            )
    except SkillConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except SkillInstallError as exc:
        if record is not None:
            _rollback_record(store, str(record.get("id") or ""))
        raise HTTPException(
            status_code=int(getattr(exc, "status", 400) or 400),
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        if record is not None:
            _rollback_record(store, str(record.get("id") or ""))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    assignments, _ = _load_assignments(strict=False, principal=principal)
    bindings, bindings_error = _load_bindings(principal)
    logger.info(
        "skills: installed %s from %s by %s (format=%s, risk=%s, runtime=%s)",
        record.get("id"),
        origin,
        principal,
        spec.format,
        risk,
        bool((spec.runtime or {}).get("entrypoints")),
    )
    payload = _evaluate(
        record,
        capability_index,
        None,
        assignments,
        bindings=bindings,
        bindings_error=bindings_error,
    )
    if staged is not None and payload["runtime"]["declared"]:
        payload["import_note"] = (
            "安装完成，技能仍为「未启用」。启用后第一次运行脚本时，"
            "还需要你单独点一次确认；确认后可按需记住该入口。"
        )
    elif spec.has_scripts:
        payload["import_note"] = (
            "安装完成，但清单里没有 runtime.entrypoints，脚本不会被运行；"
            "正文仍会作为资料注入已绑定的员工。"
        )
    else:
        payload["import_note"] = "安装完成，技能仍为「未启用」：请检查导入报告后手动启用。"
    return payload


def _rollback_record(store: SkillStore, skill_id: str) -> None:
    """安装包失败时把刚建的技能记录删掉，避免留下半装好的技能。

    判定唯一权威 skill_packages._rollback_record（backend-five22）。
    """
    _rollback_record_impl(store, skill_id, label="skills")


@router.post("/install/local", status_code=201)
def install_local(
    payload: "SkillLocalInstallRequest",
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """从本机路径安装（目录 / .zip / .md / .json）。

    Windows 没法用浏览器上传一个目录，所以目录安装走这个接口；路径必须由
    Boss 自己在界面上填，服务端不做任何路径猜测。
    """
    try:
        with stage_path(payload.path) as staged:
            text = staged.read_text()
            try:
                spec = parse_upload(os.path.basename(staged.main_file), text)
            except McpConfigDetected as exc:
                raise HTTPException(status_code=415, detail=str(exc)) from exc
            except SkillImportError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            return _install_parsed(
                spec,
                staged,
                principal=principal,
                origin=payload.path,
                overwrite=False,
            )
    except SkillInstallError as exc:
        raise HTTPException(
            status_code=int(getattr(exc, "status", 400) or 400),
            detail=str(exc),
        ) from exc


@router.patch("/{skill_id}")
def update_skill(
    skill_id: str,
    payload: SkillUpdateRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """改名称 / 说明。能力、风险、来源与占用关系不可通过本接口篡改。"""
    if payload.name is None and payload.description is None:
        raise HTTPException(status_code=400, detail="没有需要修改的字段。")
    if payload.name is not None:
        # 依赖声明按技能名引用：改名与删除同理，被依赖时不许静默断链。
        current = _get_or_404(skill_id)
        old_name = str(current.get("name") or "")
        if payload.name.strip().casefold() != old_name.strip().casefold():
            dependents = find_dependents(
                old_name, _store(), exclude_skill_id=skill_id)
            if dependents:
                names = "、".join(
                    str(row.get("name") or "") for row in dependents)
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"技能「{old_name}」被这些技能声明为依赖：{names}。"
                        "改名会断开它们的依赖，请先卸载或升级它们，再改名。"
                    ),
                )
    store = _store()
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            record = store.update(
                skill_id, name=payload.name, description=payload.description
            )
    except SkillNotFound:
        raise HTTPException(status_code=404, detail=f"没有找到技能「{skill_id}」。")
    except SkillConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return _evaluate_current(record, principal)


@router.delete("/{skill_id}")
def delete_skill(
    skill_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """删除技能。**有员工真实绑定时返回 409 并点名**，不静默级联删除。"""
    record = _get_or_404(skill_id)
    bindings, bindings_error = _load_bindings()
    if bindings is None:
        # 读不出绑定关系时宁可不删：静默删除可能把员工正在用的技能抽走。
        raise HTTPException(
            status_code=503,
            detail=(
                "读取员工绑定情况失败，为避免误删正在被员工使用的技能，"
                f"本次删除没有执行（{bindings_error}）。"
            ),
        )
    in_use = sorted(
        {
            str(row.get("employee") or "").strip()
            for row in bindings
            if str(row.get("skill_id") or "") == skill_id
            and str(row.get("employee") or "").strip()
        }
    )
    if in_use:
        raise HTTPException(
            status_code=409,
            detail=(
                f"技能「{record.get('name')}」仍绑定 {len(in_use)} 位员工："
                f"{'、'.join(in_use)}。请先在技能中心解除绑定，"
                "或先停用该技能，再删除。"
            ),
        )
    # V7：被别的技能声明为依赖时同样不许静默删除，点名依赖方。
    dependents = find_dependents(
        str(record.get("name") or ""), _store(), exclude_skill_id=skill_id
    )
    if dependents:
        names = "、".join(str(row.get("name") or "") for row in dependents)
        raise HTTPException(
            status_code=409,
            detail=(
                f"技能「{record.get('name')}」被这些技能声明为依赖：{names}。"
                "请先卸载或升级它们，再删除本技能。"
            ),
        )
    store = _store()
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            removed = store.delete(skill_id)
    except SkillNotFound:
        raise HTTPException(status_code=404, detail=f"没有找到技能「{skill_id}」。")
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    try:
        _binding_store().remove_skill(skill_id)
    except SkillBindingError as exc:
        # 技能已删、绑定残留：必须如实说，否则下次列表会指向不存在的技能。
        logger.error("skills: binding cleanup failed for %s: %s", skill_id, exc)
    # 清掉已安装的技能包与登记；删失败只记日志，不让用户以为记录还在。
    if not uninstall(skill_id):
        logger.warning("skills: package dir for %s not removed (absent or locked)", skill_id)
    try:
        SkillRuntime().remove_package(skill_id)
        SkillApprovalStore().revoke_all(skill_id=skill_id, revoked_by=principal)
    except Exception:  # noqa: BLE001 - 清理尽力而为
        logger.exception("skills: runtime cleanup failed for %s", skill_id)
    logger.info("skills: deleted %s by %s", skill_id, principal)
    return {"deleted": True, "skill_id": removed.get("id"), "name": removed.get("name")}


@router.get("/bindings")
def list_bindings(
    employee: Optional[str] = None,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """全部绑定（可按员工过滤）。读不出来时 503，不返回空表假装没绑定。"""
    bindings, error = _load_bindings(principal)
    if bindings is None:
        raise HTTPException(status_code=503, detail=error or "技能绑定表读取失败。")
    target = str(employee or "").strip().casefold()
    rows = bindings
    if target:
        rows = [
            row
            for row in bindings
            if str(row.get("employee") or "").strip().casefold() == target
        ]
    return {"total": len(rows), "bindings": rows}


@router.get("/{skill_id}/bindings")
def list_skill_bindings(
    skill_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    _get_or_404(skill_id)
    bindings, error = _load_bindings(principal)
    if bindings is None:
        raise HTTPException(status_code=503, detail=error or "技能绑定表读取失败。")
    rows = [
        row for row in bindings if str(row.get("skill_id") or "") == skill_id
    ]
    return {"skill_id": skill_id, "total": len(rows), "bindings": rows}


@router.post("/{skill_id}/bind", status_code=201)
def bind_skill(
    skill_id: str,
    payload: SkillBindRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """把技能绑定给一位真实员工（幂等）。"""
    record = _get_or_404(skill_id)
    employee = str(payload.employee or "").strip()
    if not employee:
        raise HTTPException(status_code=400, detail="employee 不能为空。")
    employee_id = ""
    try:
        from src.ai.employee_store import EmployeeStore

        summaries = EmployeeStore().list_summaries()
        known = {str(row.get("name") or "") for row in summaries}
        by_id = {
            str(row.get("employee_id") or ""): str(row.get("name") or "")
            for row in summaries
            if str(row.get("employee_id") or "")
        }
    except Exception as exc:  # noqa: BLE001 - 读不到员工库时不能假装员工存在
        raise HTTPException(
            status_code=503,
            detail="员工库暂时不可用，无法核对绑定对象。",
        ) from exc
    if employee in by_id:
        # 按不可变 Agent ID 绑定：名字只作展示，id 是关联键。
        employee_id = employee
        employee = by_id[employee]
    elif employee in known:
        employee_id = next(
            (
                str(row.get("employee_id") or "")
                for row in summaries
                if str(row.get("name") or "") == employee
            ),
            "",
        )
    else:
        raise HTTPException(
            status_code=404,
            detail=f"本机没有名为「{employee}」的员工，未建立绑定。",
        )
    # 十七批写门：绑了 Space 的员工，非成员（含祖先/被移出 owner）
    # 不可 bind——中性 404 与员工不存在同形，零副作用。
    from .space_guard import agent_space_member_ok, principal_is_root

    if not agent_space_member_ok(
            principal, employee_id or employee,
            is_root=principal_is_root(principal)):
        raise HTTPException(
            status_code=404,
            detail=f"本机没有名为「{employee}」的员工，未建立绑定。",
        )
    try:
        binding = _binding_store().bind(
            skill_id=skill_id,
            employee=employee,
            actor=principal,
            employee_id=employee_id,
        )
    except SkillBindingConflict as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkillBindingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    logger.info(
        "skills: bound %s -> %s by %s", skill_id, employee, principal
    )
    capability_index, capability_error = _load_capability_index()
    assignments, _ = _load_assignments(strict=False, principal=principal)
    bindings, bindings_error = _load_bindings(principal)
    return {
        "binding": binding,
        "skill": _evaluate(
            record,
            capability_index,
            capability_error,
            assignments,
            bindings=bindings,
            bindings_error=bindings_error,
        ),
    }


@router.delete("/{skill_id}/bind/{employee}")
def unbind_skill(
    skill_id: str,
    employee: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    _get_or_404(skill_id)
    # 十七批写门：同 bind，非成员不可解绑 Space 员工，中性 404。
    from .space_guard import agent_space_member_ok, principal_is_root

    agent_id = _employee_name_to_id().get(employee, employee)
    if not agent_space_member_ok(
            principal, agent_id, is_root=principal_is_root(principal)):
        raise HTTPException(
            status_code=404,
            detail=f"技能「{skill_id}」没有绑定员工「{employee}」。")
    try:
        removed = _binding_store().unbind(skill_id=skill_id, employee=employee)
    except SkillBindingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if removed is None:
        raise HTTPException(
            status_code=404,
            detail=f"技能「{skill_id}」没有绑定员工「{employee}」。",
        )
    logger.info("skills: unbound %s -/-> %s by %s", skill_id, employee, principal)
    return {"unbound": True, "binding": removed}


@router.post("/{skill_id}/rating")
def rate_skill(skill_id: str, payload: SkillRatingRequest,
               principal: str = Depends(require_write_principal)) -> Dict[str, Any]:
    """E6 513/514: local rating + comment, persisted in skill metadata."""
    if payload.stars < 1 or payload.stars > 5:
        raise HTTPException(status_code=422, detail="评分只能是 1 到 5 星")
    _get_or_404(skill_id)
    import datetime as _dt
    review = {"stars": payload.stars, "comment": payload.comment.strip()[:500],
              "by": principal, "at": _dt.datetime.now(_dt.timezone.utc).isoformat()}
    try:
        # 锁内读-追加-写：并发评分不互相覆盖（旧实现锁外读整表再写回丢更新）。
        updated = _store().append_metadata_list(
            skill_id, "e6_reviews", review, keep=100)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return _evaluate_current(updated, principal)


@router.post("/{skill_id}/test")
def test_skill(
    skill_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """核对技能声明的能力在本机是否真的注册且可用。

    这是**真实校验**（读执行器目录 + 状态），不是跑一段演示脚本：没声明能力的
    技能返回 ``passed=null`` 并说明"没有可验证的执行面"，绝不返回"通过"。
    """
    record = _get_or_404(skill_id)
    view = _runtime_view(record)
    if view["declared"]:
        return _test_runtime(skill_id, view)
    capabilities = [str(c) for c in (record.get("capabilities") or [])]
    capability_index, capability_error = _load_capability_index()
    if capability_error:
        return {
            "skill_id": skill_id,
            "passed": None,
            "detail": f"本机能力目录读取失败，无法核对所需能力（{capability_error}）。",
            "checked_capabilities": [],
            "missing_capabilities": [],
        }
    if not capabilities:
        return {
            "skill_id": skill_id,
            "passed": None,
            "detail": (
                "该技能没有声明任何执行器能力，本机没有可验证的执行面；"
                "它目前只是一条名称 + 说明的登记记录。"
            ),
            "checked_capabilities": [],
            "missing_capabilities": [],
        }
    missing = [cap for cap in capabilities if cap not in capability_index]
    if missing:
        return {
            "skill_id": skill_id,
            "passed": False,
            "detail": (
                "本机没有注册这些能力：" + "、".join(missing) + "，技能无法按要求执行。"
            ),
            "checked_capabilities": capabilities,
            "missing_capabilities": missing,
        }
    risks = "、".join(
        f"{cap}({_RISK_LABEL.get(str(capability_index[cap]['risk']), '未知')})"
        for cap in capabilities
    )
    return {
        "skill_id": skill_id,
        "passed": True,
        "detail": f"{len(capabilities)} 项所需能力均已注册且处于可用状态：{risks}。",
        "checked_capabilities": capabilities,
        "missing_capabilities": [],
    }


@router.post("/{skill_id}/enable")
def enable_skill(
    skill_id: str,
    payload: Optional[SkillEnableRequest] = None,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """启用技能。

    高危与风险未知的技能必须显式确认：``confirm=true`` 且 ``acknowledge_risk``
    复述当前风险档位（``high`` / ``unknown``）。**刻意没有批量启用接口** ——
    不允许一键把所有技能打开。
    """
    record = _get_or_404(skill_id)
    evaluated = _evaluate_current(record, principal)
    risk = str(evaluated["risk"])
    request = payload or SkillEnableRequest()
    if risk in _CONFIRM_REQUIRED:
        acknowledged = str(request.acknowledge_risk or "").strip().lower()
        if not request.confirm or acknowledged != risk:
            required_body = json.dumps(
                {"confirm": True, "acknowledge_risk": risk}, ensure_ascii=False
            )
            raise HTTPException(
                status_code=409,
                detail=(
                    f"技能「{record.get('name')}」的风险为「{_RISK_LABEL[risk]}」，"
                    f"启用前必须明确确认：请提交 {required_body}。本版不提供一键全开。"
                ),
            )
    # 技能启用门：黄金回归 blocked 时拒绝启用（无基线未验放行登记）。
    golden = enforce_golden_gate("启用技能")
    was_enabled = parse_bool(record.get("enabled"))
    store = _store()
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            updated = store.set_enabled(skill_id, True)
    except SkillNotFound:
        raise HTTPException(status_code=404, detail=f"没有找到技能「{skill_id}」。")
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    append_audit(
        {
            "event": "skill_enable",
            "skill_id": skill_id,
            "actor": principal,
            "risk": risk,
            "previous_enabled": was_enabled,
            "enabled": True,
            "golden_gate": golden.to_dict(),
        }
    )
    logger.info("skills: enabled %s (risk=%s) by %s", skill_id, risk, principal)
    # 启用集变了：聊天工具描述里列出的可用技能要刷新（下一句话起生效）。
    _invalidate_chat_tool_cache()
    return _evaluate_current(updated, principal)


@router.post("/{skill_id}/disable")
def disable_skill(
    skill_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """停用技能。停用永远不需要确认：收紧权限不该有摩擦。"""
    record = _get_or_404(skill_id)
    was_enabled = parse_bool(record.get("enabled"))
    store = _store()
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            updated = store.set_enabled(skill_id, False)
    except SkillNotFound:
        raise HTTPException(status_code=404, detail=f"没有找到技能「{skill_id}」。")
    except SkillStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    append_audit(
        {
            "event": "skill_disable",
            "skill_id": skill_id,
            "actor": principal,
            "previous_enabled": was_enabled,
            "enabled": False,
        }
    )
    logger.info("skills: disabled %s by %s", skill_id, principal)
    # 启用集变了：聊天工具描述里列出的可用技能要刷新（下一句话起生效）。
    _invalidate_chat_tool_cache()
    return _evaluate_current(updated, principal)


# ---------------------------------------------------------------------- #
# 自我学习写技能（七家合并 P2，Hermes 式学习循环的安全边界版）
# F 线草稿链：校验 → 待审队列 → 审批链待办 → Hughes 批准注册/拒绝留痕
# （src/gateway/skill_draft_chain.py；flag JARVIS_SKILL_DRAFT_CHAIN_ENABLED
# 默认开、显式关时回旧直批队列行为）
# ---------------------------------------------------------------------- #
class SkillLearnDraftRequest(BaseModel):
    task_title: str = ""
    result_text: str = ""
    role: str = ""
    plan_id: str = ""
    task_id: str = ""
    #: 对话/任务直接产出的 SKILL.md 全文（带 frontmatter）；给了就按
    #: Hermes 格式校验走，不再从 task_title/result_text 提炼。
    skill_markdown: str = ""
    employee_id: str = ""
    source_session_id: str = ""
    source_request_id: str = ""


@router.post("/learn/drafts", status_code=201)
def create_learn_draft(
    payload: SkillLearnDraftRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """产出 Skill 草稿：校验 → 待审队列 → 审批中心待办（默认关、调不到）。

    两种产出：任务提炼（task_title+result_text，只提炼做法不抄原文/Key）
    或 SKILL.md 全文（skill_markdown）。格式/重名校验未过拒收 422；
    D 级/安全扫描命中进队列标 blocked、永不可批；未批准绝不生效，
    Hughes 在审批中心批准后注册为可用 Skill（员工默认可用可关）。
    """
    from src.ai.skill_learn import build_skill_draft, classify_draft
    from src.gateway.skill_draft_chain import (
        SkillDraftValidationError,
        submit_chain_draft,
    )

    markdown = (payload.skill_markdown or "").strip()
    if markdown:
        slug = ""
        description = ""
        body = markdown
        try:
            from src.integrations.hermes.skill_draft import parse_skill_markdown

            slug, description, body = parse_skill_markdown(markdown)
        except Exception:  # noqa: BLE001 - 格式错误由链校验统一拒收留痕
            slug, description, body = "", "", markdown
        draft = {
            "name": slug or "未命名草稿",
            "slug": slug,
            "description": description,
            "content": markdown if markdown.endswith("\n") else markdown + "\n",
            "grade": classify_draft(body),
            "role": (payload.role or "").strip(),
            "plan_id": (payload.plan_id or "").strip(),
            "task_id": (payload.task_id or "").strip(),
            "employee_id": (payload.employee_id or "").strip(),
            "source_session_id": (payload.source_session_id or "").strip(),
            "source_request_id": (payload.source_request_id or "").strip(),
        }
    else:
        if not (payload.task_title or "").strip():
            raise HTTPException(
                status_code=422, detail="任务标题不能为空（草稿要写清从哪次任务来）"
            )
        if not (payload.result_text or "").strip():
            raise HTTPException(
                status_code=422, detail="任务结果为空，提炼不出做法（不编一个假做法）"
            )
        draft = build_skill_draft(
            task_title=payload.task_title.strip(),
            result_text=payload.result_text,
            role=(payload.role or "").strip(),
            plan_id=(payload.plan_id or "").strip(),
            task_id=(payload.task_id or "").strip(),
        )
        draft["employee_id"] = (payload.employee_id or "").strip()
        draft["source_session_id"] = (payload.source_session_id or "").strip()
        draft["source_request_id"] = (payload.source_request_id or "").strip()
    store = _store()
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            record = submit_chain_draft(
                store,
                draft,
                submitted_by=principal,
                owner_account_id=principal,
            )
    except SkillDraftValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SkillConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (ValueError, SkillStoreError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    logger.info(
        "skills: learned draft %s (grade=%s, validation=%s, approval=%s) by %s",
        record.get("id"),
        (record.get("metadata") or {}).get("grade"),
        (record.get("metadata") or {}).get("validation_status"),
        (record.get("metadata") or {}).get("approval_id"),
        principal,
    )
    return _evaluate_current(record, principal)


@router.get("/learn/drafts")
def list_learn_drafts(
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """审核队列：全部自写草稿（待审核 + 已批 + 已拒，含校验/审批状态）。

    每条带 content_preview（草稿全文前 6000 字 + 是否截断）供审核
    预览——Hughes 批准前要看得见自己在批什么；本端点 admin 专属，
    通用技能列表仍不带 content。
    """
    from src.ai.skill_learn import list_drafts

    rows = []
    for record in list_drafts(_store()):
        row = _evaluate_current(record, principal)
        content = str(record.get("content") or "")
        row["content_preview"] = content[:6000]
        row["content_truncated"] = len(content) > 6000
        rows.append(row)
    return {"drafts": rows}


def _decide_learn_draft(skill_id: str, decision: str, principal: str) -> Dict[str, Any]:
    """Hughes 决定草稿：有待批审批卡走决定漏斗（与审批中心同一条链，
    hook 注册/留痕）；无卡（flag 关/建卡失败/卡过期/blocked）走 admin
    直批并审计。D 级/风险命中两条路都硬拒，绝不生效。"""
    from src.ai.skill_learn import approve_draft, reject_draft
    from src.gateway.skill_store import SkillNotFound

    store = _store()
    try:
        record = store.get(skill_id)
    except SkillNotFound:
        raise HTTPException(status_code=404, detail=f"没有找到技能「{skill_id}」。")
    metadata = record.get("metadata") or {}
    approval_id = str(metadata.get("approval_id") or "")
    if approval_id and metadata.get("approval_status") == "pending":
        try:
            from src.workflow.engine import get_workflow_runtime
            from src.workflow.store import get_workflow_store

            card = get_workflow_store().get_approval(approval_id)
            if card is not None and card.get("status") == "pending":
                with bind_request_principal(
                    principal, kind="human", source="http-request"
                ):
                    result = get_workflow_runtime().apply_approval_decision(
                        approval_id,
                        decision=decision,
                        decided_by=principal,
                        comment="技能页决定",
                    )
                if result.get("skill_draft_error"):
                    raise HTTPException(
                        status_code=503,
                        detail=(
                            "审批已记录，但草稿注册失败（技能未生效，可重试）："
                            + str(result["skill_draft_error"])
                        ),
                    )
                return store.get(skill_id)
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001 - 漏斗故障如实报，不假装已批
            raise HTTPException(
                status_code=int(getattr(exc, "status_code", 503) or 503),
                detail=str(getattr(exc, "message", "") or exc),
            ) from exc
    try:
        with bind_request_principal(principal, kind="human", source="http-request"):
            if decision == "approved":
                updated = approve_draft(store, skill_id, principal)
            else:
                updated = reject_draft(store, skill_id, principal)
    except SkillNotFound:
        raise HTTPException(status_code=404, detail=f"没有找到技能「{skill_id}」。")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    store.set_metadata(skill_id, {"approval_status": decision})
    append_audit(
        {
            "event": "skill_learn_approve" if decision == "approved"
            else "skill_learn_reject",
            "skill_id": skill_id,
            "actor": principal,
            "grade": (updated.get("metadata") or {}).get("grade"),
            "via": "direct",
        }
    )
    _invalidate_chat_tool_cache()
    return store.get(skill_id)


@router.post("/learn/{skill_id}/approve")
def approve_learn_draft(
    skill_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Hughes 点批准：注册为可用 Skill（员工默认可用可关）；D 级永不上线。"""
    # 草稿批准即技能上线：黄金回归 blocked 时拒绝（无基线未验放行登记）。
    enforce_golden_gate("批准技能草稿")
    updated = _decide_learn_draft(skill_id, "approved", principal)
    logger.info("skills: learned draft %s approved by %s", skill_id, principal)
    return _evaluate_current(updated, principal)


@router.post("/learn/{skill_id}/reject")
def reject_learn_draft(
    skill_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Hughes 点拒绝：草稿留痕（不删除，不断审计链），永不启用。"""
    updated = _decide_learn_draft(skill_id, "rejected", principal)
    logger.info("skills: learned draft %s rejected by %s", skill_id, principal)
    return _evaluate_current(updated, principal)


# ---------------------------------------------------------------------- #
# 脚本运行时：检查 / 运行 / 授权 / 审计 / 导出
# ---------------------------------------------------------------------- #
def _test_runtime(skill_id: str, view: Dict[str, Any]) -> Dict[str, Any]:
    """核对已安装脚本：解释器在不在、文件在不在、哈希和安装时是否一致。

    只做静态核对，**不执行脚本**；真正的执行必须走 ``/{id}/run`` 并由 Boss 授权。
    """
    root = installed_dir(skill_id)
    package = SkillRuntime().package(skill_id) or {}
    files = dict(package.get("files") or {})
    if not root:
        return {
            "skill_id": skill_id,
            "passed": False,
            "detail": "技能声明了脚本入口，但本机没有已安装的包目录，请重新安装。",
            "entrypoints": [],
        }
    checks: List[Dict[str, Any]] = []
    passed = True
    for entry in view["entrypoints"]:
        interpreter = str(entry.get("interpreter") or "")
        rel = str(entry.get("script") or "")
        exe = resolve_interpreter(interpreter)
        path = os.path.join(root, *rel.split("/"))
        exists = os.path.isfile(path)
        digest = sha256_file(path) if exists else ""
        intact = bool(digest) and digest == str(files.get(rel) or "")
        ok = bool(exe) and exists and intact
        passed = passed and ok
        if not exe:
            reason = f"本机没有可用的 {interpreter} 解释器"
        elif not exists:
            reason = "脚本文件不存在"
        elif not intact:
            reason = "脚本与安装时记录的哈希不一致（可能被改动）"
        else:
            reason = "可以运行；首次运行仍需授权"
        checks.append(
            {
                "id": entry.get("id"),
                "interpreter": interpreter,
                "interpreter_path": exe or "",
                "script": rel,
                "exists": exists,
                "script_sha256": digest,
                "hash_matches": intact,
                "passed": ok,
                "detail": reason,
            }
        )
    return {
        "skill_id": skill_id,
        "passed": passed,
        "detail": (
            "脚本入口静态核对通过；这是「受限执行」，不是沙箱（读和网络拦不住）。"
            if passed
            else "有脚本入口未通过静态核对，见 entrypoints。"
        ),
        "entrypoints": checks,
    }


@router.get("/{skill_id}/files")
def list_skill_files(
    skill_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """已安装包的文件清单与哈希。没安装包时返回空清单并说明。"""
    _get_or_404(skill_id)
    package = SkillRuntime().package(skill_id) or {}
    files = package.get("files") or {}
    return {
        "skill_id": skill_id,
        "installed": bool(installed_dir(skill_id)),
        "package_hash": package.get("package_hash") or "",
        "installed_at": package.get("installed_at") or "",
        "origin": package.get("origin") or "",
        "files": [
            {"path": rel, "sha256": digest}
            for rel, digest in sorted(files.items())
        ],
    }


@router.get("/{skill_id}/export")
def export_skill(
    skill_id: str,
    space_id: str = Query(...),
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Response:
    """导出签名分享包（绑 Space）：清单含逐文件 sha256 + Ed25519 签名。

    无签名 zip 导出已删除；分享包只能导入到同一 Space，且导入方须
    受信本机签名者指纹（响应头 X-Jarvis-Signer-Fingerprint 带外核对）。
    """
    require_visible_space_actor(context, space_id)
    record = _get_or_404(skill_id)
    import datetime as _dt

    try:
        signer = _share_signer()
        blob = build_share_package(
            read_installed_files(skill_id, space_id),
            skill_id=skill_id,
            name=str(record.get("name") or skill_id),
            # SKILL.md 的 version 是可选字段：未声明版本的已安装技能
            # 同样能导出，清单里如实记 0.0.0（未版本化）；声明了非法
            # 版本仍由 build_share_package 拒绝，不静默改写。
            version=str(record.get("version") or "").strip() or "0.0.0",
            space_id=space_id,
            signer=signer,
            exported_at=_dt.datetime.now(_dt.timezone.utc).isoformat(),
            permission_manifest=(
                dict(record.get("permission_manifest") or {})
                or {"actions": list(record.get("declared_permissions") or [])}
            ),
        )
    except SkillShareError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkillInstallError as exc:
        raise HTTPException(
            status_code=int(getattr(exc, "status", 404) or 404),
            detail=str(exc),
        ) from exc
    return Response(
        content=blob,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{skill_id}.share.zip"',
            "X-Jarvis-Signer-Fingerprint": signer_fingerprint(signer.public_key()),
            "X-Jarvis-Space-Id": space_id,
        },
    )


@router.post("/{skill_id}/upgrade", status_code=200)
async def upgrade_skill(
    skill_id: str,
    file: UploadFile = File(...),
    confirm_permissions: bool = Form(default=False),
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """用新包覆盖同一个技能（保留技能 id 与员工绑定）。

    失败时回滚到升级前的包目录 —— 不会留下"半新半旧"的技能。升级后包的哈希
    会变，之前"记住的授权"自动失效，第一次运行需要重新确认。
    """
    record = await _run_skill_blocking(lambda: _get_or_404(skill_id))
    filename = (file.filename or "").strip()
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ("zip", "md", "json"):
        raise HTTPException(
            status_code=415,
            detail=f"升级只接受 .zip / .md / .json（收到「{filename or '未命名文件'}」）。",
        )
    limit = await _run_skill_blocking(lambda: _upload_read_limit(suffix))
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(status_code=413, detail=f"「{filename}」超过安装上限，已拒绝。")

    def _upgrade_sync():
        _reject_share_package_via_plain_path(raw)
        try:
            with stage_upload(filename, raw) as staged:
                try:
                    # V7 修复：原先传上传文件名（pkg.zip），parse_upload 按后缀
                    # 分派会把 zip 包误判为不支持格式——zip 升级此前实际不可用。
                    # 与 import 一致，传暂存区的清单名。
                    spec = parse_upload(staged.manifest_name, staged.read_text())
                except McpConfigDetected as exc:
                    raise HTTPException(status_code=415, detail=str(exc)) from exc
                except SkillImportError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc
                # V7：升级同样先核对新版依赖，并校验包名与技能一致（换错包不许装）。
                if str(spec.name or "").casefold() != str(
                    record.get("name") or ""
                ).casefold():
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"升级包的名字是「{spec.name}」，与技能「{record.get('name')}」"
                            "不一致；升级只能换同一个技能的新版本。"
                        ),
                    )
                dep_problems = dependency_problems(
                    spec.dependencies, _store(), exclude_skill_id=skill_id
                )
                if dep_problems:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "新版依赖未满足，已拒绝升级（旧版保持不变）："
                            + "；".join(dep_problems)
                        ),
                    )
                perm_problems = approval_problems(
                    spec.permission_manifest, confirmed=confirm_permissions)
                if perm_problems:
                    raise HTTPException(
                        status_code=400,
                        detail="；".join(perm_problems) + "（旧版保持不变）",
                    )
                try:
                    enforce_skill_guard(
                        spec, staged, confirm_permissions=confirm_permissions)
                except SkillPackageError as exc:
                    raise HTTPException(
                        status_code=400,
                        detail=str(exc) + "（旧版保持不变）",
                    ) from exc
                entrypoints = list((spec.runtime or {}).get("entrypoints") or [])
                staged.finalize(entrypoints)
                install_dir = staged.commit(skill_id, overwrite=True)
                SkillRuntime().save_package(
                    skill_id,
                    {
                        "skill_id": skill_id,
                        "install_dir": install_dir,
                        "origin": filename,
                        "format": spec.format,
                        "package_hash": staged.package_hash,
                        "files": staged.hashes,
                        "runtime": {
                            "limits": dict((spec.runtime or {}).get("limits") or {}),
                            "entrypoints": entrypoints,
                        },
                        "installed_at": record.get("updated_at") or record.get("created_at"),
                    },
                )
                # V7：注册表里的版本/作者/依赖跟着新包走，否则列表显示旧版本。
                _store().update_package_fields(
                    skill_id,
                    version=spec.version,
                    author=spec.author,
                    dependencies=spec.dependencies,
                    description=spec.description,
                    source_tier=resolve_source_tier(spec.source_tier, record_source="imported"),
                    category=spec.category,
                    declared_permissions=list(spec.permissions),
                    permission_manifest=dict(spec.permission_manifest or {}),
                )
        except SkillInstallError as exc:
            raise HTTPException(
                status_code=int(getattr(exc, "status", 400) or 400),
                detail=str(exc),
            ) from exc
        logger.info("skills: upgraded %s from %s by %s", skill_id, filename, principal)
        payload = _evaluate_current(_get_or_404(skill_id), principal)
        payload["upgrade_note"] = (
            "升级完成，包哈希已变化：之前记住的运行授权自动失效，下次运行需要重新确认。"
        )
        return payload

    return await _run_skill_blocking(_upgrade_sync)


@router.post("/{skill_id}/run")
def run_skill(
    skill_id: str,
    payload: SkillRunRequest,
    principal: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """运行一个脚本入口。

    没授权时返回 ``202 + state=pending_approval``，由 Boss 调
    ``/v1/skills/approvals/{approval_id}/approve`` 后才真正执行。
    输出会同时写进运行记录，并由 ``skill_prompt`` 注入已绑定员工的上下文。
    """
    record = _get_or_404(skill_id)
    entrypoint = str(payload.entrypoint or "").strip()
    if not entrypoint:
        raise HTTPException(status_code=400, detail="entrypoint 不能为空。")
    try:
        state, body = SkillRuntime().run(
            record=record,
            entrypoint_id=entrypoint,
            params=dict(payload.params or {}),
            requester=principal,
            employee=payload.employee,
        )
    except SkillRunRefused as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except SkillRuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    logger.info("skills: run %s/%s -> %s by %s", skill_id, entrypoint, state, principal)
    if state == "pending_approval":
        return {
            "state": state,
            "skill_id": skill_id,
            "approval": {
                "approval_id": body.get("approval_id"),
                "skill_name": body.get("skill_name"),
                "entrypoint": body.get("entrypoint"),
                "interpreter": body.get("interpreter"),
                "script": body.get("script"),
                "network": parse_bool(body.get("network")),
                "limits": body.get("limits") or {},
                "requested_at": body.get("requested_at"),
            },
            "notice": (
                "首次运行需要你确认。确认前不会启动任何进程。"
                "注意：这是受限执行，不是沙箱，读文件与联网拦不住。"
            ),
        }
    return {"state": state, "skill_id": skill_id, "run": _public_run(body)}


def _public_run(result: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "run_id": result.get("run_id"),
        "skill_id": result.get("skill_id"),
        "entrypoint_id": result.get("entrypoint_id"),
        "status": result.get("status"),
        "exit_code": result.get("exit_code"),
        "timed_out": result.get("timed_out"),
        "duration_ms": result.get("duration_ms"),
        "peak_memory_bytes": result.get("peak_memory_bytes"),
        "cpu_ms": result.get("cpu_ms"),
        "isolation": result.get("isolation"),
        "limits": result.get("limits") or {},
        "summary": result.get("summary") or "",
        "result": result.get("result"),
        "stdout": result.get("stdout") or "",
        "stderr": result.get("stderr") or "",
        "truncated_bytes": result.get("truncated_bytes") or 0,
        "finished_at": result.get("finished_at"),
    }


@router.get("/runs/{run_id}")
def get_run(
    run_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    result = read_run(run_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"没有找到运行记录「{run_id}」。")
    return _public_run(result)


@router.get("/{skill_id}/approvals")
def list_approvals(
    skill_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """列出待确认的申请与已记住的授权（可在这里逐条清除）。"""
    _get_or_404(skill_id)
    store = SkillApprovalStore()
    remembered = [
        {
            "approval_id": row.get("approval_id"),
            "entrypoint": row.get("entrypoint"),
            "script": row.get("script"),
            "mode": row.get("mode"),
            "approved_by": row.get("approved_by"),
            "approved_at": row.get("approved_at"),
            "expires_at": row.get("expires_at"),
        }
        for row in store.remembered(skill_id)
    ]
    pending = [
        {
            "approval_id": row.get("approval_id"),
            "entrypoint": row.get("entrypoint"),
            "script": row.get("script"),
            "requested_by": row.get("requested_by"),
            "requested_at": row.get("requested_at"),
        }
        for row in store.pending(skill_id)
    ]
    return {"skill_id": skill_id, "remembered": remembered, "pending": pending}


@router.post("/approvals/{approval_id}/approve")
def approve_run(
    approval_id: str,
    payload: Optional[SkillApprovalRequest] = None,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """批准一次运行申请。``mode=once`` 只放行这次；``always`` 记住（90 天）。"""
    request = payload or SkillApprovalRequest()
    try:
        row = SkillApprovalStore().approve(
            approval_id, mode=request.mode, approved_by=principal
        )
    except SkillRunRefused as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    logger.info(
        "skills: approval %s for %s mode=%s by %s",
        approval_id,
        row.get("skill_id"),
        row.get("mode"),
        principal,
    )
    return {
        "approved": True,
        "approval": {
            "approval_id": row.get("approval_id"),
            "skill_id": row.get("skill_id"),
            "entrypoint": row.get("entrypoint"),
            "mode": row.get("mode"),
            "expires_at": row.get("expires_at"),
        },
        "next": "请再点一次运行；这次会真的执行脚本。",
    }


@router.post("/approvals/{approval_id}/reject")
def reject_run(
    approval_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    try:
        row = SkillApprovalStore().reject(approval_id, rejected_by=principal)
    except SkillRunRefused as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"rejected": True, "approval_id": row.get("approval_id")}


@router.delete("/approvals/{approval_id}")
def revoke_approval(
    approval_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """清除一条"记住的授权"：之后该入口再次运行需要重新确认。"""
    try:
        row = SkillApprovalStore().revoke(approval_id, revoked_by=principal)
    except SkillRunRefused as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    logger.info("skills: revoked approval %s by %s", approval_id, principal)
    return {"revoked": True, "approval_id": row.get("approval_id")}


@router.delete("/{skill_id}/approvals")
def revoke_skill_approvals(
    skill_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """一次清掉某个技能所有"记住的授权"。"""
    cleared = SkillApprovalStore().revoke_all(skill_id=skill_id, revoked_by=principal)
    logger.info("skills: revoked %d approvals for %s by %s", cleared, skill_id, principal)
    return {"revoked": cleared, "skill_id": skill_id}


@router.get("/{skill_id}/audit")
def get_audit(
    skill_id: str,
    limit: int = Query(50, ge=1, le=500),
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    try:
        rows = read_audit(skill_id, limit=limit)
    except Exception as exc:  # noqa: BLE001 - 审计读不出来要如实说
        raise HTTPException(
            status_code=503, detail="读取审计记录失败。"
        ) from exc
    return {"skill_id": skill_id, "total": len(rows), "events": rows}
