"""工作流编排 HTTP 接口（``/v1/workflow*``）。

设计边界
========
* 这里**只做 HTTP 翻译**：校验 → store → runtime，不写业务状态机。
* 鉴权复用主应用挂在 ``include_router`` 层的人类主权闸门；可见范围复用
  ``ai_management._as_viewer`` 的同一口径（看不见与不存在同为 404）。
* 路由前缀用 ``/v1/workflow``（单数）而不是 ``/v1/workflows``：后者已被
  ``GET /v1/workflows/{goal_id}`` 占用，``/runs`` 会被它先匹配走。
"""

from __future__ import annotations

import copy
import logging
import time
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from src._time import epoch_local_text_or_none as _iso
from src.common.coded_error import CodedError
from src.common.deadline_value import wall_deadline
from src.common.query_value import query_offset
from src.common.filter_value import enum_filter, normalize_filter_text
from src.workflow.definition import (
    NODE_TYPES,
    NODE_TYPE_LABELS,
    builtin_submit_approve_execute_archive,
    normalise_definition,
)
from src.workflow.engine import get_workflow_runtime
from src.workflow.scheduler import get_workflow_scheduler
from src.workflow.store import RUN_STATUSES, get_workflow_store

from .idempotency import idempotent_response
from src.common.bool_value import parse_bool
from src.common.workflow_value import (
    owners_or_none,
    workflow_graph_out,
    workflow_http_error_parts,
    workflow_space_or_none,
    workflow_version_or_none,
)

logger = logging.getLogger(__name__)


class EnableRequest(BaseModel):
    enabled: bool = Field(description="true=启用，false=停用（停用后不能再启动新运行）")


class DuplicateRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=128)


class RunRequest(BaseModel):
    inputs: Dict[str, Any] = Field(default_factory=dict, description="本次运行的输入变量")
    trigger_payload: Dict[str, Any] = Field(default_factory=dict)
    # 吉祥物归属：本次运行派给哪位员工。服务端校验员工存在后盖
    # inputs.bot_id（覆盖 inputs 自带归属键防冒充）；审批节点
    # requested/decided/expired 据此进/出 awaiting_approval。
    bot_id: str = Field(default="", max_length=128)


class FireEventRequest(BaseModel):
    payload: Dict[str, Any] = Field(default_factory=dict)


def _no_viewer() -> None:  # pragma: no cover - 没有注入鉴权时的兜底
    return None


def _owners_for(viewer: Any) -> Optional[List[str]]:
    from .ai_management import _as_viewer, default_account_id

    real = _as_viewer(viewer)
    if real is None:
        return None
    subtree = owners_or_none(real.subtree) or []
    principal = real.principal if isinstance(real.principal, str) else ""
    owners = {principal, *subtree}
    if real.standalone:
        owners.add(default_account_id())
    return sorted(item for item in owners if item)


def _viewer_identity(viewer: Any) -> str:
    from .ai_management import _as_viewer

    real = _as_viewer(viewer)
    if real is None:
        return ""
    return real.principal if isinstance(real.principal, str) else ""


def _is_root(viewer: Any) -> bool:
    from .ai_management import _as_viewer

    real = _as_viewer(viewer)
    return bool(real is not None and real.is_root)


def _run_space_ok(viewer: Any, run: Dict[str, Any]) -> bool:
    """运行 Space 成员门（space_guard 单权威）：space-bound 运行
    非 root 调用者须本人是该 Space 成员——owner/祖先子树命中、
    被移出成员都不绕门；root/内部无 viewer 不限域，无 Space
    运行口径不变（routines/tasks 同口径）。"""
    from .ai_management import _as_viewer
    from .space_guard import entity_space_member_ok

    real = _as_viewer(viewer)
    if real is None:
        return True
    return entity_space_member_ok(
        real.principal, run.get("space_id"), is_root=real.is_root)


def _definition_space_id(record: Dict[str, Any]) -> str:
    return workflow_graph_out(record.get("definition"))["space_id"]


