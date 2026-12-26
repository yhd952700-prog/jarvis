"""U1 — host-command shared models.

Data structures for the agent host-command capability: the request the agent
makes, the decision the broker reaches, and the sandbox constraints under which
execution (if any) is permitted. Keep these dependency-free so the broker,
policy engine, and tests can all import them without pulling in the executor.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.shell_value import secret_names_judged, shell_flag


class DecisionOutcome(str, Enum):
    """Verdict of the authorization pipeline."""

    ALLOW = "allow"    #: permitted; may execute
    DENY = "deny"      #: forbidden (default-deny baseline)
    DEFER = "defer"    #: needs human-sovereign approval before it may proceed
    ERROR = "error"    #: pipeline/internal failure


@dataclass
class SandboxSpec:
    """Containment constraints recorded for an execution (INTENT ONLY — not enforced).

    This dataclass records the *intent* the broker reaches at the policy layer. It
    does NOT by itself apply any OS-level isolation: there is currently NO executor
    in this codebase that turns ``SandboxSpec`` into a real sandbox (no RestrictedPython
    shim, no container/chroot/seccomp wiring is connected to this spec). Treat it as
    auditable, human-readable intent — a documented plan — NOT as an active security
    boundary. Any claim that a host command "runs sandboxed" is FALSE until an executor
    is wired to honor these fields and the broker is switched to enforce them. Until
    then, a ``SandboxSpec`` on a decision is advisory metadata only.
    """

    cwd: Optional[str] = None
    network: bool = False
    max_cpu_seconds: Optional[float] = None
    max_memory_bytes: Optional[int] = None
    allowed_binaries: Optional[List[str]] = None
    readonly_fs: bool = False


@dataclass
class HostCommandRequest:
    """A request from the agent to run a host command."""

    command: str
    actor: str = "autonomous"
    adapter: str = "shell"  # mirrors WorldInterface adapters ("shell", "filesystem", ...)
    use_shell: bool = False  # True => raw shell; requires explicit arming
    cwd: Optional[str] = None
    capabilities_required: List[str] = field(default_factory=list)
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Instruction provenance (anti-induction §4.1): where the command text
    # came from. "owner_direct" = Hughes said it himself (never treated as
    # induction); anything else is external content and is screened by the
    # induction detector before anything else. Chat wiring (group C) sets
    # this from the message origin; direct callers keep the default.
    source: str = "owner_direct"
    # 执行归属（LocalEnvironment 唯一执行面）：space_id 缺失执行面
    # fail-closed；bot_key 为进程登记/vault 审批绑定的员工身份；
    # secret_names 只记变量名（vault env 条目引用），值执行瞬间注入。
    space_id: str = ""
    bot_key: str = ""
    secret_names: List[str] = field(default_factory=list)
    timeout_seconds: Optional[float] = None


@dataclass
class HostCommandDecision:
    """The broker's verdict on a request, with the rationale and any sandbox."""

    outcome: DecisionOutcome
    reason: str
    request: HostCommandRequest
    sandbox: Optional[SandboxSpec] = None
    correlation_id: Optional[str] = None
    approval_id: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            "outcome": self.outcome.value,
            "reason": self.reason,
            "command": self.request.command,
            "actor": self.request.actor,
            "use_shell": shell_flag(self.request.use_shell),
            "space_id": self.request.space_id
            if isinstance(self.request.space_id, str) else "",
            # Bare string is one name; garbage reads empty, never
            # its characters (shell-check 2026-12-26).
            "secret_names": secret_names_judged(
                self.request.secret_names) or [],
            "sandbox": (dict(self.sandbox.__dict__)
                        if self.sandbox else None),
            "approval_id": self.approval_id,
        }
