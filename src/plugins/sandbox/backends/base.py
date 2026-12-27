"""
Sandbox Backend Abstract Interface for Jarvis AI OS

Defines the contract all sandbox backends must implement.
Supports: gVisor (runsc), Docker, subprocess fallback.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from enum import Enum

from src.common.sandbox_value import (
    bounded_positive_int, bounded_positive_number, command_list,
    dict_or_empty, exit_code_or_none, finite_nonneg_number_or_none,
    readonly_flag, str_list, text_or_empty, true_flag)


class SandboxBackendType(str, Enum):
    """Supported sandbox backend types."""
    GVISOR = "gvisor"        # Google gVisor (runsc)
    DOCKER = "docker"        # Docker containers
    SUBPROCESS = "subprocess"  # Process isolation fallback
    KATA = "kata"            # Kata Containers (future)
    # Rust 写的受限 Python 解释器（pydantic/monty），给 AI 生成的代码跑。
    # 保留 / S5 状态：**已登记但当前不可实例化** —— 详见 monty_backend.py 的探测逻辑。
    MONTY = "monty"
    # RestrictedPython：CPython 源码受限编译（ZPL-2.1）。见 restricted_python_backend.py。
    # 它提供的是**能力隔离**（无 import / open），**不是**资源隔离 —— 请勿对外宣称"沙箱"。
    RESTRICTED_PYTHON = "restricted_python"


class ExecutionStatus(str, Enum):
    """一次执行的**结果性质** —— `success: bool` 表达不了的那部分。

    `success` 只有两个值，于是「被拒绝」「不支持」「后端没装」全都被压成 False，
    与「真的跑了但失败」无法区分。贾维斯要的不是"执行失败"，而是"我们明确地、有
    理由地不执行" —— 这两件事的下游处理完全不同，压成一个布尔就是谎报。
    """
    SUCCESS = "success"              # 真的执行了，并成功
    FAILED = "failed"                # 真的执行了，但失败
    TIMEOUT = "timeout"              # 真的执行了，但超时
    REJECTED = "rejected"            # 判定为危险，拒绝执行（主动拦截）
    UNSUPPORTED = "unsupported"      # 这类操作本后端不做
    BACKEND_UNAVAILABLE = "backend_unavailable"  # 后端没装/不可用 —— 不是失败


class SandboxBackendStatus(str, Enum):
    """Backend health status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


class SandboxBackendResourceLimits:
    """Resource limits for sandbox execution."""

    def __init__(
        self,
        cpu_limit: Optional[float] = None,        # CPU cores
        memory_limit: Optional[int] = None,        # bytes
        execution_time_limit: Optional[int] = None,  # seconds
        network_access: bool = False,
        file_system_access: bool = False,
        max_output_size: Optional[int] = None,     # bytes
        max_pids: Optional[int] = None,            # max processes
        tmpfs_size: Optional[int] = None,          # tmpfs in bytes
        read_only_rootfs: bool = True,
        allowed_syscalls: Optional[List[str]] = None,  # seccomp whitelist
    ):
        # Shape judgement (sandbox-check): a stored "false" never
        # grants network/filesystem, garbage limits read as no limit
        # declared (never crash a backend, never unbounded), and the
        # rootfs stays read-only unless the real False was passed.
        self.cpu_limit = bounded_positive_number(cpu_limit, high=1024.0)
        self.memory_limit = bounded_positive_int(
            memory_limit, high=1 << 48)
        self.execution_time_limit = bounded_positive_int(
            execution_time_limit, high=86_400)
        self.network_access = true_flag(network_access)
        self.file_system_access = true_flag(file_system_access)
        self.max_output_size = bounded_positive_int(
            max_output_size, high=1 << 40)
        self.max_pids = bounded_positive_int(max_pids, high=1_000_000)
        self.tmpfs_size = bounded_positive_int(tmpfs_size, high=1 << 48)
        self.read_only_rootfs = readonly_flag(read_only_rootfs)
        self.allowed_syscalls = (
            str_list(allowed_syscalls)
            if allowed_syscalls is not None else None)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cpu_limit": self.cpu_limit,
            "memory_limit": self.memory_limit,
            "execution_time_limit": self.execution_time_limit,
            "network_access": self.network_access,
            "file_system_access": self.file_system_access,
            "max_output_size": self.max_output_size,
            "max_pids": self.max_pids,
            "tmpfs_size": self.tmpfs_size,
            "read_only_rootfs": self.read_only_rootfs,
            "allowed_syscalls": self.allowed_syscalls,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SandboxBackendResourceLimits":
        if not isinstance(data, dict):
            return cls()
        return cls(**{k: v for k, v in data.items() if k in cls.__init__.__code__.co_varnames})