def _definition_space_ok(viewer: Any, record: Dict[str, Any]) -> bool:
    """定义 Space 成员门（与运行同一单权威）：space-bound 定义
    非 root 调用者须本人是该 Space 成员，owner/子树命中不绕门；
    无 Space 定义沿既有 owner 口径。"""
    return _run_space_ok(viewer, {"space_id": _definition_space_id(record)})


def _claim_space(viewer: Any, payload: Dict[str, Any],
                 fallback: str = "") -> str:
    """保存/新建时认领 Space 绑定：payload 自报或沿用既有绑定。

    非成员自报他 Space 与不存在同形 404（不泄漏存在性）；
    返回经成员门确认的 space_id（空 = 无 Space 定义）。
    """
    judged = workflow_space_or_none(payload.pop("space_id", ""))
    if judged is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "workflow_not_found", "message": "流程不存在"},
        )
    claimed = judged or fallback
    if claimed and not _run_space_ok(viewer, {"space_id": claimed}):
        raise HTTPException(
            status_code=404,
            detail={"code": "workflow_not_found", "message": "流程不存在"},
        )
    return claimed


def _visible_space_ids(viewer: Any):
    from .ai_management import _as_viewer
    from .space_guard import viewer_visible_space_ids

    return viewer_visible_space_ids(_as_viewer(viewer))


def _http_from(exc: Exception) -> HTTPException:
    if isinstance(exc, CodedError):
        return exc.http_exception()
    status_code, code, message = workflow_http_error_parts(exc)
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _stamp_times(item: Dict[str, Any]) -> Dict[str, Any]:
    for source, target in (
        ("created_at", "created_at_text"),
        ("updated_at", "updated_at_text"),
        ("started_at", "started_at_text"),
        ("finished_at", "finished_at_text"),
        ("expires_at", "expires_at_text"),
        ("decided_at", "decided_at_text"),
        ("last_fired_at", "last_fired_at_text"),
        ("next_due_at", "next_due_at_text"),
    ):
        if source in item:
            item[target] = _iso(item[source])
    return item


def _definition_summary(record: Dict[str, Any]) -> Dict[str, Any]:
    graph = workflow_graph_out(record.get("definition"))
    version = workflow_version_or_none(record.get("version"))
    item = {
        "def_id": record["def_id"] if isinstance(
            record.get("def_id"), str) else "",
        "name": record.get("name") if isinstance(
            record.get("name"), str) else "",
        "description": record.get("description") if isinstance(
            record.get("description"), str) else "",
        "enabled": parse_bool(record.get("enabled", True), True),
        "version": version if version is not None else 1,
        "owner_account_id": record.get("owner_account_id") if isinstance(
            record.get("owner_account_id"), str) else "",
        "created_by": record.get("created_by") if isinstance(
            record.get("created_by"), str) else "",
        "created_at": record.get("created_at"),
        "updated_at": record.get("updated_at"),
        "node_count": len(graph["nodes"]),
        "node_types": graph["node_types"],
        "edge_count": len(graph["edges"]),
        "triggers": graph["triggers"],
        "nodes": graph["nodes"],
        "edges": graph["edges"],
        "variables": graph["variables"],
        # 图编辑往返凭据：schema/space 绑定随定义下发，前端只透传。
        "schema_version": graph["schema_version"],
        "space_id": graph["space_id"],
    }
    return _stamp_times(item)


