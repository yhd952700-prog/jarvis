"""SandBox backend models for jarvis AI OS plugins"""

from typing import Dict, Any, Optional
from enum import Enum
from datetime import datetime
import uuid
from src._time import utc_now
from src.common.sandbox_value import (
    bounded_positive_int, bounded_positive_number,
    exit_code_or_none, metadata_or_empty, nonneg_int_or_zero,
    text_or_empty, true_flag)


class SandboxStatus(str, Enum):
    """Sandbox execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ResourceLimits:
    """Resource limits for sandbox execution."""

    def __init__(
        self,
        cpu_quota: Optional[int] = None,
        memory_limit: Optional[int] = None,
        pids_limit: Optional[int] = None,
        execution_time_limit: Optional[int] = None,
        network_access: bool = False,
    ):
        # Shape judgement (sandbox-check): stored "false" never
        # grants network; garbage limits read as none declared.
        self.cpu_quota = bounded_positive_number(cpu_quota, high=1024.0)
        self.memory_limit = bounded_positive_int(
            memory_limit, high=1 << 48)
        self.pids_limit = bounded_positive_int(
            pids_limit, high=1_000_000)
        self.execution_time_limit = bounded_positive_int(
            execution_time_limit, high=86_400)
        self.network_access = true_flag(network_access)

    def to_dict(self) -> Dict[str, Any]:
        """Serialise resource limits for on-disk persistence / hashing."""
        return {
            "cpu_quota": self.cpu_quota,
            "memory_limit": self.memory_limit,
            "pids_limit": self.pids_limit,
            "execution_time_limit": self.execution_time_limit,
            "network_access": self.network_access,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResourceLimits":
        """Reconstruct resource limits (unknown keys are ignored)."""
        if not isinstance(data, dict):
            return cls()
        return cls(
            cpu_quota=data.get("cpu_quota"),
            memory_limit=data.get("memory_limit"),
            pids_limit=data.get("pids_limit"),
            execution_time_limit=data.get("execution_time_limit"),
            network_access=data.get("network_access", False),
        )


class SandboxExecutionContext:
    """Context for a sandbox execution."""

    def __init__(
        self,
        plugin_id: str,
        sandbox_id: str,
        limits: Optional[ResourceLimits] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None,
        execution_id: Optional[str] = None,
        status: Any = None,
        exit_code: Optional[int] = None,
        error_message: Optional[str] = None,
        output: Optional[str] = None,
        end_time: Optional[datetime] = None,
    ):
        self.plugin_id = text_or_empty(plugin_id, high=200)
        self.sandbox_id = text_or_empty(sandbox_id, high=200)
        self.limits = limits if isinstance(limits, ResourceLimits) \
            else ResourceLimits()
        self.metadata = metadata_or_empty(metadata)
        self.created_at = created_at if isinstance(created_at, datetime) \
            else utc_now()
        # Stable id for this execution. The store uses it as the dict key, so it
        # MUST be persisted and restored verbatim (a fresh uuid on reload would
        # break the on-disk -> reload hash-chain round-trip).
        self.execution_id = (execution_id[:200]
                             if isinstance(execution_id, str)
                             and execution_id else str(uuid.uuid4()))
        # Runtime outcome fields, populated by PluginSandboxStore.store_result.
        if isinstance(status, str):
            try:
                status = SandboxStatus(status.strip().lower())
            except ValueError:
                status = None
        elif not isinstance(status, SandboxStatus):
            status = None
        self.status = status
        self.exit_code = exit_code_or_none(exit_code)
        self.error_message = (error_message
                              if isinstance(error_message, str) else None)
        self.output = output if isinstance(output, str) else None
        self.end_time = end_time if isinstance(end_time, datetime) else None

    def to_dict(self) -> Dict[str, Any]:
        """Serialise the context (used for persistence and hash-chain input)."""
        return {
            "execution_id": self.execution_id,
            "plugin_id": self.plugin_id,
            "sandbox_id": self.sandbox_id,
            "limits": self.limits.to_dict() if self.limits else None,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "status": self.status.value if isinstance(self.status, Enum) else self.status,
            "exit_code": self.exit_code,
            "error_message": self.error_message,
            "output": self.output,
            "end_time": self.end_time.isoformat() if self.end_time else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SandboxExecutionContext":
        """Reconstruct a context from its serialised form."""
        if not isinstance(data, dict):
            data = {}
        raw_limits = data.get("limits")
        limits = (ResourceLimits.from_dict(raw_limits)
                  if isinstance(raw_limits, dict) else None)

        def _parse_dt(value):
            if not isinstance(value, str) or not value:
                return None
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                return None

        return cls(
            plugin_id=data.get("plugin_id", ""),
            sandbox_id=data.get("sandbox_id", ""),
            limits=limits,
            metadata=data.get("metadata") or {},
            created_at=_parse_dt(data.get("created_at")),
            execution_id=data.get("execution_id"),
            status=data.get("status"),
            exit_code=data.get("exit_code"),
            error_message=data.get("error_message"),
            output=data.get("output"),
            end_time=_parse_dt(data.get("end_time")),
        )


class SandboxResult:
    """Result of a sandbox execution."""

    def __init__(
        self,
        sandbox_id: str,
        status: SandboxStatus,
        stdout: str = "",
        stderr: str = "",
        exit_code: int = 0,
        duration_ms: int = 0,
        metadata: Optional[Dict[str, Any]] = None,
        execution_id: Optional[str] = None,
    ):
        self.sandbox_id = text_or_empty(sandbox_id, high=200)
        if isinstance(status, str):
            try:
                status = SandboxStatus(status.strip().lower())
            except ValueError:
                status = SandboxStatus.FAILED
        elif not isinstance(status, SandboxStatus):
            status = SandboxStatus.FAILED
        self.status = status
        self.stdout = text_or_empty(stdout)
        self.stderr = text_or_empty(stderr)
        self.exit_code = exit_code_or_none(exit_code)
        self.duration_ms = nonneg_int_or_zero(duration_ms)
        self.metadata = metadata_or_empty(metadata)
        # Stable execution id; the store keys results by this, so it must round
        # -trip through persistence just like SandboxExecutionContext.
        self.execution_id = (execution_id[:200]
                             if isinstance(execution_id, str)
                             and execution_id else str(uuid.uuid4()))

    @property
    def success(self) -> bool:
        """Only a completed run is a success (store stats read this)."""
        return self.status is SandboxStatus.COMPLETED

    def to_dict(self) -> Dict[str, Any]:
        """Serialise the result (status is stored as its enum value)."""
        return {
            "execution_id": self.execution_id,
            "sandbox_id": self.sandbox_id,
            "status": self.status.value if isinstance(self.status, Enum) else self.status,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "exit_code": self.exit_code,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SandboxResult":
        """Reconstruct a result from its serialised form."""
        if not isinstance(data, dict):
            data = {}
        return cls(
            sandbox_id=data.get("sandbox_id", ""),
            status=data.get("status"),
            stdout=data.get("stdout", ""),
            stderr=data.get("stderr", ""),
            exit_code=data.get("exit_code", 0),
            duration_ms=data.get("duration_ms", 0),
            metadata=data.get("metadata") or {},
            execution_id=data.get("execution_id"),
        )
