"""Golden-task regression HTTP surface (Hughes 2026-12-19).

Sole authority is src.evaluation.golden_regression.GoldenRegression,
which scores only through llm_eval.score_local; this module only adapts
HTTP. Admin-gated owner surface, same gate as evolution_api. Missing
outputs, no baseline, scorer unavailable or regression all report
blocked=true (fail-closed); no score is fabricated.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..common.data_paths import workspace_store_path
from ..evaluation.golden_regression import GoldenRegression
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/golden", tags=["golden"],
                   dependencies=[Depends(require_admin_principal)])

_runner: Optional[GoldenRegression] = None


def get_runner() -> GoldenRegression:
    global _runner
    if _runner is None:
        path = workspace_store_path(
            "golden-regression.json", env_var="JARVIS_GOLDEN_STORE")
        _runner = GoldenRegression(store_path=str(path))
    return _runner


class RunBody(BaseModel):
    outputs: Dict[str, str]


@router.get("/status")
def status() -> Dict[str, Any]:
    return get_runner().status()


@router.post("/run")
def run(body: RunBody) -> Dict[str, Any]:
    return get_runner().run(body.outputs)


@router.post("/baseline")
def baseline() -> Dict[str, Any]:
    try:
        return get_runner().set_baseline()
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