def _run_summary(run: Dict[str, Any]) -> Dict[str, Any]:
    graph = workflow_graph_out(run.get("definition"))

    def _text(key: str, default: str = "") -> str:
        value = run.get(key)
        return value if isinstance(value, str) else default

    def _dict(key: str) -> Dict[str, Any]:
        value = run.get(key)
        return value if isinstance(value, dict) else {}

    version = workflow_version_or_none(run.get("def_version"))
    return _stamp_times(
        {
            "run_id": _text("run_id"),
            "def_id": _text("def_id"),
            "def_version": version if version is not None else 1,
            "name": _text("name"),
            "status": _text("status"),
            "outcome": _text("outcome"),
            "trigger_type": _text("trigger_type", "manual") or "manual",
            "trigger_payload": _dict("trigger_payload"),
            "inputs": _dict("inputs"),
            "owner_account_id": _text("owner_account_id"),
            "submitted_by": _text("submitted_by"),
            "space_id": workflow_space_or_none(run.get("space_id")) or "",
            "durable_state": _text("durable_state"),
            "current_node_id": run.get("current_node_id") if isinstance(
                run.get("current_node_id"), str) else None,
            "error": run.get("error") if isinstance(
                run.get("error"), str) else None,
            "error_code": run.get("error_code") if isinstance(
                run.get("error_code"), str) else None,
            "created_at": run.get("created_at"),
            "started_at": run.get("started_at"),
            "finished_at": run.get("finished_at"),
            "node_count": len(graph["nodes"]),
        }
    )


