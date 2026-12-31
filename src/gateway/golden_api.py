"""Golden-task regression HTTP surface (Hughes 2026-12-19).

Sole authority is src.evaluation.golden_regression.GoldenRegression,
which scores only through llm_eval.score_local; this module only adapts
HTTP. Admin-gated owner surface, same gate as evolution_api. Missing
outputs, no baseline, scorer unavailable or regression all report
blocked=true (fail-closed); no score is fabricated.

Production run (2026-12-20 转正): POST /run without ``outputs`` has the
configured real model answer every case -- resolved through Model Hub
runtime (``provider_for_agent``: employee binding > global default,
sole model authority, credentials by reference only). No model
configured or only a mock demo model => 503 honest guidance; an
invalid binding => 409, never a silent model switch. Explicit
``outputs`` remain accepted for owner-supplied answer sets.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..common.data_paths import workspace_store_path
from .policy import require_admin_principal

if TYPE_CHECKING:  # 启动路径不导入 evaluation（Windows 重导入 L07）
    from ..evaluation.golden_regression import GoldenRegression

router = APIRouter(prefix="/v1/golden", tags=["golden"],
                   dependencies=[Depends(require_admin_principal)])

_runner: Optional[GoldenRegression] = None


def get_runner() -> GoldenRegression:
    global _runner
    if _runner is None:
        # 首次请求才导入 evaluation 链；网关启动/监听不被其拖住。
        from ..evaluation.golden_regression import GoldenRegression

        path = workspace_store_path(
            "golden-regression.json", env_var="JARVIS_GOLDEN_STORE")
        _runner = GoldenRegression(store_path=str(path))
    return _runner


class RunBody(BaseModel):
    # Absent outputs => production run against the configured real
    # model (agent_id selects that employee's binding; empty = global
    # default). Present outputs => score the supplied answer set.
    outputs: Optional[Dict[str, str]] = None
    agent_id: str = ""


@router.get("/status")
def status() -> Dict[str, Any]:
    return get_runner().status()


@router.post("/run")
def run(body: RunBody) -> Dict[str, Any]:
    from ..evaluation.golden_regression import GoldenLedgerError

    if body.outputs is not None:
        try:
            return get_runner().run(body.outputs)
        except GoldenLedgerError as exc:
            raise HTTPException(
                status_code=409,
                detail={"code": "golden_ledger_unreadable",
                        "message": str(exc)})
    from ..evaluation.golden_regression import GoldenModelUnavailable
    from ..model_hub.runtime import provider_for_agent
    from ..model_hub.service import BindingInvalidError

    try:
        provider = provider_for_agent(body.agent_id)
    except BindingInvalidError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": getattr(exc, "code", None)
                    or "model_binding_invalid",
                    "message": str(exc) or "当前模型绑定不可用，"
                    "请到「连接模型」检查供应商配置"})
    try:
        return get_runner().run_with_provider(provider)
    except GoldenLedgerError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "golden_ledger_unreadable",
                    "message": str(exc)})
    except GoldenModelUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "golden_model_unavailable",
                    "message": str(exc)})


@router.post("/baseline")
def baseline() -> Dict[str, Any]:
    from ..evaluation.golden_regression import GoldenLedgerError

    try:
        return get_runner().set_baseline()
    except (ValueError, GoldenLedgerError) as exc:
        raise HTTPException(status_code=409, detail=str(exc))
