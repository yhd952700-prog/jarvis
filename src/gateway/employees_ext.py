"""AI 员工补齐能力：复制、导入/导出配置、工作质量评估、预算。

路由挂在既有 ``ai_mgmt_router`` 下（``/v1/employees/*``），不新增 main.py 挂载点。

四个能力的边界（必须如实呈现，不造数据）
----------------------------------------
* **复制**：复制的是"能带走的配置"——员工级提示词、agent 类型/数量、
  ``default_capabilities``（工具）、技能绑定、**专用模型 id（B11）**。
  **知识库权限是账号级**（本仓库没有员工级知识授权），副本只能继承目标
  账号自己的可见范围；模型配置 id 只是引用（不含任何模型 Key），目标
  账号看不到该模型时聊天仍会按可见性回落。
* **导入/导出**：导出为可读 JSON，导入分两步——先 dry-run 预览（校验 + 冲突 +
  会做什么），确认后才落盘。导出路径上做递归密钥剔除，且导出内容本身只取自
  配置白名单，不拼任何凭据。
* **质量评估**：全部来自 ``jarvis_tasks.sqlite`` 的真实行（状态、起止时间、
  人工重试/接管记录），不做模型打分；没有数据或字段缺失时返回 null 并说明原因。
* **预算**：判定与拦截在 ``src/ai/budget.py`` + ``AIStateManager`` 派活闸门，
  这里只提供读写接口。超限返回 402（不是提示条）。
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field, StrictBool
from src.common.name_clean import clean_required_name
from src.common.query_text import like_escape
from src.common.sqlite_connection import connect_sqlite_readonly
from src._time import utc_now_iso_z as _now_iso

logger = logging.getLogger(__name__)

EXPORT_FORMAT = "jarvis.employee-config"
EXPORT_VERSION = 1
_NAME_LIMIT = 128
_PROMPT_LIMIT = 20000
_MAX_AGENTS = 64

#: 导出/导入时一律剔除的敏感键（白名单之外的第二道保险）。
_SECRET_KEY_RE = re.compile(
    r"(api[_-]?key|apikey|secret|token|password|passwd|credential|authorization|"
    r"bearer|private[_-]?key|access[_-]?key)",
    re.IGNORECASE,
)

NOTES_BASE = [
    "导出内容只包含员工配置（提示词、agent 类型、工具能力、技能绑定、专用模型 id），不含任何密钥。",
    "专用模型只是模型配置 id 的引用，不含 Key；导入/复制到看不到该模型的账号时，聊天按可见性回落全局默认。",
    "知识库权限是账号级：副本/导入的员工只能看到目标账号自己的知识范围，不会继承导出方的知识库权限。",
]


# ─── 请求体 ────────────────────────────────────────────────────


class CopyEmployeeRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=_NAME_LIMIT)
    copy_skills: bool = True
    copy_capabilities: bool = True
    copy_prompts: bool = True


class ImportRequest(BaseModel):
    config: Any = Field(description="导出的员工配置（JSON 对象或 JSON 文本）")
    on_conflict: str = Field(default="skip")
    as_name: Optional[str] = Field(default=None, max_length=_NAME_LIMIT)
    confirm: StrictBool = False


class BudgetUpdateRequest(BaseModel):
    enabled: Optional[bool] = None
    calls_limit: Optional[int] = None
    tokens_limit: Optional[int] = None
    cost_limit: Optional[float] = None
    period: Optional[str] = None
    reset_usage: bool = False
    warn_ratio: Optional[float] = None
    task_calls_limit: Optional[int] = None
    task_tokens_limit: Optional[int] = None
    task_cost_limit: Optional[float] = None


class BotModelRequest(BaseModel):
    model_id: Optional[str] = Field(
        default=None,
        max_length=128,
        description="模型配置 id；null = 清除该员工的专用模型，改回全局默认",
    )


class ProbationStateRequest(BaseModel):
    """机主手动改试用期状态（转正/打回）的请求体。"""

    reason: str = Field(default="", max_length=500)


class CorrectionRuleCreateRequest(BaseModel):
    """沉淀一条纠正规矩（S3-2 纠错回路）的请求体。"""

    content: str = Field(min_length=1, max_length=2000)
    source: str = Field(default="", max_length=500)


class CorrectionRuleRevokeRequest(BaseModel):
    """撤销一条纠正规矩的请求体（撤销留痕不删史）。"""

    reason: str = Field(default="", max_length=500)


# ─── 通用小工具 ────────────────────────────────────────────────


def _http(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _http_from_goal(exc: Exception) -> HTTPException:
    from .ai_management import _http_from_goal_error  # 延迟导入，避免循环

    return _http_from_goal_error(exc)


def _as_viewer(viewer: Any) -> Any:
    from .ai_management import _as_viewer as convert

    return convert(viewer)


def _require(viewer: Any) -> Optional[str]:
    """401：没有已登录的主账号/成员身份。"""
    real = _as_viewer(viewer)
    if real is None:
        raise _http(401, "login_required", "请先登录后再管理 AI 员工。")
    return str(getattr(real, "principal", "") or "")


def _clean_name(value: Any, label: str = "员工名") -> str:
    return clean_required_name(value, label=label, limit=_NAME_LIMIT,
                               error=ValueError, reject_control=True)


def _unique_name(manager: Any, desired: str) -> str:
    """同名时自动加后缀（``xxx-copy`` → ``xxx-copy-2`` …）。"""
    base = desired[:_NAME_LIMIT]
    store = manager._store()
    if store.load(base) is None:
        return base
    for index in range(2, 100):
        suffix = f"-{index}"
        candidate = f"{base[: _NAME_LIMIT - len(suffix)]}{suffix}"
        if store.load(candidate) is None:
            return candidate
    raise _http(409, "employee_name_exhausted", "同名副本过多，请手动指定一个名字。")


def _strip_secrets(value: Any, removed: List[str], path: str = "") -> Any:
    """递归剔除疑似凭据字段，返回干净副本；``removed`` 记录被剔除的路径。"""
    if isinstance(value, dict):
        cleaned: Dict[str, Any] = {}
        for key, item in value.items():
            label = f"{path}.{key}" if path else str(key)
            if _SECRET_KEY_RE.search(str(key)):
                removed.append(label)
                continue
            cleaned[str(key)] = _strip_secrets(item, removed, label)
        return cleaned
    if isinstance(value, list):
        return [
            _strip_secrets(item, removed, f"{path}[{index}]")
            for index, item in enumerate(value)
        ]
    return value


# ─── 配置抽取 / 校验 ───────────────────────────────────────────


def _employee_prompts(emp: Any) -> Dict[str, str]:
    prompts: Dict[str, str] = {}
    for agent_type, text in (getattr(emp, "system_prompts", None) or {}).items():
        if str(agent_type or "").strip() and str(text or "").strip():
            prompts[str(agent_type)] = str(text)
    for agent in (getattr(emp, "agents", None) or {}).values():
        agent_type = str(getattr(agent, "agent_type", "") or "").strip()
        prompt = str(getattr(agent, "system_prompt", "") or "")
        if agent_type and prompt and agent_type not in prompts:
            prompts[agent_type] = prompt
    return prompts


def _employee_config(emp: Any, skills: List[str]) -> Dict[str, Any]:
    agents = list((getattr(emp, "agents", None) or {}).values())
    return {
        "name": emp.name,
        "employee_id": emp.stable_id(),
        "role_description": str(getattr(emp, "role_description", "") or ""),
        "agent_count": len(agents) or 3,
        "agent_types": [str(getattr(agent, "agent_type", "") or "") for agent in agents],
        "system_prompts": _employee_prompts(emp),
        "model": getattr(emp, "model", None) or None,
        "default_capabilities": list(getattr(emp, "default_capabilities", None) or []),
        "employment_status": str(getattr(emp, "employment_status", "") or ""),
        "skills": list(skills),
    }


def _export_document(emp: Any, skills: List[str]) -> Dict[str, Any]:
    removed: List[str] = []
    config = _strip_secrets(_employee_config(emp, skills), removed)
    notes = list(NOTES_BASE)
    if removed:
        notes.append("以下疑似凭据字段已在导出时剔除：" + "、".join(removed))
    return {
        "format": EXPORT_FORMAT,
        "format_version": EXPORT_VERSION,
        "exported_at": _now_iso(),
        "source": {
            "employee_name": emp.name,
            "owner_account_id": str(getattr(emp, "owner_account_id", "") or ""),
        },
        "employee": config,
        "notes": notes,
    }


def _payload_entries(raw: Any) -> List[Dict[str, Any]]:
    """把导入载荷统一成"待导入配置列表"。"""
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            raise ValueError("导入内容是空的。")
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"导入内容不是合法 JSON：{exc}") from exc
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        if isinstance(raw.get("employees"), list):
            return list(raw["employees"])
        if isinstance(raw.get("employee"), dict):
            return [raw["employee"]]
        if raw.get("name"):
            return [raw]
        raise ValueError("导入内容里没有找到员工配置（缺少 employee / employees / name）。")
    raise ValueError("导入内容必须是 JSON 对象或 JSON 文本。")


def _known_skill_ids() -> Optional[set]:
    try:
        from .skill_store import SkillStore

        records = SkillStore().list_records()
        return {str(row.get("id") or row.get("skill_id") or "") for row in records}
    except Exception:  # noqa: BLE001 - 读不到就不做"技能不存在"的断言
        logger.warning("employee import: skill store unavailable", exc_info=True)
        return None


def _validate_config(manager: Any, item: Any, index: int) -> Dict[str, Any]:
    """单条配置校验：返回 ``{config, errors, warnings}``（不落盘）。"""
    errors: List[str] = []
    warnings: List[str] = []
    if not isinstance(item, dict):
        return {"config": {}, "errors": [f"第 {index + 1} 条不是对象。"], "warnings": []}

    removed: List[str] = []
    clean = _strip_secrets(item, removed)
    if removed:
        warnings.append("已剔除疑似凭据字段：" + "、".join(removed))

    try:
        name = _clean_name(clean.get("name"))
    except ValueError as exc:
        name = ""
        errors.append(str(exc))

    role = clean.get("role_description", "")
    if role is None:
        role = ""
    if not isinstance(role, str):
        errors.append("role_description 必须是字符串。")
        role = ""
    if len(role) > 4000:
        warnings.append("role_description 超过 4000 字，已截断。")
        role = role[:4000]

    agent_types = clean.get("agent_types") or []
    if not isinstance(agent_types, list):
        errors.append("agent_types 必须是字符串数组。")
        agent_types = []
    agent_types = [str(item).strip() for item in agent_types if str(item).strip()]
    agent_count = clean.get("agent_count", len(agent_types) or 3)
    try:
        agent_count = int(agent_count)
    except (TypeError, ValueError):
        errors.append("agent_count 必须是整数。")
        agent_count = len(agent_types) or 3
    if not 1 <= agent_count <= _MAX_AGENTS:
        errors.append(f"agent_count 必须在 1–{_MAX_AGENTS} 之间。")

    prompts_raw = clean.get("system_prompts") or {}
    prompts: Dict[str, str] = {}
    if not isinstance(prompts_raw, dict):
        errors.append("system_prompts 必须是对象（agent 类型 → 提示词）。")
    else:
        for key, value in prompts_raw.items():
            if not isinstance(value, str):
                warnings.append(f"提示词「{key}」不是字符串，已忽略。")
                continue
            text = value[: _PROMPT_LIMIT]
            if len(value) > _PROMPT_LIMIT:
                warnings.append(f"提示词「{key}」超过 {_PROMPT_LIMIT} 字，已截断。")
            if text.strip():
                prompts[str(key)] = text

    caps_raw = clean.get("default_capabilities") or []
    capabilities: List[str] = []
    if not isinstance(caps_raw, list):
        errors.append("default_capabilities 必须是字符串数组。")
    else:
        known = set()
        try:
            catalog = manager.capability_catalog()
            known = {str(entry.get("id") or entry.get("capability") or "") for entry in catalog}
        except Exception:  # noqa: BLE001
            logger.warning("employee import: capability catalog unavailable", exc_info=True)
        for cap in caps_raw:
            cap_id = str(cap).strip()
            if not cap_id:
                continue
            if known and cap_id not in known:
                warnings.append(f"未知工具能力「{cap_id}」已跳过。")
                continue
            capabilities.append(cap_id)

    skills_raw = clean.get("skills") or []
    skills: List[str] = []
    if not isinstance(skills_raw, list):
        warnings.append("skills 不是数组，已忽略。")
    else:
        known_skills = _known_skill_ids()
        for skill in skills_raw:
            skill_id = str(skill).strip()
            if not skill_id:
                continue
            if known_skills is not None and skill_id not in known_skills:
                warnings.append(f"技能「{skill_id}」在本机不存在，已跳过。")
                continue
            if skill_id not in skills:
                skills.append(skill_id)

    config = {
        "name": name,
        "employee_id": str(clean.get("employee_id") or ""),
        "role_description": role,
        "agent_count": agent_count,
        "agent_types": agent_types,
        "system_prompts": prompts,
        "model": _validate_import_model(clean, warnings),
        "default_capabilities": capabilities,
        "skills": skills,
    }
    return {"config": config, "errors": errors, "warnings": warnings}


def _validate_import_model(clean: Dict[str, Any], warnings: List[str]) -> Optional[str]:
    """导入的专用模型 id：只认本机真实存在的模型配置，否则警告并丢弃。

    模型 id 只是引用——目标机没有该模型时绝不能留一个悬空引用（聊天会
    409），按技能/能力同一口径：警告 + 跳过，员工仍按全局默认创建。
    """
    raw = clean.get("model")
    if raw is None or raw == "":
        return None
    model_id = str(raw).strip()
    if not model_id:
        return None
    try:
        from ..ai.model_config import get_model_config_store

        get_model_config_store().get_public(model_id)
    except Exception:  # noqa: BLE001 - 模型库不可读/模型不存在都按\"跳过\"处理
        warnings.append(f"专用模型「{model_id}」在本机不存在，已跳过（改用全局默认）。")
        return None
    return model_id


def _existing_employee_ids(manager: Any, viewer: Any) -> Dict[str, str]:
    """employee_id → 当前名字，用于 id 冲突判定（只取当前账号可见范围）。"""
    mapping: Dict[str, str] = {}
    try:
        for summary in manager.list_all_employees(viewer):
            employee_id = str(summary.get("employee_id") or "")
            name = str(summary.get("name") or "")
            if employee_id and name:
                mapping[employee_id] = name
    except Exception:  # noqa: BLE001 - 列表不可用时退化为"不判定 id 冲突"
        logger.warning("employee import: employee listing unavailable", exc_info=True)
    return mapping


def _plan_import(
    manager: Any,
    viewer: Any,
    raw: Any,
    *,
    on_conflict: str = "skip",
    as_name: Optional[str] = None,
) -> Dict[str, Any]:
    conflict_mode = str(on_conflict or "skip").strip().lower()
    if conflict_mode not in ("skip", "rename"):
        raise ValueError("on_conflict 只能是 skip 或 rename。")
    entries = _payload_entries(raw)
    if not entries:
        raise ValueError("导入内容里没有员工配置。")
    if as_name and len(entries) != 1:
        raise ValueError("as_name 只能用于单员工导入。")

    store = manager._store()
    known_ids = _existing_employee_ids(manager, viewer)
    plan: List[Dict[str, Any]] = []
    seen_names: Dict[str, int] = {}

    for index, item in enumerate(entries):
        checked = _validate_config(manager, item, index)
        config = checked["config"]
        errors = list(checked["errors"])
        warnings = list(checked["warnings"])
        requested = config.get("name") or ""
        final_name = requested
        action = "create"
        reason = ""

        if as_name and len(entries) == 1:
            try:
                final_name = _clean_name(as_name)
            except ValueError as exc:
                errors.append(str(exc))
            else:
                config["name"] = final_name

        if not errors:
            employee_id = str(config.get("employee_id") or "")
            id_owner = known_ids.get(employee_id) if employee_id else None
            if id_owner:
                action = "skip"
                reason = f"employee_id 冲突：本机已有同 id 员工「{id_owner}」，不能重复导入。"
            elif final_name.casefold() in seen_names:
                errors.append(f"导入文件内员工名重复：「{final_name}」。")
            elif store.load(final_name) is not None:
                if conflict_mode == "rename":
                    config["name"] = _unique_name(manager, f"{final_name}-import")
                    final_name = config["name"]
                    action = "rename"
                    reason = "同名员工已存在，按冲突策略自动改名。"
                else:
                    action = "skip"
                    reason = "同名员工已存在，按冲突策略跳过（不改动现有员工）。"
            seen_names[final_name.casefold()] = index

        plan.append(
            {
                "index": index + 1,
                "requested_name": requested,
                "final_name": final_name,
                "action": "error" if errors else action,
                "reason": reason,
                "errors": errors,
                "warnings": warnings,
                "will_be_disabled": True,
                "config": config,
            }
        )

    summary = {
        "create": sum(1 for row in plan if row["action"] == "create"),
        "rename": sum(1 for row in plan if row["action"] == "rename"),
        "skip": sum(1 for row in plan if row["action"] == "skip"),
        "error": sum(1 for row in plan if row["action"] == "error"),
    }
    return {
        "dry_run": True,
        "on_conflict": conflict_mode,
        "plan": plan,
        "summary": summary,
        "notes": list(NOTES_BASE)
        + ["导入的员工一律先停用；确认无误后请在员工页手动启用。"],
    }


def _apply_plan(manager: Any, viewer: Any, plan: Dict[str, Any]) -> Dict[str, Any]:
    """按预览结果落盘；逐条返回真实结果，不把失败包装成成功。"""
    from .skill_bindings import SkillBindingStore

    actor = _require(viewer) or "unknown"
    owner = actor
    bindings = SkillBindingStore()
    results: List[Dict[str, Any]] = []

    for row in plan["plan"]:
        if row["action"] not in ("create", "rename"):
            results.append(
                {
                    "name": row["final_name"],
                    "status": row["action"],
                    "message": row["reason"] or "按冲突策略未导入。",
                }
            )
            continue
        config = row["config"]
        try:
            hired = manager.hire_employee(
                config["name"],
                agent_count=config["agent_count"],
                agent_types=config["agent_types"] or None,
                role_description=config["role_description"],
                default_capabilities=config["default_capabilities"],
                owner_account_id=owner,
                model=config.get("model"),
            )
            if not hired.get("created"):
                results.append(
                    {
                        "name": config["name"],
                        "status": "skip",
                        "message": "员工名在导入瞬间被占用，已跳过（现有员工未被修改）。",
                    }
                )
                continue
            emp = manager._store().load(config["name"])
            if emp is None:
                results.append(
                    {"name": config["name"], "status": "failed", "message": "创建后读取失败。"}
                )
                continue
            if config["system_prompts"]:
                emp.system_prompts = dict(config["system_prompts"])
                manager._store().save(emp)
            manager.update_employee(config["name"], viewer, employment_status="disabled")
            bound: List[str] = []
            for skill_id in config["skills"]:
                bindings.bind(skill_id=skill_id, employee=config["name"], actor=actor, employee_id=emp.stable_id())
                bound.append(skill_id)
            results.append(
                {
                    "name": config["name"],
                    "status": "created",
                    "message": "已创建并停用。",
                    "skills": bound,
                }
            )
        except Exception as exc:  # noqa: BLE001 - 单条失败不拖垮整批
            logger.warning("employee import failed for %r: %s", config.get("name"), exc)
            message = getattr(exc, "detail", None) or str(exc) or "导入失败。"
            results.append({"name": config.get("name") or "", "status": "failed", "message": message})

    created = sum(1 for item in results if item["status"] == "created")
    return {
        "dry_run": False,
        "results": results,
        "created_count": created,
        "skipped_count": sum(1 for item in results if item["status"] == "skip"),
        "failed_count": sum(1 for item in results if item["status"] == "failed"),
        "notes": list(NOTES_BASE),
    }


# ─── 质量评估 ──────────────────────────────────────────────────


def _ledger_connection() -> Optional[sqlite3.Connection]:
    from .task_ledger import default_ledger_path

    path = default_ledger_path()
    if not path or not _file_exists(path):
        return None
    try:
        connection = connect_sqlite_readonly(path, timeout=5.0, row_factory=True)
        return connection
    except sqlite3.Error:
        logger.warning("employee quality: ledger open failed", exc_info=True)
        return None


def _file_exists(path: str) -> bool:
    import os

    try:
        return os.path.exists(path)
    except OSError:
        return False


def _quality_for(
    name: str,
    stable_id: str = "",
    agent_ids: Any = (),
) -> Dict[str, Any]:
    """基于台账真实行计算；算不出的字段返回 null 并写清原因。

    改名断引用：台账行 assignee_name 是落行时的展示名、assignee_id
    是不可变 stable_id / agent id。只按现名匹配，改名后历史行全漏、
    质量归零——故同时按 stable_id 与 agent id 命中（id 改名不变）。
    """
    base: Dict[str, Any] = {
        "employee": name,
        "available": False,
        "source": "jarvis_tasks.sqlite",
        "generated_at": _now_iso(),
        "definitions": {
            "terminal": "已完成 / 失败 / 已取消",
            "completion_rate": "已完成 ÷ 终态任务数（不含执行中）",
            "failure_rate": "失败 ÷ 终态任务数",
            "avg_duration_seconds": "已完成任务的 (completed_at - started_at) 平均值；缺时间戳的任务不计入",
            "manual_rework_count": "人工重试申请 + 人工接管次数（只统计 actor=human 的真实记录）",
        },
        "sample": 0,
        "status_counts": {},
        "completed": 0,
        "failed": 0,
        "cancelled": 0,
        "in_progress": 0,
        "terminal": 0,
        "completion_rate": None,
        "failure_rate": None,
        "avg_duration_seconds": None,
        "duration_sample": 0,
        "duration_missing": 0,
        "manual_rework_count": None,
        "manual_retry_count": None,
        "takeover_count": None,
        "handed_off_count": None,
        "auto_retry_attempts": None,
        "last_task_at": None,
        "notes": [],
    }
    connection = _ledger_connection()
    if connection is None:
        base["notes"].append("台账文件不存在或无记录，无法计算质量指标。")
        return base

    pattern = f"{like_escape(name)}-a%"
    # Bare-string agent_ids is ONE id, never widened to characters;
    # container ids never repr-match (quality_value).
    from src.common.quality_value import employee_ids

    ids = employee_ids(stable_id, agent_ids)
    id_clause = ""
    id_params: List[Any] = []
    if ids:
        id_clause = f" OR assignee_id IN ({','.join('?' for _ in ids)})"
        id_params = list(ids)
    match = (
        "(assignee_name = ? OR assignee_id = ? "
        "OR assignee_id LIKE ? ESCAPE '\\'"
        f"{id_clause})"
    )
    match_params = [name, name, pattern, *id_params]
    try:
        rows = connection.execute(
            f"""
            SELECT status, started_at, completed_at, attempt_count, human_hold, created_at
            FROM tasks
            WHERE archived = 0 AND {match}
            """,
            match_params,
        ).fetchall()
        takeover_rows = connection.execute(
            "SELECT task_id, detail_json, actor_id FROM task_runs WHERE event = 'takeover'"
        ).fetchall()
        retry_match = match.replace("assignee_", "t.assignee_")
        retry_rows = connection.execute(
            f"""
            SELECT t.task_id
            FROM task_runs r JOIN tasks t ON t.task_id = r.task_id
            WHERE r.event = 'retry_requested' AND r.actor_type = 'human'
              AND t.archived = 0 AND {retry_match}
            """,
            match_params,
        ).fetchall()
    except sqlite3.Error as exc:
        logger.warning("employee quality query failed: %s", exc)
        base["notes"].append(f"台账查询失败，无法计算：{exc}")
        return base
    finally:
        try:
            connection.close()
        except sqlite3.Error:  # pragma: no cover
            pass

    # 质量判定唯一权威在 TS 核心（employee-quality.ts，
    # IPC employees.quality，global_legacy 信封）：状态计数/
    # 终态拆分/完成率失败率/平均耗时/attempt 合计/last_task
    # 选取/人工返工计数/available/说明选取全归 TS，Python
    # 旧判定已删。本函数只读台账行、提取 typed facts（状态
    # 串/数值转换结果/接管解析匹配布尔/重试计数）并本地
    # 回填员工名与 last_task_at 文本——员工名、task_id、
    # detail_json 原文不进 IPC。核心不可用 fail-closed
    # 上抛，不编造质量结论；台账缺失/查询失败的 fail-soft
    # 空面在上方返回，不调核心。
    from src.common.quality_value import identity_text as _status_text
    from src.dual_engine import employee_quality as contract

    verdict = contract.judge_or_python_error("quality", {
        "rows": [
            {
                "status": _status_text(row["status"]),
                "attempt": contract.attempt_fact(row["attempt_count"]),
                "created": contract.stamp_fact(row["created_at"]),
                "started": contract.stamp_fact(row["started_at"]),
                "completed": contract.stamp_fact(row["completed_at"]),
            }
            for row in rows
        ],
        "takeovers": [
            contract.takeover_fact(row["detail_json"], name)
            for row in takeover_rows
        ],
        "retry_count": len(retry_rows),
    })
    # Tampered verdict shapes fail closed, never crash raw or
    # fabricate counts (quality_value).
    from collections.abc import Mapping as _Mapping

    from src.common.quality_value import (
        identity_text as _identity_text,
        verdict_int as _verdict_int,
        verdict_rate as _verdict_rate,
    )

    if not isinstance(verdict, _Mapping):
        raise ValueError("quality verdict shape invalid")
    last_task = verdict.get("last_task_at")
    if not isinstance(last_task, _Mapping):
        raise ValueError("quality verdict shape invalid")
    status_counts = {}
    raw_counts = verdict.get("status_counts")
    if not isinstance(raw_counts, list):
        raise ValueError("quality verdict shape invalid")
    for entry in raw_counts:
        if not isinstance(entry, _Mapping):
            raise ValueError("quality verdict shape invalid")
        status_counts[_identity_text(entry.get("status"))] = \
            _verdict_int(entry.get("count"))
    raw_notes = verdict.get("notes")
    if not isinstance(raw_notes, list):
        raise ValueError("quality verdict shape invalid")
    last_value = _verdict_rate(last_task.get("value")) \
        if last_task.get("present") is True else None
    base.update(
        {
            "available": verdict.get("available") is True,
            "sample": _verdict_int(verdict.get("sample")),
            "status_counts": status_counts,
            "completed": _verdict_int(verdict.get("completed")),
            "failed": _verdict_int(verdict.get("failed")),
            "cancelled": _verdict_int(verdict.get("cancelled")),
            "in_progress": _verdict_int(verdict.get("in_progress")),
            "terminal": _verdict_int(verdict.get("terminal")),
            "completion_rate": _verdict_rate(
                verdict.get("completion_rate")),
            "failure_rate": _verdict_rate(verdict.get("failure_rate")),
            "avg_duration_seconds": _verdict_rate(
                verdict.get("avg_duration_seconds")),
            "duration_sample": _verdict_int(
                verdict.get("duration_sample")),
            "duration_missing": _verdict_int(
                verdict.get("duration_missing")),
            "manual_rework_count": verdict.get("manual_rework_count"),
            "manual_retry_count": verdict.get("manual_retry_count"),
            "takeover_count": verdict.get("takeover_count"),
            "handed_off_count": verdict.get("handed_off_count"),
            "auto_retry_attempts": _verdict_int(
                verdict.get("auto_retry_attempts")),
            "last_task_at": (
                datetime.fromtimestamp(
                    last_value, timezone.utc).isoformat()
                if last_value is not None
                else None
            ),
            "notes": [_identity_text(n) for n in raw_notes
                      if _identity_text(n)],
        }
    )
    return base

# ─── 路由 ──────────────────────────────────────────────────────


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    """构造员工补齐能力路由；``viewer_dependency`` 由 ai_management 注入。"""

    def _no_viewer() -> Any:  # pragma: no cover - 仅测试/无鉴权模式
        return None

    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/employees", tags=["employees"])

    def _manager():
        from .ai_management import AIStateManager

        return AIStateManager()

    def _visible_or_404(manager: Any, name: str, viewer: Any):
        emp = manager._visible_employee(name, viewer)
        if emp is None:
            raise _http(404, "employee_not_found", f"员工不存在或不在可见范围：{name}")
        return emp

    def _writable_or_404(manager: Any, name: str, viewer: Any):
        emp = manager._visible_employee(name, viewer)
        if emp is None or not manager._employee_writable(emp, viewer):
            raise _http(404, "employee_not_found", f"员工不存在或不在可见范围：{name}")
        return emp

    # ── 复制 ────────────────────────────────────────────────
    @router.post("/{name}/copy", status_code=201)
    def copy_employee(
        name: str,
        req: Optional[CopyEmployeeRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """复制员工配置；副本默认停用，不继承任务、记忆与运行历史。"""
        from .skill_bindings import SkillBindingError, SkillBindingStore

        _require(viewer)
        manager = _manager()
        body = req or CopyEmployeeRequest()
        source = _visible_or_404(manager, name, viewer)
        owner = _require(viewer)

        try:
            requested = _clean_name(body.name) if body.name else f"{source.name}-copy"
        except ValueError as exc:
            raise _http(400, "invalid_employee_name", str(exc)) from exc
        target = _unique_name(manager, requested)

        caps = list(source.default_capabilities or []) if body.copy_capabilities else []
        try:
            hired = manager.hire_employee(
                target,
                agent_count=len(source.agents) or 3,
                agent_types=[str(getattr(a, "agent_type", "") or "") for a in source.agents.values()],
                role_description=str(getattr(source, "role_description", "") or ""),
                default_capabilities=caps,
                owner_account_id=owner,
                model=getattr(source, "model", None) or None,
            )
        except Exception as exc:  # noqa: BLE001 - 统一转成 HTTP
            raise _http_from_goal(exc) from exc
        if not hired.get("created"):
            raise _http(409, "employee_name_taken", f"员工名已被占用：{target}")

        prompts = _employee_prompts(source) if body.copy_prompts else {}
        if prompts:
            emp = manager._store().load(target)
            if emp is not None:
                emp.system_prompts = dict(prompts)
                manager._store().save(emp)
        manager.update_employee(target, viewer, employment_status="disabled")

        copied_skills: List[str] = []
        skill_warnings: List[str] = []
        if body.copy_skills:
            bindings = SkillBindingStore()
            try:
                source_skills = bindings.skills_for_employee(source.name)
            except SkillBindingError as exc:
                source_skills = []
                skill_warnings.append(f"技能绑定读取失败，未复制技能：{exc}")
            target_emp = manager._store().load(target)
            target_id = target_emp.stable_id() if target_emp is not None else ""
            for skill_id in source_skills:
                try:
                    bindings.bind(skill_id=skill_id, employee=target, actor=owner or "unknown", employee_id=target_id)
                    copied_skills.append(skill_id)
                except SkillBindingError as exc:
                    skill_warnings.append(f"技能「{skill_id}」绑定失败：{exc}")

        return {
            "created": True,
            "source": source.name,
            "name": target,
            "employment_status": "disabled",
            "copied": {
                "skills": copied_skills,
                "capabilities": caps,
                "prompts": sorted(prompts.keys()),
                "model": getattr(source, "model", None) or None,
            },
            "warnings": skill_warnings,
            "notes": list(NOTES_BASE)
            + ["副本默认停用；确认配置无误后再启用，避免一复制就开跑。"],
        }

    # ── 导出 ────────────────────────────────────────────────
    @router.get("/{name}/export")
    def export_employee(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """导出员工配置为可读 JSON：只含配置白名单字段，绝不含密钥。"""
        from .skill_bindings import SkillBindingError, SkillBindingStore

        _require(viewer)
        manager = _manager()
        emp = _visible_or_404(manager, name, viewer)
        try:
            skills = SkillBindingStore().skills_for_employee(emp.name)
        except SkillBindingError as exc:
            logger.warning("employee export: bindings unavailable: %s", exc)
            skills = []
        return _export_document(emp, skills)

    # ── 导入（预览 / 确认）──────────────────────────────────
    @router.post("/import/preview")
    def import_preview(
        req: ImportRequest,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """导入 dry-run：校验、冲突处理与将执行的动作；不落盘。"""
        _require(viewer)
        try:
            return _plan_import(
                _manager(),
                viewer,
                req.config,
                on_conflict=req.on_conflict,
                as_name=req.as_name,
            )
        except ValueError as exc:
            raise _http(400, "invalid_import_payload", str(exc)) from exc

    @router.post("/import")
    def import_employee(
        req: ImportRequest,
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """确认导入：重新校验后落盘；未先预览（confirm=false）一律拒绝。"""
        _require(viewer)
        if not req.confirm:
            raise _http(
                400,
                "import_confirmation_required",
                "请先用 /v1/employees/import/preview 预览结果，确认后再带 confirm=true 导入。",
            )
        manager = _manager()
        try:
            plan = _plan_import(
                manager,
                viewer,
                req.config,
                on_conflict=req.on_conflict,
                as_name=req.as_name,
            )
        except ValueError as exc:
            raise _http(400, "invalid_import_payload", str(exc)) from exc
        if plan["summary"]["error"] == len(plan["plan"]):
            raise _http(400, "import_nothing_to_apply", "所有条目都未通过校验，没有可导入的员工。")
        return _apply_plan(manager, viewer, plan)

    # ── 质量评估 ────────────────────────────────────────────
    @router.get("/{name}/quality")
    def employee_quality(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """基于台账真实任务行给出完成率/失败率/平均耗时/人工返工次数。"""
        _require(viewer)
        manager = _manager()
        emp = _visible_or_404(manager, name, viewer)
        return _quality_for(
            emp.name,
            stable_id=emp.stable_id(),
            agent_ids=list(getattr(emp, "agents", {}) or {}),
        )

    # ── 预算 ────────────────────────────────────────────────
    @router.get("/{name}/budget")
    def read_budget(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """当前周期消耗、剩余额度、是否已超限。"""
        from ..ai.budget import BudgetError, BudgetStoreError, get_employee_budget

        _require(viewer)
        manager = _manager()
        emp = _visible_or_404(manager, name, viewer)
        try:
            return get_employee_budget(emp.name, agent_id=str(getattr(emp, "employee_id", "") or ""))
        except BudgetError as exc:
            raise _http(400, "invalid_budget", str(exc)) from exc
        except BudgetStoreError as exc:
            raise _http(500, "employee_budget_store_unreadable", str(exc)) from exc

    @router.put("/{name}/budget")
    def write_budget(
        name: str,
        req: BudgetUpdateRequest,
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """设置/修改预算；超限后下一次派活直接 402。"""
        from ..ai.budget import BudgetError, BudgetStoreError, set_employee_budget

        _require(viewer)
        manager = _manager()
        emp = _writable_or_404(manager, name, viewer)
        patch = req.model_dump(exclude_unset=True)
        try:
            return set_employee_budget(emp.name, patch, agent_id=str(getattr(emp, "employee_id", "") or ""))
        except BudgetError as exc:
            raise _http(400, "invalid_budget", str(exc)) from exc
        except BudgetStoreError as exc:
            raise _http(500, "employee_budget_store_write_failed", str(exc)) from exc

    @router.delete("/{name}/budget")
    def clear_budget(name: str, viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        """移除显式预算（回到默认上限：每天 5 美元、单任务 1 美元）。"""
        from ..ai.budget import BudgetError, BudgetStoreError, delete_employee_budget

        _require(viewer)
        manager = _manager()
        emp = _writable_or_404(manager, name, viewer)
        try:
            removed = delete_employee_budget(emp.name, agent_id=str(getattr(emp, "employee_id", "") or ""))
        except BudgetError as exc:
            raise _http(400, "invalid_budget", str(exc)) from exc
        except BudgetStoreError as exc:
            raise _http(500, "employee_budget_store_write_failed", str(exc)) from exc
        return {"employee": emp.name, "removed": removed, "configured": False,
                "default_limits_applied": True}

    @router.post("/{name}/budget/release")
    def release_budget(name: str, req: Dict[str, Any],
                       viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        """到线暂停后放行：追加临时额度（extra_cost/calls/tokens, hours）。"""
        from ..ai.budget import BudgetError, BudgetStoreError, grant_employee_budget_release
        _require(viewer)
        emp = _writable_or_404(_manager(), name, viewer)
        try:
            return grant_employee_budget_release(
                emp.name, extra_cost=req.get("extra_cost", 0),
                extra_calls=req.get("extra_calls", 0),
                extra_tokens=req.get("extra_tokens", 0),
                hours=req.get("hours", 24),
                reason=req.get("reason", ""),
                agent_id=str(getattr(emp, "employee_id", "") or ""))
        except BudgetError as exc:
            raise _http(400, "invalid_budget_release", str(exc)) from exc
        except BudgetStoreError as exc:
            raise _http(500, "employee_budget_store_write_failed", str(exc)) from exc

    # ── 每 Bot 模型（B11）─────────────────────────────────────
    @router.get("/{name}/model")
    def read_bot_model(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """该员工的专用模型配置 id；未设置时 ``model`` 为 null（用全局默认）。"""
        _require(viewer)
        manager = _manager()
        emp = _visible_or_404(manager, name, viewer)
        return {"employee": emp.name, "model": getattr(emp, "model", None) or None}

    @router.put("/{name}/model")
    def write_bot_model(
        name: str,
        req: BotModelRequest,
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """设置该员工的专用模型；``model_id`` 为 null 时清除（改回全局默认）。

        ``model_id`` 必须是在模型管理里真实存在的配置 id，否则 404；
        员工不存在或不在可见范围时同样 404。只存模型配置 id，不存 Key。
        """
        from ..ai.model_config import ModelConfigError, get_model_config_store

        _require(viewer)
        manager = _manager()
        emp = _writable_or_404(manager, name, viewer)
        model_id = (req.model_id or "").strip() or None
        if model_id is not None:
            try:
                get_model_config_store().get_public(model_id)
            except ModelConfigError as exc:
                if getattr(exc, "status_code", None) == 404:
                    raise _http(404, "model_not_found", f"模型配置不存在：{model_id}") from exc
                raise _http(400, "invalid_model", str(exc)) from exc
        try:
            manager._store().set_model(emp.name, model_id)
        except Exception as exc:  # noqa: BLE001 - 写库失败不报成功
            raise _http(500, "employee_model_store_write_failed", str(exc)) from exc
        return {"employee": emp.name, "model": model_id}

    # ── 试用期（S3-1）────────────────────────────────────────
    @router.get("/{name}/probation")
    def read_probation(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """试用期状态：state/级别/达标计数（口径见 src/ai/probation.py）。"""
        from ..ai.probation import probation_state

        _require(viewer)
        manager = _manager()
        emp = _visible_or_404(manager, name, viewer)
        return probation_state(emp)

    def _set_probation(
        name: str, target: str, req: Optional[ProbationStateRequest], viewer: Any
    ) -> Dict[str, Any]:
        from ..ai.probation import get_default_gate, normalise_probation

        principal = _require(viewer)
        manager = _manager()
        emp = _writable_or_404(manager, name, viewer)
        record = normalise_probation(getattr(emp, "probation", None))
        view = get_default_gate().set_state(
            record, target, by=principal or "owner", reason=(req.reason if req else "")
        )
        emp.probation = record
        manager._store().save(emp)
        view["bot"] = emp.name
        return view

    @router.post("/{name}/probation/promote")
    def promote_probation(
        name: str,
        req: Optional[ProbationStateRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """机主手动转正：立即脱离试用期闸门，记审计与 history。"""
        return _set_probation(name, "promoted", req, viewer)

    @router.post("/{name}/probation/demote")
    def demote_probation(
        name: str,
        req: Optional[ProbationStateRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """机主手动打回试用期：回到件件必审，连续达标计数清零。"""
        return _set_probation(name, "probation", req, viewer)

    # ── 纠错规矩（S3-2 纠错回路）────────────────────────────
    # 口径见 src/ai/correction_rules.py：规矩新增/撤销全记审计，
    # 撤销留痕不删史；列表默认给「对该 Bot 生效」的集合（全局+专属）。

    @router.get("/correction-rules/global")
    def list_global_correction_rules(
        include_revoked: bool = False, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """全局纠错规矩列表（对所有 Bot 生效）。"""
        from ..ai.correction_rules import GLOBAL_SCOPE, list_correction_rules

        _require(viewer)
        rules = list_correction_rules(
            GLOBAL_SCOPE, include_revoked=include_revoked
        )
        return {"bot": GLOBAL_SCOPE, "scope": "global", "rules": rules}

    @router.post("/correction-rules/global")
    def add_global_correction_rule(
        req: CorrectionRuleCreateRequest, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """沉淀一条全局纠错规矩（对所有 Bot 生效）。"""
        from ..ai.correction_rules import (
            GLOBAL_SCOPE,
            CorrectionRuleError,
            CorrectionRuleStoreError,
            add_correction_rule,
        )
        from .policy import principal_may_write

        principal = _require(viewer)
        # R5-1: global rules affect every employee -- a viewer
        # (read-only scopes only) may not write them.
        if not principal_may_write(principal):
            raise _http(403, "write_role_required", "该操作需要管理员或管理者权限，只读账号不能执行。")
        try:
            rule = add_correction_rule(
                GLOBAL_SCOPE, req.content, source=req.source, by=principal or "owner"
            )
        except CorrectionRuleError as exc:
            raise _http(400, "invalid_correction_rule", str(exc)) from exc
        except CorrectionRuleStoreError as exc:
            raise _http(500, "correction_rule_store_failed", str(exc)) from exc
        return {"rule": rule}

    @router.get("/{name}/correction-rules")
    def list_correction_rules_for_bot(
        name: str,
        include_revoked: bool = False,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """按 Bot 查规矩：默认返回对该 Bot 生效的全部（全局 + 专属）。"""
        from ..ai.correction_rules import list_correction_rules

        _require(viewer)
        manager = _manager()
        emp = _visible_or_404(manager, name, viewer)
        rules = list_correction_rules(
            effective_for=emp.name, include_revoked=include_revoked
        )
        return {"bot": emp.name, "rules": rules}

    @router.post("/{name}/correction-rules")
    def add_correction_rule_for_bot(
        name: str,
        req: CorrectionRuleCreateRequest,
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """把机主的一次纠正沉淀为该 Bot 的常驻规矩。"""
        from ..ai.correction_rules import (
            CorrectionRuleError,
            CorrectionRuleStoreError,
            add_correction_rule,
        )

        principal = _require(viewer)
        manager = _manager()
        emp = _writable_or_404(manager, name, viewer)
        try:
            rule = add_correction_rule(
                emp.name, req.content, source=req.source, by=principal or "owner"
            )
        except CorrectionRuleError as exc:
            raise _http(400, "invalid_correction_rule", str(exc)) from exc
        except CorrectionRuleStoreError as exc:
            raise _http(500, "correction_rule_store_failed", str(exc)) from exc
        return {"bot": emp.name, "rule": rule}

    @router.post("/{name}/correction-rules/{rule_id}/revoke")
    def revoke_correction_rule_for_bot(
        name: str,
        rule_id: str,
        req: Optional[CorrectionRuleRevokeRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """撤销一条规矩（可撤销该 Bot 专属或全局规矩）：留痕不删史。"""
        from ..ai.correction_rules import (
            CorrectionRuleError,
            CorrectionRuleStoreError,
            revoke_correction_rule,
        )

        principal = _require(viewer)
        manager = _manager()
        emp = _writable_or_404(manager, name, viewer)
        try:
            rule = revoke_correction_rule(
                rule_id, by=principal or "owner", reason=(req.reason if req else "")
            )
        except CorrectionRuleError as exc:
            raise _http(404, "correction_rule_not_found", str(exc)) from exc
        except CorrectionRuleStoreError as exc:
            raise _http(500, "correction_rule_store_failed", str(exc)) from exc
        return {"bot": emp.name, "rule": rule}

    @router.post("/correction-rules/{rule_id}/revoke")
    def revoke_correction_rule_global(
        rule_id: str,
        req: Optional[CorrectionRuleRevokeRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """按 id 撤销任意一条规矩（不经某个 Bot 的页面时用）。"""
        from ..ai.correction_rules import (
            CorrectionRuleError,
            CorrectionRuleStoreError,
            revoke_correction_rule,
        )

        principal = _require(viewer)
        try:
            rule = revoke_correction_rule(
                rule_id, by=principal or "owner", reason=(req.reason if req else "")
            )
        except CorrectionRuleError as exc:
            raise _http(404, "correction_rule_not_found", str(exc)) from exc
        except CorrectionRuleStoreError as exc:
            raise _http(500, "correction_rule_store_failed", str(exc)) from exc
        return {"rule": rule}

    return router


__all__ = ["build_router", "EXPORT_FORMAT", "EXPORT_VERSION"]
