"""
ADA Compute Intelligence for Jarvis AI OS (MASTER-SPEC 33-35).

§33 ADA: computational intelligence - Data / SQL / Python / Statistics / Anomaly ...
§34 Compute Engine pipeline: Question -> Data Discovery -> Permission ->
    Query/Code -> Sandbox -> Compute -> Verification -> Result.
§35 Code Execution MUST run inside the Compute Sandbox with CPU/Memory/Timeout limits.

This module reuses the existing sandbox (src.plugins.sandbox.backends) rather
than re-implementing isolation. run_python() executes real code via subprocess -
no simulation, no fake results (CODER-CONTRACT NO FAKE AI).

Capabilities that are not implemented (SQL engine, visualization, ...) are
returned honestly as NOT_IMPLEMENTED and never faked.
"""

from __future__ import annotations

import sys
import uuid
from typing import Any, Dict, List, Optional

from src.common.descriptive_stats import (
    descriptive_summary,
    zscore_outlier_indices,
)
from src.plugins.sandbox.backends.base import ExecutionResult, SandboxBackendResourceLimits
from src.plugins.sandbox.backends.subprocess_backend import SubprocessBackend
from .observability import observe
from .audit import audited

# Default sandbox limits for ad-hoc python execution.
_DEFAULT_TIMEOUT = 30
_DEFAULT_MEMORY_LIMIT = 128 * 1024 * 1024  # 128 MB


class ComputeEngine:
    """§34 minimal honest Compute Engine.

    Delegates actual code execution to the shared SubprocessBackend sandbox so
    every run is real, isolated and resource-bounded.
    """

    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"

    def __init__(self, backend: Optional[SubprocessBackend] = None):
        self._backend: SubprocessBackend = backend or SubprocessBackend()

    @observe("ada.compute_engine.run_python")
    @audited("p11.ada.run_python", module="src.ai.ada")
    def run_python(
        self,
        code: str,
        timeout: Optional[int] = None,
        memory_limit: Optional[int] = None,
        space_id: Optional[str] = None,
    ) -> ExecutionResult:
        """§35 Run Python code inside the Compute Sandbox (real subprocess).

        Args:
            code:         source passed to `python -c`
            timeout:      wall-clock seconds before the run is killed
            memory_limit: address-space cap in bytes (enforced on Unix; set
                          regardless so the limit is declared and traceable)
        """
        effective_timeout = timeout if timeout is not None else _DEFAULT_TIMEOUT
        effective_memory = memory_limit if memory_limit is not None else _DEFAULT_MEMORY_LIMIT

        limits = SandboxBackendResourceLimits(
            execution_time_limit=effective_timeout,
            memory_limit=effective_memory,
            network_access=False,
        )

        from .runtime_scope import resolve_space_id

        return self._backend.execute(
            execution_id=f"ada-py-{uuid.uuid4().hex[:12]}",
            command=[sys.executable, "-c", code],
            resource_limits=limits,
            timeout=effective_timeout,
            # Real Space binding: bound runtime scope wins over the
            # explicit argument; neither is REJECTED by the backend
            # gate, never executed unattributed.
            space_id=resolve_space_id(space_id),
        )

    @observe("ada.compute_engine.analyze")
    def analyze(self, data: List[float]) -> Dict[str, float]:
        """Real descriptive statistics via the TS dual-engine core.

        Returns count/mean/median/std/min/max/sum. std is the sample
        standard deviation (n-1). Empty input returns a zeroed summary
        with count 0. Non-finite/non-numeric samples fail closed with
        ``DescriptiveStatsError`` (never NaN/Inf pollution).
        """
        return descriptive_summary(data)

    def detect_anomalies(self, data: List[float], threshold: float = 2.0) -> List[int]:
        """Real z-score anomaly detection via the TS dual-engine core.

        Returns the indices of points whose |z| exceeds `threshold`
        (default 2.0 == ~95% for normal data). Needs >= 2 points and a
        non-zero sample std; otherwise no anomalies can be defined.
        Invalid samples/threshold fail closed, never silently empty.
        """
        return zscore_outlier_indices(data, threshold)

    @observe("ada.compute_engine.run_sql")
    def _not_implemented(self, prefix: str, capability: str,
                         message: str) -> ExecutionResult:
        """未实现面诚实失败唯一判定（backend-five24）：不编造成功。"""
        return ExecutionResult(
            execution_id=f"ada-{prefix}-{uuid.uuid4().hex[:12]}",
            success=False,
            exit_code=-1,
            error=f"{self.NOT_IMPLEMENTED}: {message}",
            backend_info={"engine": "ada", "capability": capability},
        )

    def run_sql(self, query: str, *args: Any, **kwargs: Any) -> ExecutionResult:
        """SQL execution - NOT implemented. Honest failure, no fabrication."""
        return self._not_implemented(
            "sql", "sql", "SQL engine not available in this build")

    def visualize(self, data: Any, *args: Any, **kwargs: Any) -> ExecutionResult:
        """Visualization - NOT implemented. Honest failure, no fabrication."""
        return self._not_implemented(
            "viz", "visualization",
            "visualization not available in this build")