class ExecutionResult:
    """Result of a sandbox execution."""

    def __init__(
        self,
        execution_id: str,
        success: bool,
        exit_code: Optional[int] = None,
        stdout: Optional[str] = None,
        stderr: Optional[str] = None,
        output: Optional[str] = None,
        error: Optional[str] = None,
        execution_time: Optional[float] = None,
        resource_usage: Optional[Dict[str, Any]] = None,
        backend_info: Optional[Dict[str, Any]] = None,
        status: Optional["ExecutionStatus"] = None,
    ):
        self.execution_id = text_or_empty(execution_id)
        # Only the real True is success: a stored "false" must never
        # read back as a successful sandbox run (sandbox-check).
        self.success = true_flag(success)
        # status 缺省由 success 推导，保持与历史调用点完全兼容；
        # 显式传入时以传入为准（例如拒绝/不可用这类"没发生执行"的结果）。
        # 未知 status 不崩、也不冒充成功：读 FAILED 且 success 落 False。
        if status is None:
            status = ExecutionStatus.SUCCESS if self.success else ExecutionStatus.FAILED
        elif isinstance(status, str):
            try:
                status = ExecutionStatus(status.strip().lower())
            except ValueError:
                status = ExecutionStatus.FAILED
                self.success = False
        elif not isinstance(status, ExecutionStatus):
            status = ExecutionStatus.FAILED
            self.success = False
        if status is not ExecutionStatus.SUCCESS:
            self.success = False
        self.status = status
        self.exit_code = exit_code_or_none(exit_code)
        self.stdout = text_or_empty(stdout)
        self.stderr = text_or_empty(stderr)
        self.output = text_or_empty(output) or self.stdout
        self.error = error if isinstance(error, str) else None
        self.execution_time = finite_nonneg_number_or_none(execution_time)
        self.resource_usage = dict_or_empty(resource_usage)
        self.backend_info = dict_or_empty(backend_info)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "success": self.success,
            "status": self.status.value,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "output": self.output,
            "error": self.error,
            "execution_time": self.execution_time,
            "resource_usage": self.resource_usage,
            "backend_info": self.backend_info,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExecutionResult":
        if not isinstance(data, dict):
            return cls(execution_id="", success=False)
        return cls(**{k: v for k, v in data.items() if k in cls.__init__.__code__.co_varnames})


def validate_backend_execute(execution_id, backend_name, environment,
                             volumes, space_id, command=None):
    """Single direct-execute Space gate for every sandbox backend.

    Direct callers must not bypass the manager: the same
    ``validate_sandbox_security`` authority (TS security core via
    src.computer.sandbox_policy) decides, with the caller's real
    space_id -- missing/blank fails closed as REJECTED
    (``missing_space_id``) before anything runs, dangerous binds are
    refused and secret-shaped env vars stripped. Returns
    ``(rejection_or_None, environment, volumes)``.
    """
    from src.computer.sandbox_policy import (
        SandboxPolicyError, validate_sandbox_security)

    # Shape gate first (sandbox-check): a bare-string command, a
    # list-shaped env/volumes, or non-string entries used to crash
    # here or str()-ify into repr paths/values. Garbage shape is
    # REJECTED before anything runs, never repaired into a run.
    def _shape_rejected(reason):
        return ExecutionResult(
            execution_id=text_or_empty(execution_id), success=False,
            error=f"sandbox policy rejected: {reason}",
            status=ExecutionStatus.REJECTED,
            backend_info={"backend": text_or_empty(backend_name),
                          "policy_reason": reason},
        ), environment, volumes

    if command is not None and command_list(command) is None:
        return _shape_rejected("invalid_command")
    if environment is not None and (
            not isinstance(environment, dict)
            or not all(isinstance(k, str)
                       and (v is None or isinstance(v, str))
                       for k, v in environment.items())):
        return _shape_rejected("invalid_environment")
    if volumes is not None and (
            not isinstance(volumes, dict)
            or not all(isinstance(k, str) and isinstance(v, str)
                       for k, v in volumes.items())):
        return _shape_rejected("invalid_volumes")

    try:
        plan = validate_sandbox_security({
            "binds": [f"{host}:{guest}"
                      for host, guest in (volumes or {}).items()],
            "env": dict(environment or {}),
        }, space_id=space_id)
    except SandboxPolicyError as exc:
        return ExecutionResult(
            execution_id=execution_id, success=False,
            error=f"sandbox policy rejected: {exc.reason}: {exc}",
            status=ExecutionStatus.REJECTED,
            backend_info={"backend": backend_name,
                          "policy_reason": exc.reason},
        ), environment, volumes
    environment = plan["env"] or None
    if volumes:
        volumes = {m.host_path: m.container_path
                   for m in plan["mounts"]}
    return None, environment, volumes


