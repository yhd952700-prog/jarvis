"""技能包生命周期服务层（大升级第二季 V7：技能包生态）。

为什么有这一层
--------------
技能包的落盘安全在 ``skill_install``、清单解析在 ``skill_import``、注册表在
``skill_store``、运行在 ``skill_runtime``——这些在 V7 之前就都在，HTTP 面
（``skills.py``）也齐。但有三件事没有：

1. **安装前预览**：以前只有"装"和"不装"，没有"先把包的权限声明摊开看"。
2. **依赖核对**：清单能声明依赖别的技能（V7 包格式新增 ``author`` /
   ``dependencies``），但安装时没人核对，缺依赖也照装，运行时才炸。
3. **聊天可达**：HTTP 面齐全不等于聊天能管——聊天工具以前只有 ``run_skill``，
   装/卸/升级/列表都得开技能页。这一层就是给聊天工具与 HTTP 预览端点共用的
   服务面，生命周期语义只写一份。

安全口径（与既有层一致，不另起炉灶）
------------------------------------
* 安装的技能一律「未启用」落盘；脚本第一次运行仍须 Boss 在审批流里授权
  （``skill_runtime`` 的既有语义，本层不碰）。
* 包声明的权限只是**声明**：展示给 Boss 看、记进注册表，不产生任何实际
  权限；实际能跑什么仍由 ``runtime.entrypoints`` + 首次授权决定。包内代码
  没有任何路径能绕过审批提权——本层不新增执行入口。
* 依赖缺失/版本不足 → **拒绝安装并点名**，绝不半装；卸载被别的技能依赖的
  技能 → **拒绝并点名依赖方**，绝不静默把依赖方抽空（与删除时绑定 409 同理）。
* 本层不写日志记录任何 Key/令牌（它根本不接触凭据）。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .skill_import import (
    ImportedSkill,
    McpConfigDetected,
    SkillImportError,
    parse_upload,
    resolve_source_tier,
    version_satisfies,
)
from .skill_install import (
    SkillInstallError,
    StagedPackage,
    stage_path,
    stage_upload,
    uninstall as _uninstall_dir,
)
from .skill_manifest import approval_problems, manifest_from_declared
from .skill_runtime import SkillApprovalStore, SkillRuntime
from .skill_store import SkillConflict, SkillNotFound, SkillStore
from src.common.bool_value import parse_bool
from src.common.uninstall_value import uninstall_skill_id, uninstall_text

logger = logging.getLogger(__name__)


class SkillPackageError(ValueError):
    """生命周期操作被拒绝。消息面向用户，必须能直接展示。"""


# ---------------------------------------------------------------------- #
# 依赖核对
# ---------------------------------------------------------------------- #
def _dependency_judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import skill_dependency as contract

    return contract.judge(method, contract.GLOBAL_SPACE, params)


def _record_facts(
    records: list[Any],
    exclude_skill_id: str,
    errors: list[BaseException],
) -> Any:
    """已登记技能的 typed facts：id/name 等值 token 与转换错误
    重放位。技能名原文不进 IPC；排除/匹配判定归 TS 核心。"""
    def _ref(exc: BaseException) -> int:
        errors.append(exc)
        return len(errors) - 1

    tokens: dict[Any, int] = {}

    def _token(key: Any) -> int:
        try:
            if key not in tokens:
                tokens[key] = len(tokens)
            return tokens[key]
        except TypeError:
            return -2

    exclude_present = bool(exclude_skill_id)
    exclude_token = _token(("id", exclude_skill_id))
    facts: list[dict[str, Any]] = []
    for record in records:
        fact: dict[str, Any] = {
            "id_ref": None, "id_token": -1, "name_ref": None,
            "name_token": -1, "version_present": False,
        }
        try:
            fact["id_token"] = _token(
                ("id", str(record.get("id") or "")))
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            fact["id_ref"] = _ref(exc)
            facts.append(fact)
            continue
        try:
            fact["name_token"] = _token(
                ("name", str(record.get("name") or "").casefold()))
        except BaseException as exc:  # noqa: BLE001
            fact["name_ref"] = _ref(exc)
        facts.append(fact)
    return facts, exclude_present, exclude_token, _token, _ref


def _check_dependencies(
    dependencies: list[dict[str, str]],
    store: SkillStore,
    *,
    exclude_skill_id: str = "",
) -> Any:
    """依赖状态判定归 TS 核心（dual-engine 143A）；本适配器只
    提取 typed facts（等值 token、约束存在布尔、packaging
    版本探针三态）并本地回填技能名/版本/说明文案。"""
    errors: list[BaseException] = []

    def _ref(exc: BaseException) -> int:
        errors.append(exc)
        return len(errors) - 1

    records: list[Any] = []
    records_iter_ref = None
    iterator = iter(store.list_records())
    while True:
        try:
            records.append(next(iterator))
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            records_iter_ref = _ref(exc)
            break
    record_facts, exclude_present, exclude_token, _token, _ = (
        _record_facts(records, exclude_skill_id, errors))

    deps_bool_ref = None
    deps_iter_ref = None
    try:
        deps_raw = dependencies or []
    except BaseException as exc:  # noqa: BLE001
        deps_bool_ref = _ref(exc)
        deps_raw = []
    dep_facts: list[dict[str, Any]] = []
    local: list[dict[str, Any]] = []
    if deps_bool_ref is None:
        dep_iter = None
        try:
            dep_iter = iter(deps_raw)
        except BaseException as exc:  # noqa: BLE001
            deps_iter_ref = _ref(exc)
        while dep_iter is not None:
            try:
                dep = next(dep_iter)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                deps_iter_ref = _ref(exc)
                break
            fact: dict[str, Any] = {
                "conv_ref": None, "casefold_ref": None, "name_token": -1,
                "constraint_present": False, "version_ref": None,
                "version_ok": None,
            }
            entry: dict[str, Any] = {
                "name": "", "constraint": "", "installed_version": "",
            }
            try:
                entry["name"] = str(dep.get("name") or "").strip()
                entry["constraint"] = str(
                    dep.get("version") or "").strip()
            except BaseException as exc:  # noqa: BLE001
                fact["conv_ref"] = _ref(exc)
                dep_facts.append(fact)
                local.append(entry)
                continue
            fact["constraint_present"] = bool(entry["constraint"])
            try:
                fact["name_token"] = _token(
                    ("name", entry["name"].casefold()))
            except BaseException as exc:  # noqa: BLE001
                fact["casefold_ref"] = _ref(exc)
                dep_facts.append(fact)
                local.append(entry)
                continue
            # packaging 版本探针需要已登记版本：按等值 token
            # 探针定位（末条胜出与 TS 判定同口径），状态判定
            # 本身只在 TS。记录转换错误时 TS 先重放，探针结果
            # 不会被用。
            found = -1
            for idx, record_fact in enumerate(record_facts):
                if record_fact["id_ref"] is not None:
                    continue
                if exclude_present and (
                        record_fact["id_token"] == exclude_token):
                    continue
                if record_fact["name_ref"] is not None:
                    continue
                if record_fact["name_token"] == fact["name_token"]:
                    found = idx
            if found >= 0:
                try:
                    entry["installed_version"] = str(
                        records[found].get("version") or "")
                    if fact["constraint_present"]:
                        fact["version_ok"] = version_satisfies(
                            entry["installed_version"],
                            entry["constraint"])
                except BaseException as exc:  # noqa: BLE001
                    fact["version_ref"] = _ref(exc)
            dep_facts.append(fact)
            local.append(entry)

    verdict = _dependency_judge("check", {
        "exclude_present": exclude_present,
        "exclude_token": exclude_token,
        "records": record_facts,
        "records_iter_ref": records_iter_ref,
        "deps_bool_ref": deps_bool_ref,
        "deps_iter_ref": deps_iter_ref,
        "deps": dep_facts,
    })
    # dependency-check-b: verdict backfill judged against the
    # staged facts; garbage fails closed, never reads as no
    # problem for a missing dependency.
    from src.common.dependency_value import check_verdict_or_none
    from src.dual_engine import skill_dependency as _contract

    verdict = check_verdict_or_none(
        verdict, dep_facts, record_facts,
        exclude_present, exclude_token,
        [records_iter_ref, deps_bool_ref, deps_iter_ref])
    if verdict is None:
        raise _contract.SkillDependencyContractError(
            "skill dependency verdict unavailable")
    if verdict.get("outcome") == "replay":
        raise errors[verdict["ref"]]
    rows: list[dict[str, Any]] = []
    problems: list[str] = []
    for row_fact, entry in zip(verdict.get("rows") or [], local, strict=False):
        name = entry["name"]
        constraint = entry["constraint"]
        installed = entry["installed_version"]
        note_kind = row_fact.get("note_kind")
        if note_kind == "missing":
            note = f"依赖的技能「{name}」还没有安装。"
        elif note_kind == "satisfied_no_constraint":
            note = f"已安装（版本 {installed or '未标版本'}）。"
        elif note_kind == "satisfied":
            note = f"已安装版本 {installed}，满足 {constraint}。"
        elif note_kind == "unmet":
            note = (
                f"已安装版本 {installed or '未标版本'}，"
                f"不满足要求的 {constraint}。")
        else:
            note = (
                f"已安装版本 {installed or '未标版本'} "
                f"无法与要求 {constraint} 比较，按不满足处理。")
        row: dict[str, Any] = {"name": name, "requires": constraint}
        if row_fact.get("found_index", -1) >= 0:
            row["installed_version"] = installed
        row["status"] = row_fact.get("status")
        row["note"] = note
        rows.append(row)
        if row_fact.get("problem"):
            problems.append(note)
    return rows, problems


def check_dependencies(
    dependencies: list[dict[str, str]],
    store: SkillStore,
    *,
    exclude_skill_id: str = "",
) -> list[dict[str, Any]]:
    """逐条核对依赖声明，返回每条的状态（不抛错，调用方决定怎么呈现）。

    status: ``satisfied`` / ``missing``（没装）/ ``version_unmet``（装了但
    版本不足或版本无法比较）。核对口径是**已登记**的技能（含未启用）：
    依赖的是"装没装"，不是"启没启用"。判定唯一权威在 TS 核心
    （dual-engine 143A）；核心不可用 fail-closed 抛错。
    """
    rows, _problems = _check_dependencies(
        dependencies, store, exclude_skill_id=exclude_skill_id)
    return rows


def dependency_problems(
    dependencies: list[dict[str, str]],
    store: SkillStore,
    *,
    exclude_skill_id: str = "",
) -> list[str]:
    """依赖核对里不满足的条目说明；空列表 = 全部满足。"""
    _rows, problems = _check_dependencies(
        dependencies, store, exclude_skill_id=exclude_skill_id)
    return problems


def find_dependents(
    skill_name: str,
    store: SkillStore,
    *,
    exclude_skill_id: str = "",
) -> list[dict[str, Any]]:
    """哪些已登记技能声明依赖 ``skill_name``（卸载守卫用）。

    匹配判定唯一权威在 TS 核心（dual-engine 143A）；本适配器
    只提取等值 token 并本地回填技能 id/名，原文不进 IPC。
    核心不可用 fail-closed 抛错，绝不静默放行卸载。
    """
    errors: list[BaseException] = []

    def _ref(exc: BaseException) -> int:
        errors.append(exc)
        return len(errors) - 1

    tokens: dict[Any, int] = {}

    def _token(key: Any) -> int:
        try:
            if key not in tokens:
                tokens[key] = len(tokens)
            return tokens[key]
        except TypeError:
            return -2

    target_ref = None
    target_token = -1
    try:
        target_token = _token(
            ("name", str(skill_name or "").casefold()))
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        target_ref = _ref(exc)

    records: list[Any] = []
    records_iter_ref = None
    iterator = iter(store.list_records())
    while True:
        try:
            records.append(next(iterator))
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001
            records_iter_ref = _ref(exc)
            break

    exclude_present = bool(exclude_skill_id)
    exclude_token = _token(("id", exclude_skill_id))
    record_facts: list[dict[str, Any]] = []
    local: list[dict[str, Any]] = []
    for record in records:
        fact: dict[str, Any] = {
            "id_ref": None, "id_token": -1, "deps_ref": None,
            "deps_iter_ref": None, "refill_ref": None, "deps": [],
        }
        entry: dict[str, Any] = {"skill_id": None, "name": None}
        try:
            fact["id_token"] = _token(
                ("id", str(record.get("id") or "")))
        except BaseException as exc:  # noqa: BLE001
            fact["id_ref"] = _ref(exc)
            record_facts.append(fact)
            local.append(entry)
            continue
        try:
            deps_raw = record.get("dependencies") or []
        except BaseException as exc:  # noqa: BLE001
            fact["deps_ref"] = _ref(exc)
            deps_raw = []
        if fact["deps_ref"] is None:
            dep_iter = None
            try:
                dep_iter = iter(deps_raw)
            except BaseException as exc:  # noqa: BLE001
                fact["deps_iter_ref"] = _ref(exc)
            while dep_iter is not None:
                try:
                    dep = next(dep_iter)
                except StopIteration:
                    break
                except BaseException as exc:  # noqa: BLE001
                    fact["deps_iter_ref"] = _ref(exc)
                    break
                dep_fact: dict[str, Any] = {
                    "conv_ref": None, "name_token": -1}
                try:
                    dep_fact["name_token"] = _token(
                        ("name",
                         str(dep.get("name") or "").casefold()))
                except BaseException as exc:  # noqa: BLE001
                    dep_fact["conv_ref"] = _ref(exc)
                fact["deps"].append(dep_fact)
        try:
            entry["skill_id"] = record.get("id")
            entry["name"] = record.get("name")
        except BaseException as exc:  # noqa: BLE001
            fact["refill_ref"] = _ref(exc)
        record_facts.append(fact)
        local.append(entry)

    verdict = _dependency_judge("dependents", {
        "target_ref": target_ref,
        "target_token": target_token,
        "exclude_present": exclude_present,
        "exclude_token": exclude_token,
        "records": record_facts,
        "records_iter_ref": records_iter_ref,
    })
    # dependency-check-b: verdict backfill judged against the
    # staged facts; garbage fails closed, never silently
    # allows uninstalling a depended-on skill.
    from src.common.dependency_value import dependents_verdict_or_none
    from src.dual_engine import skill_dependency as _contract

    verdict = dependents_verdict_or_none(
        verdict, record_facts, target_token,
        exclude_present, exclude_token,
        [target_ref, records_iter_ref])
    if verdict is None:
        raise _contract.SkillDependencyContractError(
            "skill dependency verdict unavailable")
    if verdict.get("outcome") == "replay":
        raise errors[verdict["ref"]]
    return [local[i] for i in verdict.get("indices") or []]


# ---------------------------------------------------------------------- #
# Hermes skills_guard 安装防护（tier1-e）：全包文件扫描 + 信任策略。
# 包自声明的 source_tier 是自报身份，绝不作信任依据——导入包一律按
# community 扫：dangerous 硬拦（confirm 也不能放行），caution 须
# confirm_permissions（审批确认）才放行，safe 放行。扫描器不可用
# fail-closed 拒装，绝不 fail-open。
# ---------------------------------------------------------------------- #


def _guard_scan(spec: ImportedSkill, staged: Optional[StagedPackage]):
    from src.integrations.hermes.skills_guard import (
        scan_staged_package,
        scan_text_package,
    )

    if staged is not None:
        return scan_staged_package(staged.root, name=spec.name)
    return scan_text_package(spec.name, spec.content or "")


def skills_guard_payload(
    spec: ImportedSkill, staged: Optional[StagedPackage]
) -> Dict[str, Any]:
    """Preview payload; scanner failure is shown, never hidden as clean."""
    try:
        from src.integrations.hermes.skills_guard import scan_result_payload

        return scan_result_payload(_guard_scan(spec, staged))
    except Exception as exc:  # noqa: BLE001 - honest unavailable state
        return {"verdict": "unavailable", "trust_level": "community",
                "findings": [], "summary": f"技能安全扫描不可用：{exc}"}


def enforce_skill_guard(
    spec: ImportedSkill,
    staged: Optional[StagedPackage],
    *,
    confirm_permissions: bool = False,
) -> Dict[str, Any]:
    """Install gate. Raises SkillPackageError when policy blocks."""
    try:
        from src.integrations.hermes.skills_guard import (
            scan_result_payload,
            should_allow_install,
        )

        result = _guard_scan(spec, staged)
    except SkillPackageError:
        raise
    except Exception as exc:  # noqa: BLE001 - fail closed
        raise SkillPackageError(
            f"技能安全扫描不可用，已拒绝安装：{exc}") from exc
    allowed, reason = should_allow_install(
        result, force=confirm_permissions is True)
    payload = scan_result_payload(result)
    if allowed is not True:
        top = "; ".join(
            f"{f['pattern_id']}({f['file']}:{f['line']})"
            for f in payload["findings"][:5])
        hint = ("危险 verdict 不可确认放行，请移除危险内容后重试。"
                if result.verdict == "dangerous"
                else "确认权限后可放行 caution。")
        raise SkillPackageError(
            f"技能安全扫描拦截安装：{reason} {top}。{hint}")
    return payload


# ---------------------------------------------------------------------- #
# 预览（安装前展示权限声明）
# ---------------------------------------------------------------------- #
def declaration_summary(
    spec: ImportedSkill,
    staged: Optional[StagedPackage],
    store: SkillStore,
    *,
    exclude_skill_id: str = "",
) -> Dict[str, Any]:
    """把一个已解析的包收敛成"安装前给 Boss 看的声明页"。

    只读：不落盘、不建记录。``permissions`` 是包**声明**的权限面
    （declared permissions + capabilities + allowed-tools），展示口径与
    注册表一致；它不等于实际授权，实际执行仍走运行期审批。
    """
    entrypoints = list((spec.runtime or {}).get("entrypoints") or [])
    deps = check_dependencies(
        spec.dependencies, store, exclude_skill_id=exclude_skill_id
    )
    files = list(staged.files) if staged is not None else list(spec.files)
    summary: Dict[str, Any] = {
        "name": spec.name,
        "version": spec.version,
        "author": spec.author,
        "description": spec.description,
        "license": spec.license,
        "format": spec.format,
        # S3-3：来源分级在安装前就如实摊开（未声明按第三方呈现）。
        "source_tier": resolve_source_tier(
            spec.source_tier, record_source="imported"
        ),
        "source_tier_declared": spec.source_tier or "",
        "category": spec.category,
        "permissions": {
            "declared": list(spec.permissions),
            "manifest": dict(spec.permission_manifest or {}),
            "requires_approval": list(
                (spec.permission_manifest or {}).get("requires_approval") or []),
            "capabilities": list(spec.capabilities),
            "allowed_tools": list(spec.allowed_tools),
            "declared_risk": spec.declared_risk,
        },
        "entrypoints": [
            {
                "id": str(entry.get("id") or ""),
                "script": str(entry.get("script") or ""),
                "interpreter": str(entry.get("interpreter") or ""),
            }
            for entry in entrypoints
            if isinstance(entry, dict)
        ],
        "dependencies": deps,
        "dependencies_satisfied": all(
            row["status"] == "satisfied" for row in deps
        ),
        "files": files,
        "package_hash": staged.package_hash if staged is not None else "",
        "has_scripts": bool(spec.has_scripts),
        "execution_note": (
            "安装后技能默认未启用；脚本第一次运行还要在审批里单独确认，"
            "声明的权限不会自动变成实际权限。"
            if entrypoints
            else "这个包没有声明可执行入口，安装后只作为资料使用，不会运行代码。"
        ),
        "import_report": list(spec.import_report),
    }
    # Hermes skill_draft scan (flag JARVIS_HERMES_SKILL_DRAFT_ENABLED,
    # default ON since core fusion 2026-12-19): the install preview
    # also carries the Hermes risk scan of
    # the skill document (pipe-to-shell / destructive-rm / secret-read /
    # privilege-escalation / dynamic-exec / instruction-injection) so the
    # approver sees it before installing. Advisory only: findings never
    # block or allow installation by themselves (existing declared-risk
    # and approval gates decide); rollback = explicit 0/false/no/off.
    # F-soak hardening: fail open (findings field absent) on any port
    # error, including import failure -- the preview must never break
    # because an advisory scan did.
    try:
        from src.integrations.hermes.skill_draft import (
            scan_skill_text,
            skill_draft_enabled,
        )

        if skill_draft_enabled():
            summary["hermes_risk_findings"] = list(
                scan_skill_text(spec.content or "")
            )
    except Exception:  # noqa: BLE001 - advisory port; preview stands
        summary.pop("hermes_risk_findings", None)
    # tier1-e: full-package Hermes skills_guard verdict for the approver.
    summary["skills_guard"] = skills_guard_payload(spec, staged)
    return summary


def _parse_staged(staged: StagedPackage, manifest_name: str) -> ImportedSkill:
    try:
        return parse_upload(manifest_name, staged.read_text())
    except McpConfigDetected:
        raise
    except SkillImportError:
        raise


def inspect_upload(filename: str, data: bytes) -> Dict[str, Any]:
    """预览一个上传的包（zip/md/json）：只解析与核对，不安装。"""
    store = SkillStore()
    try:
        with stage_upload(filename, data) as staged:
            spec = _parse_staged(staged, staged.manifest_name)
            return declaration_summary(spec, staged, store)
    except (SkillInstallError, SkillImportError) as exc:
        raise SkillPackageError(str(exc)) from exc


def inspect_path(path: str) -> Dict[str, Any]:
    """预览一个本机路径的包（目录/zip/md/json）：只解析与核对，不安装。"""
    store = SkillStore()
    try:
        with stage_path(path) as staged:
            spec = _parse_staged(staged, staged.manifest_name)
            return declaration_summary(spec, staged, store)
    except (SkillInstallError, SkillImportError) as exc:
        raise SkillPackageError(str(exc)) from exc


# ---------------------------------------------------------------------- #
# 安装 / 升级 / 卸载 / 列表
# ---------------------------------------------------------------------- #
def _install_parsed(
    spec: ImportedSkill,
    staged: Optional[StagedPackage],
    *,
    principal: str,
    origin: str,
    confirm_permissions: bool = False,
    guard_staged: Optional[StagedPackage] = None,
) -> Dict[str, Any]:
    """与 HTTP ``_install_parsed`` 同语义的落盘（聊天面用，不抛 HTTP 异常）。

    顺序刻意与 HTTP 面一致：先核对依赖 → 建记录（未启用）→ 包落盘 →
    登记运行包；中途失败回滚记录，绝不留半装技能。
    """
    store = SkillStore()
    problems = dependency_problems(spec.dependencies, store)
    if problems:
        raise SkillPackageError(
            "依赖未满足，已拒绝安装：" + "；".join(problems)
        )
    perm_problems = approval_problems(
        spec.permission_manifest, confirmed=confirm_permissions)
    if perm_problems:
        raise SkillPackageError("；".join(perm_problems))
    enforce_skill_guard(
        spec, guard_staged if guard_staged is not None else staged,
        confirm_permissions=confirm_permissions)
    record: Optional[Dict[str, Any]] = None
    try:
        record = store.create(
            name=spec.name,
            description=spec.description,
            source="imported",
            version=spec.version,
            author=spec.author,
            dependencies=spec.dependencies,
            capabilities=list(spec.capabilities),
            declared_permissions=list(spec.permissions),
            permission_manifest=dict(spec.permission_manifest or {}),
            declared_risk=spec.declared_risk,
            content=spec.content,
            origin=origin,
            enabled=False,
            fmt=spec.format,
            license=spec.license,
            allowed_tools=list(spec.allowed_tools),
            metadata=spec.metadata,
            raw_frontmatter=spec.raw_frontmatter,
            has_scripts=spec.has_scripts,
            script_refs=spec.script_refs,
            files=list(staged.files) if staged is not None else list(spec.files),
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
            install_dir = staged.commit(skill_id, overwrite=False)
            SkillRuntime().save_package(
                skill_id,
                {
                    "skill_id": skill_id,
                    "install_dir": install_dir,
                    "origin": origin,
                    "format": spec.format,
                    "package_hash": staged.package_hash,
                    "files": staged.hashes,
                    "runtime": {
                        "limits": dict((spec.runtime or {}).get("limits") or {}),
                        "entrypoints": entrypoints,
                    },
                    "installed_at": record.get("updated_at")
                    or record.get("created_at"),
                },
            )
    except SkillConflict as exc:
        raise SkillPackageError(str(exc)) from exc
    except (SkillInstallError, ValueError) as exc:
        if record is not None:
            _rollback_record(store, str(record.get("id") or ""))
        raise SkillPackageError(str(exc)) from exc
    logger.info(
        "skill_packages: installed %s from %s by %s",
        record.get("id"),
        origin,
        principal,
    )
    return {
        "skill_id": record.get("id"),
        "name": record.get("name"),
        "version": record.get("version"),
        "author": record.get("author"),
        "enabled": False,
        "note": (
            "安装完成，技能为「未启用」；启用后第一次运行脚本仍需单独确认。"
        ),
    }


def _rollback_record(store: SkillStore, skill_id: str,
                     label: str = "skill_packages") -> None:
    """安装失败回滚唯一判定（backend-five22）：skills 侧同名函数
    委托此处，label 只绑日志前缀。"""
    if not skill_id:
        return
    try:
        store.delete(skill_id)
    except Exception:  # noqa: BLE001 - 回滚尽力而为，但要留日志
        logger.exception("%s: rollback record %s failed", label, skill_id)
    try:
        SkillRuntime().remove_package(skill_id)
    except Exception:  # noqa: BLE001
        logger.exception("%s: rollback package %s failed", label, skill_id)


def install_from_path(
    path: str, *, principal: str = "chat", confirm_permissions: bool = False
) -> Dict[str, Any]:
    """从本机路径安装技能包（目录/zip/md/json），与 HTTP /install/local 同语义。"""
    try:
        with stage_path(path) as staged:
            spec = _parse_staged(staged, staged.manifest_name)
            return _install_parsed(
                spec, staged, principal=principal, origin=path,
                confirm_permissions=confirm_permissions,
            )
    except (SkillInstallError, SkillImportError) as exc:
        raise SkillPackageError(str(exc)) from exc


def install_from_upload(
    filename: str, data: bytes, *, principal: str = "chat",
    confirm_permissions: bool = False,
) -> Dict[str, Any]:
    """从上传内容安装技能包（zip/md/json）。"""
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        with stage_upload(filename, data) as staged:
            spec = _parse_staged(staged, staged.manifest_name)
            materialize = suffix == "zip" or bool(
                (spec.runtime or {}).get("entrypoints")
            )
            return _install_parsed(
                spec, staged if materialize else None,
                principal=principal, origin=filename,
                confirm_permissions=confirm_permissions,
                guard_staged=staged,
            )
    except (SkillInstallError, SkillImportError) as exc:
        raise SkillPackageError(str(exc)) from exc


def _upgrade_parsed(
    skill_id: str,
    spec: ImportedSkill,
    staged: StagedPackage,
    *,
    principal: str,
    origin: str,
    confirm_permissions: bool = False,
) -> Dict[str, Any]:
    """与 HTTP upgrade 同语义：覆盖落盘 + 同步注册表包级字段 + 授权失效。"""
    store = SkillStore()
    try:
        record = store.get(skill_id)
    except SkillNotFound as exc:
        raise SkillPackageError(f"没有找到技能「{skill_id}」。") from exc
    if str(spec.name or "").casefold() != str(record.get("name") or "").casefold():
        raise SkillPackageError(
            f"升级包的名字是「{spec.name}」，与技能「{record.get('name')}」不一致；"
            "升级只能换同一个技能的新版本，装新技能请用安装。"
        )
    problems = dependency_problems(
        spec.dependencies, store, exclude_skill_id=skill_id
    )
    if problems:
        raise SkillPackageError(
            "新版依赖未满足，已拒绝升级（旧版保持不变）：" + "；".join(problems)
        )
    perm_problems = approval_problems(
        spec.permission_manifest, confirmed=confirm_permissions)
    if perm_problems:
        raise SkillPackageError(
            "；".join(perm_problems) + "（旧版保持不变）")
    enforce_skill_guard(
        spec, staged, confirm_permissions=confirm_permissions)
    entrypoints = list((spec.runtime or {}).get("entrypoints") or [])
    try:
        staged.finalize(entrypoints)
        install_dir = staged.commit(skill_id, overwrite=True)
        SkillRuntime().save_package(
            skill_id,
            {
                "skill_id": skill_id,
                "install_dir": install_dir,
                "origin": origin,
                "format": spec.format,
                "package_hash": staged.package_hash,
                "files": staged.hashes,
                "runtime": {
                    "limits": dict((spec.runtime or {}).get("limits") or {}),
                    "entrypoints": entrypoints,
                },
                "installed_at": record.get("updated_at")
                or record.get("created_at"),
            },
        )
        updated = store.update_package_fields(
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
        raise SkillPackageError(str(exc)) from exc
    logger.info(
        "skill_packages: upgraded %s from %s by %s", skill_id, origin, principal
    )
    return {
        "skill_id": skill_id,
        "name": updated.get("name"),
        "version": updated.get("version"),
        "author": updated.get("author"),
        "note": (
            "升级完成，包哈希已变化：之前记住的运行授权自动失效，"
            "下次运行需要重新确认。"
        ),
    }


def upgrade_from_path(
    skill_id: str, path: str, *, principal: str = "chat",
    confirm_permissions: bool = False,
) -> Dict[str, Any]:
    """用本机路径的新包升级一个已装技能。"""
    try:
        with stage_path(path) as staged:
            spec = _parse_staged(staged, staged.manifest_name)
            return _upgrade_parsed(
                skill_id, spec, staged, principal=principal, origin=path,
                confirm_permissions=confirm_permissions,
            )
    except (SkillInstallError, SkillImportError) as exc:
        raise SkillPackageError(str(exc)) from exc


def upgrade_from_upload(
    skill_id: str, filename: str, data: bytes, *, principal: str = "chat",
    confirm_permissions: bool = False,
) -> Dict[str, Any]:
    """用上传的新包升级一个已装技能。"""
    try:
        with stage_upload(filename, data) as staged:
            spec = _parse_staged(staged, staged.manifest_name)
            return _upgrade_parsed(
                skill_id, spec, staged, principal=principal, origin=filename,
                confirm_permissions=confirm_permissions,
            )
    except (SkillInstallError, SkillImportError) as exc:
        raise SkillPackageError(str(exc)) from exc


def uninstall_package(skill_id: str, *, principal: str = "chat") -> Dict[str, Any]:
    """卸载技能：员工绑定与技能依赖两道守卫都过了才删（与 HTTP DELETE 同理）。

    顺序与 HTTP 面一致：守卫 → 删记录 → 清绑定残留 → 删包目录 →
    清运行登记与全部已记住授权。
    """
    from .skill_bindings import SkillBindingError, SkillBindingStore

    if uninstall_skill_id(skill_id) is None or uninstall_text(principal) is None:
        raise SkillPackageError("技能标识或操作人不合法，本次卸载没有执行。")
    store = SkillStore()
    try:
        record = store.get(skill_id)
    except SkillNotFound as exc:
        raise SkillPackageError(f"没有找到技能「{skill_id}」。") from exc
    name = uninstall_text(record.get("name"), allow_empty=True) or ""

    binding_store = SkillBindingStore()
    try:
        in_use = binding_store.employees_for_skill(skill_id)
    except SkillBindingError as exc:
        raise SkillPackageError(
            "读取员工绑定情况失败，为避免误删正在被员工使用的技能，"
            f"本次卸载没有执行（{exc}）。"
        ) from exc
    if in_use:
        raise SkillPackageError(
            f"技能「{name}」仍绑定 {len(in_use)} 位员工：{'、'.join(in_use)}。"
            "请先解除绑定，或先停用该技能，再卸载。"
        )
    dependents = find_dependents(name, store, exclude_skill_id=skill_id)
    if dependents:
        names = "、".join(str(row.get("name") or "") for row in dependents)
        raise SkillPackageError(
            f"技能「{name}」被这些技能声明为依赖：{names}。"
            "先卸载或升级它们，再卸载本技能，避免把依赖方抽空。"
        )
    removed = store.delete(skill_id)
    try:
        binding_store.remove_skill(skill_id)
    except SkillBindingError as exc:
        logger.error(
            "skill_packages: binding cleanup failed for %s: %s", skill_id, exc
        )
    if not _uninstall_dir(skill_id):
        logger.warning(
            "skill_packages: package dir for %s not removed (absent or locked)",
            skill_id,
        )
    try:
        SkillRuntime().remove_package(skill_id)
        SkillApprovalStore().revoke_all(skill_id=skill_id, revoked_by=principal)
    except Exception:  # noqa: BLE001 - 清理尽力而为
        logger.exception("skill_packages: runtime cleanup failed for %s", skill_id)
    logger.info("skill_packages: uninstalled %s by %s", skill_id, principal)
    return {"deleted": True, "skill_id": removed.get("id"), "name": name}


def list_packages() -> List[Dict[str, Any]]:
    """已登记技能 + 已装包状态（聊天列表与预览共用）。"""
    store = SkillStore()
    runtime = SkillRuntime()
    out: List[Dict[str, Any]] = []
    for record in store.list_records():
        skill_id = str(record.get("id") or "")
        package = runtime.package(skill_id) or {}
        out.append(
            {
                "skill_id": skill_id,
                "name": record.get("name"),
                "version": record.get("version") or "",
                "author": record.get("author") or "",
                "description": record.get("description") or "",
                "enabled": parse_bool(record.get("enabled")),
                "source": record.get("source") or "",
                "source_tier": resolve_source_tier(
                    str(record.get("source_tier") or ""),
                    record_source=str(record.get("source") or ""),
                ),
                "category": record.get("category") or "",
                "package_installed": bool(package),
                "package_hash": package.get("package_hash") or "",
                "dependencies": list(record.get("dependencies") or []),
                "permission_manifest": (
                    dict(record.get("permission_manifest") or {})
                    or manifest_from_declared(
                        record.get("declared_permissions") or [])),
            }
        )
    return out


__all__ = [
    "SkillPackageError",
    "check_dependencies",
    "dependency_problems",
    "find_dependents",
    "declaration_summary",
    "inspect_upload",
    "inspect_path",
    "install_from_path",
    "install_from_upload",
    "upgrade_from_path",
    "upgrade_from_upload",
    "uninstall_package",
    "list_packages",
]