def _await_settled(store: Any, run_id: str, *, timeout: float = 1.2) -> Optional[Dict[str, Any]]:
    """短暂等待运行离开 pending/running，让"立刻卡审批"的流程在响应里可见。"""
    deadline = wall_deadline(timeout, 1.2, high=60.0)
    run = store.get_run(run_id)
    while run is not None and run.get("status") in ("pending", "running"):
        if time.time() >= deadline:
            break
        time.sleep(0.02)
        run = store.get_run(run_id)
    return run


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/v1/workflow", tags=["workflow"])

    # 路由装配**不**启动调度器（S3-5 根因修复）：``get_workflow_scheduler()``
    # 的构造会立刻打开工作流 SQLite 并建表，而 ``src.gateway.main`` 在模块
    # 导入期就 ``app = get_app()`` —— 于是任何首次导入 ``src.gateway`` 的
    # 代码路径（备份命令、测试夹具、脚本）都会以「当时的数据目录」为目标
    # 新建 ``jarvis_workflows.db``，让数据目录在备份枚举前被装配副作用污染
    # （实测：升级备份用例单跑时清单多出该库，同文件内跑因单例已在别处
    # 绑定而通过 —— 顺序依赖潜伏缺陷）。
    # 调度器改由网关 ``lifespan`` 在应用真正启动时拉起、关停时停掉；
    # ``/triggers/tick`` 与 ``/triggers/fire`` 端点本身会按需构造调度器，
    # 手动模式不受影响。`JARVIS_WORKFLOW_SCHEDULER=0` 的语义不变。

    def _store():
        return get_workflow_store()

    def _runtime():
        return get_workflow_runtime()

    def _require_definition(def_id: str, viewer: Any) -> Dict[str, Any]:
        record = _store().get_definition(def_id)
        owners = _owners_for(viewer)
        if record is None or (owners is not None and record.get("owner_account_id") not in owners) or not _definition_space_ok(viewer, record):
            raise HTTPException(
                status_code=404,
                detail={"code": "workflow_not_found", "message": f"流程不存在：{def_id}"},
            )
        return record

    def _require_run(run_id: str, viewer: Any) -> Dict[str, Any]:
        run = _store().get_run(run_id)
        owners = _owners_for(viewer)
        if run is None or (owners is not None and run.get("owner_account_id") not in owners) or not _run_space_ok(viewer, run):
            raise HTTPException(
                status_code=404,
                detail={"code": "run_not_found", "message": f"运行实例不存在：{run_id}"},
            )
        return run

    # ── 概览 / 模板 ─────────────────────────────────────────

    @router.get("/summary")
    def workflow_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        return _store().summary(
            owners=_owners_for(viewer),
            visible_space_ids=_visible_space_ids(viewer))

    @router.get("/node-types")
    def node_types(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        return {
            "types": [
                {"type": node_type, "label": NODE_TYPE_LABELS[node_type]}
                for node_type in NODE_TYPES
            ]
        }

    @router.get("/templates")
    def templates(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        return {"templates": [builtin_submit_approve_execute_archive()]}

    # ── 定义 ────────────────────────────────────────────────

    @router.get("/definitions")
    def list_definitions(
        include_disabled: bool = Query(default=True),
        limit: int = Query(default=100, ge=1, le=300),
        offset: int = Query(default=0, ge=0),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        records = _store().list_definitions(
            owners=_owners_for(viewer),
            include_disabled=include_disabled,
            limit=limit,
            offset=query_offset(offset),
        )
        visible = [r for r in records if _definition_space_ok(viewer, r)]
        return {"definitions": [_definition_summary(record) for record in visible]}

    @router.post("/definitions", status_code=201)
    def create_definition(
        payload: Dict[str, Any] = Body(...),
        viewer: Any = Depends(write_dependency),
        idempotency_key: Optional[str] = Header(
            None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """建定义（Idempotency-Key 同键同体只建一份，回放原定义）。"""
        principal = _viewer_identity(viewer)
        owners = _owners_for(viewer)
        owner = principal or (owners[0] if owners else "")
        fingerprint_body = copy.deepcopy(payload)
        space_id = _claim_space(viewer, payload)

        def _do():
            try:
                definition = normalise_definition(
                    payload, owner_account_id=owner, created_by=principal,
                    space_id=space_id or None,
                )
                if space_id:
                    definition["space_id"] = space_id
                record = _store().create_definition(
                    definition, owner_account_id=owner,
                    created_by=principal
                )
            except Exception as exc:  # noqa: BLE001 - 统一翻译成 HTTP
                raise _http_from(exc)
            return {"definition": _definition_summary(record)}

        return idempotent_response(
            owner, idempotency_key, "POST", "/v1/workflow/definitions",
            fingerprint_body, 201, _do)

    @router.get("/definitions/{def_id}")
    def get_definition(def_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        record = _require_definition(def_id, viewer)
        return {"definition": _definition_summary(record)}

    @router.put("/definitions/{def_id}")
    def update_definition(
        def_id: str,
        payload: Dict[str, Any] = Body(...),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        record = _require_definition(def_id, viewer)
        expected = payload.pop("expected_version", None)
        if expected is not None and (
                isinstance(expected, bool)
                or not isinstance(expected, int) or expected < 1):
            raise HTTPException(status_code=400, detail={
                "code": "invalid_expected_version",
                "message": "expected_version 必须是正整数版本号"})
        space_id = _claim_space(
            viewer, payload, fallback=_definition_space_id(record))
        try:
            definition = normalise_definition(
                payload,
                owner_account_id=str(record.get("owner_account_id") or ""),
                created_by=str(record.get("created_by") or ""),
                space_id=space_id or None,
            )
            if space_id:
                definition["space_id"] = space_id
            updated = _store().update_definition(
                def_id, definition, expected_version=expected)
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)
        return {"definition": _definition_summary(updated)}

    @router.post("/definitions/{def_id}/enable")
    def enable_definition(
        def_id: str,
        payload: EnableRequest,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        _require_definition(def_id, viewer)
        try:
            updated = _store().set_definition_enabled(def_id, payload.enabled)
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)
        return {"definition": _definition_summary(updated)}

    @router.post("/definitions/{def_id}/duplicate", status_code=201)
    def duplicate_definition(
        def_id: str,
        payload: Optional[DuplicateRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(
            None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """复制定义（Idempotency-Key 同键同体只复制一份，回放原副本）。"""
        record = _require_definition(def_id, viewer)
        source = copy.deepcopy(record.get("definition") or {})
        source["name"] = (payload.name if payload and payload.name else f"{record.get('name', '')}（副本）")
        principal = _viewer_identity(viewer)
        space_id = _claim_space(viewer, source)

        def _do():
            try:
                definition = normalise_definition(
                    source,
                    owner_account_id=str(
                        record.get("owner_account_id") or ""),
                    created_by=principal or str(
                        record.get("created_by") or ""),
                    space_id=space_id or None,
                )
                if space_id:
                    definition["space_id"] = space_id
                created = _store().create_definition(
                    definition,
                    owner_account_id=str(
                        record.get("owner_account_id") or ""),
                    created_by=definition.get("created_by") or principal,
                )
            except Exception as exc:  # noqa: BLE001
                raise _http_from(exc)
            return {"definition": _definition_summary(created)}

        return idempotent_response(
            principal or str(record.get("owner_account_id") or ""),
            idempotency_key, "POST",
            f"/v1/workflow/definitions/{def_id}/duplicate",
            {"name": source["name"]}, 201, _do)

    @router.get("/definitions/{def_id}/export")
    def export_definition(def_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        record = _require_definition(def_id, viewer)
        definition = copy.deepcopy(record.get("definition") or {})
        for key in ("owner_account_id", "created_by"):
            definition.pop(key, None)
        return {
            "kind": "jarvis.workflow.definition",
            "schema_version": definition.get("schema_version", 1),
            "exported_at": _iso(__import__("time").time()),
            "definition": definition,
        }

    @router.post("/import", status_code=201)
    def import_definition(
        payload: Dict[str, Any] = Body(...),
        viewer: Any = Depends(write_dependency),
        idempotency_key: Optional[str] = Header(
            None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """导入定义（Idempotency-Key 同键同体只导入一份，回放原定义）。"""
        fingerprint_body = copy.deepcopy(payload)
        raw = payload.get("definition") if isinstance(payload.get("definition"), dict) else payload
        raw = dict(raw)
        principal = _viewer_identity(viewer)
        owners = _owners_for(viewer)
        owner = principal or (owners[0] if owners else "")
        space_id = _claim_space(viewer, raw)

        def _do():
            try:
                definition = normalise_definition(
                    raw, owner_account_id=owner, created_by=principal,
                    space_id=space_id or None,
                )
                if space_id:
                    definition["space_id"] = space_id
                record = _store().create_definition(
                    definition, owner_account_id=owner,
                    created_by=principal
                )
            except Exception as exc:  # noqa: BLE001
                raise _http_from(exc)
            return {"definition": _definition_summary(record)}

        return idempotent_response(
            owner, idempotency_key, "POST", "/v1/workflow/import",
            fingerprint_body, 201, _do)

    # ── 运行实例 ────────────────────────────────────────────

    @router.post("/definitions/{def_id}/run", status_code=201)
    def run_definition(
        def_id: str,
        payload: Optional[RunRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        record = _require_definition(def_id, viewer)
        body = payload or RunRequest()
        inputs = dict(body.inputs or {})
        # 归属键只认服务端盖章：先剥掉客户端自带的，再按 bot_id
        # 确证写入（普通 workflow 节点审批的 awaiting 生产者）。
        # Space 同理：客户端 inputs 里的 space 键剥除，durable
        # 身份只认员工记录的 space_id 服务端盖章，防冒充他 Space。
        for key in ("from_bot", "bot_id", "agent_id", "employee_id",
                    "space_id", "space"):
            inputs.pop(key, None)
        space_id = ""
        if str(body.bot_id or "").strip():
            from src.avatar_state_adapters import (
                resolve_bot_space_id,
                resolve_known_bot_id,
            )

            resolved = resolve_known_bot_id(body.bot_id)
            if not resolved:
                raise HTTPException(status_code=422, detail={
                    "code": "unknown_bot",
                    "message": f"没有这位员工：{body.bot_id}，不能把流程派给他。"})
            space_id = resolve_bot_space_id(resolved)
            # 自报他 Space 员工派活不绕成员门：非成员与未知员工
            # 同形 422，不泄漏员工/Space 存在性，零运行落库。
            if not _run_space_ok(viewer, {"space_id": space_id}):
                raise HTTPException(status_code=422, detail={
                    "code": "unknown_bot",
                    "message": f"没有这位员工：{body.bot_id}，不能把流程派给他。"})
            inputs["bot_id"] = resolved
        try:
            run = _runtime().start_run(
                record,
                trigger_type="manual",
                trigger_payload=body.trigger_payload,
                inputs=inputs,
                submitted_by=_viewer_identity(viewer),
                owner_account_id=str(record.get("owner_account_id") or ""),
                space_id=space_id,
            )
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)
        # 让最常见的"第一步就卡审批"在响应里就体现出来，前端不用先闪一下 pending。
        run = _await_settled(_store(), str(run["run_id"]), timeout=1.2) or run
        return {"run": _run_summary(run)}

    @router.get("/runs")
    def list_runs(
        def_id: Optional[str] = Query(default=None),
        status: Optional[str] = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        try:
            status = enum_filter(status, RUN_STATUSES)
            def_id = normalize_filter_text(def_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_status",
                "message": f"未知运行状态：{status}；可选 "
                           f"{', '.join(RUN_STATUSES)}"}) from exc
        runs = _store().list_runs(
            owners=_owners_for(viewer),
            def_id=def_id,
            status=status,
            limit=limit,
            offset=query_offset(offset),
            visible_space_ids=_visible_space_ids(viewer),
        )
        return {"runs": [_run_summary(run) for run in runs]}

    @router.get("/runs/{run_id}")
    def get_run(run_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        run = _require_run(run_id, viewer)
        steps = [_stamp_times(step) for step in _store().list_steps(run_id)]
        approvals = [
            _stamp_times(approval)
            for approval in _store().list_approvals(run_id=run_id, limit=50)
        ]
        return {"run": _run_summary(run), "steps": steps, "approvals": approvals}

    @router.get("/runs/{run_id}/recovery-status")
    def get_run_recovery_status(
        run_id: str,
        space_id: Optional[str] = Query(default=None, max_length=200),
        workflow_id: Optional[str] = Query(default=None, max_length=400),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """运行恢复状态只读出口（工作页消费 durable 契约，唯一出口）。

        可见范围与运行详情同口径（看不见与不存在同为 404）。
        Space 只认 run 记录的服务端盖章（engine recovery_status），
        归属账号不是 Space、绝不冒充；无 Space 身份如实 no_space。
        客户端 space_id/workflow_id 只作一致性校验，不符中性 404。
        """
        run = _require_run(run_id, viewer)
        not_found = HTTPException(
            status_code=404,
            detail={"code": "run_not_found",
                    "message": f"运行实例不存在：{run_id}"})
        server_space = str(run.get("space_id") or "")
        if space_id is not None and space_id != server_space:
            raise not_found
        try:
            status = _runtime().recovery_status(run_id)
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)
        if workflow_id is not None and workflow_id != str(status.get("workflow_id") or ""):
            raise not_found
        return status

    @router.post("/runs/{run_id}/cancel")
    def cancel_run(
        run_id: str,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        _require_run(run_id, viewer)
        try:
            run = _runtime().cancel_run(
                run_id, cancelled_by=_viewer_identity(viewer) or "anonymous"
            )
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)
        return {"run": _run_summary(run)}

    # ── 触发 ────────────────────────────────────────────────

    @router.post("/triggers/tick")
    def trigger_tick(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "root_required", "message": "只有主账号可以手动推进触发器"},
            )
        try:
            return get_workflow_scheduler().tick()
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)

    @router.post("/events/{event_name}/fire")
    def fire_event(
        event_name: str,
        payload: Optional[FireEventRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        body = payload or FireEventRequest()
        # R5-1: firing a workflow event is a shared write -- a viewer
        # (read-only scopes only) may not do it. ``viewer is None`` only
        # happens on direct in-process calls without a request principal;
        # those keep the old behaviour.
        from .ai_management import _as_viewer
        from .policy import principal_may_write

        real_viewer = _as_viewer(viewer)
        if real_viewer is not None:
            if not principal_may_write(real_viewer.principal):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "code": "WRITE_ROLE_REQUIRED",
                        "message": "该操作需要管理员或管理者权限，只读账号不能执行。",
                    },
                )
        try:
            started = get_workflow_scheduler().fire_event(event_name, body.payload)
        except Exception as exc:  # noqa: BLE001
            raise _http_from(exc)
        return {"event": event_name, "started": started}

    return router