class SandboxBackendBase(ABC):
    """
    Abstract base class for all sandbox backends.

    Every backend must implement:
    - execute: Run a command in the sandbox
    - is_available: Check if the backend is usable
    - get_backend_info: Return metadata about this backend
    - cleanup / cleanup_all: Tear down resources
    """

    @property
    @abstractmethod
    def backend_type(self) -> SandboxBackendType:
        """Return the backend type identifier."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable backend name."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if this backend is available on the current system.
        e.g., gVisor checks if 'runsc' binary exists and is executable.
        """
        ...

    def get_status(self) -> SandboxBackendStatus:
        """Health status唯一权威（backend-five18 分片 B）。

        六个后端此前各写一份等价判定（is_available / _unavailable_reason
        / 恒 HEALTHY / 恒 UNAVAILABLE 均与 is_available 同值）。状态
        只由 is_available 决定，不留第二判定；cleanup/cleanup_all
        仍抽象，强制各后端显式声明回收语义，不许默认假成功。
        """
        if self.is_available():
            return SandboxBackendStatus.HEALTHY
        return SandboxBackendStatus.UNAVAILABLE

    @staticmethod
    def _extract_source(command: List[str]) -> Optional[str]:
        """从 argv 里取出 Python 源码（唯一权威，backend-five12 B）。

        接受的形状：``[<python>, "-c", <code>]``（对齐 subprocess
        后端的习惯写法）。其它形状明确不支持 —— 不猜、不"尽力
        解析"，猜错就等于执行了别的东西。此前 monty /
        restricted_python 两后端各写一份逐字相同实现。
        """
        argv = command_list(command)
        if argv is not None and len(argv) >= 3 and argv[1] == "-c":
            return argv[2]
        return None

    _unavailable_default = "backend is unavailable"

    def _unavailable_result(self, execution_id: str) -> ExecutionResult:
        """后端不可用结果唯一判定（backend-five24）。

        monty/restricted_python 此前逐字复制，差异仅默认文案
        （类属性绑定）；探测原因在位时优先报原因。
        """
        return ExecutionResult(
            execution_id=execution_id,
            success=False,
            exit_code=None,
            error=getattr(self, "_unavailable_reason", None)
            or self._unavailable_default,
            status=ExecutionStatus.BACKEND_UNAVAILABLE,
            backend_info=self.get_backend_info(),
        )

    @abstractmethod
    def execute(
        self,
        execution_id: str,
        command: List[str],
        resource_limits: Optional[SandboxBackendResourceLimits] = None,
        environment: Optional[Dict[str, str]] = None,
        working_directory: Optional[str] = None,
        timeout: Optional[int] = None,
        input_data: Optional[str] = None,
        volumes: Optional[Dict[str, str]] = None,
        space_id: Optional[str] = None,
    ) -> ExecutionResult:
        """
        Execute a command inside the sandbox.

        ``space_id`` is the caller's real Space: every backend
        validates it fail-closed via ``validate_backend_execute``
        before running; missing/blank is REJECTED, never executed
        unattributed.

        Args:
            execution_id: Unique identifier for this execution
            command: Command to run as list of strings
            resource_limits: CPU/memory/time constraints
            environment: Environment variables
            working_directory: Working dir inside sandbox
            timeout: Max execution time in seconds
            input_data: Stdin data
            volumes: Host->Guest volume mounts {host_path: guest_path}

        Returns:
            ExecutionResult with stdout/stderr/status
        """
        ...

    @abstractmethod
    def cleanup(self, execution_id: str) -> bool:
        """
        Clean up resources for a completed execution.
        Returns True if cleanup succeeded.
        """
        ...

    @abstractmethod
    def get_backend_info(self) -> Dict[str, Any]:
        """
        Return metadata about this backend.
        Example: {"binary": "/usr/bin/runsc", "version": "1.0.0", "pid": 1234}
        """
        ...

    @abstractmethod
    def cleanup_all(self) -> None:
        """Clean up all resources."""
        ...

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} type={self.backend_type.value} name={self.name}>"
