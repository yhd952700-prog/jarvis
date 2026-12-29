"""
World Interface — MASTER-SPEC Phase 15 / §36-37 (EDITH).

The interface through which agents observe and act on the external world.
Implements the §37 WORLD ACTION CONTRACT — ``observe / validate / authorize /
execute / verify`` — over pluggable adapters (Browser, Computer, Filesystem,
Shell, Git, HTTP, ...). This first increment ships the locally-testable
adapters (Filesystem, Shell); network adapters build on the Network Kernel's
protocol adapters in a later phase.

``execute`` returns the Execution Kernel's ``ActionResult`` so results flow
into the same verify/audit path the rest of the system uses.

GENUINE enforcement (as of p36-wi-safety)
-----------------------------------------
* **Shell actions are NOT executed by a direct process call.** They are
  routed through the ``HostCommandBroker`` pipeline, which applies the global
  default-DENY enablement gate (``JARVIS_HOST_COMMAND_ENABLED``), the capability
  / policy, human approval escalation, and fail-closed audit *before* any command
  runs on the sole LocalEnvironment face. This closes the gap where a bare
  shell adapter bypassed the safe pipeline.
* **Filesystem scope is bound fail-closed for the autonomous actor.** An
  ``actor="autonomous"`` interface using ``FilesystemAdapter(root=None)`` is
  denied (full-disk exposure); a bounded ``root`` (or a human/legacy actor) keeps
  the historical behaviour, with ``resolve_in_workspace`` enforcing the boundary.
* The executor fence wrapper around non-shell actions provides EXECUTOR-IDENTITY
  fencing (anti-replay / anti-stale) when ``JARVIS_EXECUTOR_FENCE`` is armed. It
  is intentionally NOT a world-action capability gate (``capabilities=()``); world
  authorization is enforced by ``authorize`` / the broker, not the fence.
"""

from __future__ import annotations

import glob
import os
import stat
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

from ..common.interface_value import (
    MAX_LIST_ENTRIES, MAX_READ_BYTES, action_or_none,
    adapter_name_or_none, content_or_none, entry_name_judged,
    judged_root, params_keys_ok, params_or_none,
    path_or_none, request_identity_or_none, verdict_is_true)
from ..common.shell_value import (
    capabilities_or_none, command_or_none, max_seconds_or_none,
    metadata_or_none, optional_id_or_none, secret_names_judged,
    shell_flag)
from ..common.text_decode import TextDecodeError, decode_text_bytes
from ..kernels.execution import ActionResult
from .observability import observe as _observe
from .audit import audited
from .workspace import resolve_in_workspace

if TYPE_CHECKING:  # pragma: no cover - typing-only imports
    from .host_command.broker import HostCommandBroker
    from .host_command.models import HostCommandRequest

#: No-op audit sink for the WorldInterface-internal shell broker. The action's
#: audit record is produced by the WorldInterface ``@audited`` wrapper, so the
#: broker does not double-write. Callers who want broker-level fail-closed audit
#: can inject a broker with a real sink via ``host_command_broker=``.


def _noop_shell_sink(event: str, details: Dict[str, Any]) -> None:
    return None


class _ShellBrokerDelegatePolicy:
    """Decision policy for the WorldInterface-internal host-command broker.

    Delegates the allow/deny decision to the WorldInterface's injected
    ``authorize`` policy (a human-in-the-loop policy), preserving the actor model:
    an autonomous interface stays default-deny unless its policy explicitly permits
    the shell action; a human interface is default-allow. The global enablement gate
    (``JARVIS_HOST_COMMAND_ENABLED``) is enforced by the broker BEFORE this policy is
    consulted, so this policy can never override the gate.
    """

    def __init__(self, world_interface: "WorldInterface") -> None:
        self._wi = world_interface

    def evaluate(self, req, catalog):
        from ..security.authority_mode import is_full
        from .host_command.models import (
            DecisionOutcome,
            HostCommandDecision,
        )

        # 完全授权模式：主机命令一并放开（老板 2026-11-11 的决定）。
        # 提权拒绝、危险命令一次确认、敏感路径拦截在 broker 管线里。
        if is_full() is True:
            return HostCommandDecision(
                DecisionOutcome.ALLOW,
                "full authority mode: host command allowed",
                req,
            )

        wr = WorldRequest(
            adapter="shell",
            action="run",
            params={
                "command": req.command,
                "shell": req.use_shell,
                "cwd": req.cwd,
                "capabilities_required": list(req.capabilities_required or []),
            },
            correlation_id=req.correlation_id,
            metadata=dict(req.metadata or {}),
        )
        # Judged actor only: a tampered/garbage raw ``_actor``
        # used to read ALLOW for an autonomous interface
        # (interface-check 2026-12-28).
        allowed = self._wi._policy_allows(wr)
        if allowed:
            return HostCommandDecision(
                DecisionOutcome.ALLOW, "world-interface shell policy allows", req
            )
        return HostCommandDecision(
            DecisionOutcome.DENY, "world-interface shell policy denies", req
        )


@dataclass
class WorldRequest:
    """A request to observe or act on the external world."""
    adapter: str  # e.g. "filesystem", "shell"
    action: str   # e.g. "read", "write", "list", "run"
    params: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None  # D19-D21: fences a single action attempt


class WorldAdapter(ABC):
    """Base class for a world adapter (MASTER-SPEC §36)."""

    name: str = "adapter"
    SUPPORTED_ACTIONS: frozenset = frozenset()

    def supports(self, action: str) -> bool:
        judged = action_or_none(action)
        return judged is not None and judged in self.SUPPORTED_ACTIONS

    @abstractmethod
    def observe(self, request: WorldRequest) -> Any:
        """Read/observe the external world (no side effect)."""

    @abstractmethod
    def execute(self, request: WorldRequest) -> Any:
        """Act on the external world (side effect)."""


def _decode_text_bytes(raw: bytes, path: str) -> str:
    """把文件字节按文本解码；非文本/不可识别编码给出中文可操作错误。

    之前固定 ``encoding="utf-8"``：GBK 编码的中文文件直接抛 UnicodeDecodeError，
    二进制文件则可能读成乱码喂给模型。编码判定委托唯一权威
    ``src/common/text_decode``（charset-normalizer，全球扩展第十批分片 B
    真替换手写 utf-8-sig->gb18030 回退链：Big5/Shift_JIS 不再静默乱码）；
    含 NUL 且不是 UTF-16 BOM 的按二进制拒绝（本面契约不变）。
    """
    if not raw:
        return ""
    if b"\x00" in raw and not (
        raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff")
    ):
        raise ValueError(
            f"{path} 不是文本文件（含二进制/NUL 字节），无法按文本读取；"
            "请改用能解析该格式的工具，或先转换为 UTF-8 文本。"
        )
    try:
        return decode_text_bytes(raw)
    except TextDecodeError:
        raise ValueError(
            f"{path} 编码无法识别（既不是 UTF-8 也不是 GB18030）；"
            "请先把文件转换成 UTF-8 编码后重试。"
        ) from None


class FilesystemAdapter(WorldAdapter):
    """Read/write/list the local filesystem (locally testable).

    ⚠️ 路径约束默认**关闭**（``root=None``）
    --------------------------------------
    保持历史行为：既有调用方（``hardening`` 等）
    各自在 ``WorldInterface`` 的 ``authorize`` 回调里圈地，且那套圈地是
    **「只约束写、读一律放行」**。因此 ``root=None`` 时 ``read``/``list`` 可及全盘。

    **任何由 LLM / 工具调用驱动的使用都必须显式传 ``root``**：传入后
    ``read`` / ``list`` / ``write`` 一律先过 :func:`resolve_in_workspace`，
    越界即拒绝（fail-closed）。    工具层（``src/ai/tools.py``）即按此构造；
    新增调用方时不要依赖默认值，那等于把闸门留空。

    ⚠️  autonomous actor 的 fail-closed：自 p36-wi-safety 起，``actor="autonomous"``
    的 ``WorldInterface`` 若使用 ``FilesystemAdapter(root=None)``（不设限），
    ``WorldInterface.authorize`` 会直接拒绝其 ``read``/``list``/``write`` —— 否则
    自主智能体可读写整块磁盘。仅 ``human`` actor 或显式 ``root`` 保留历史行为。
    """

    name = "filesystem"
    SUPPORTED_ACTIONS = frozenset({"read", "write", "list"})

    def __init__(self, root: Optional[str] = None,
                 actor: str = "autonomous") -> None:
        # Judged at construction (filesystem-check-b): tampering
        # the public ``root`` afterwards (to None / a wider root)
        # used to unbound a bounded adapter and read outside.
        # Garbage/empty roots fail closed instead of falling back
        # to the default workspace root or crashing resolve.
        self._root_valid, self._judged_root = judged_root(root)
        self.root = self._judged_root
        # Trusted construction-time actor only (actor-check-b): a
        # request metadata claim of "human" (or its fullwidth /
        # human:human spellings) used to bypass protected-path
        # blocking.  Garbage/shadow reads autonomous, fail-closed.
        from ..common.actor_value import world_actor_or_none

        self._actor = world_actor_or_none(actor) or "autonomous"

    def judged_root_state(self):
        """Re-judged root state; public-attr tamper never widens."""
        if getattr(self, "_root_valid", None) is not True:
            return False, None
        return judged_root(getattr(self, "_judged_root", None))

    def _resolve(self, path: Any) -> str:
        """收敛入参路径；``root`` 未设时原样返回（历史行为，便于既有测试）。"""
        valid, root = self.judged_root_state()
        if not valid:
            raise ValueError("filesystem root shape invalid")
        if root is None:
            return str(path)
        return resolve_in_workspace(str(path), root)

    def observe(self, request: WorldRequest) -> Any:
        action = action_or_none(request.action)
        params = params_or_none(request)
        if params is None or not params_keys_ok(
                params, frozenset({"path"})):
            raise ValueError("filesystem path shape invalid")
        raw_path = path_or_none(params.get("path"))
        if raw_path is None:
            raise ValueError("filesystem path shape invalid")
        path = self._resolve(raw_path)
        if action == "read":
            # Non-regular files never hang the face: a FIFO read
            # blocked forever (filesystem-check-b).
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise ValueError("filesystem read target is not a file")
                with os.fdopen(fd, "rb") as f:
                    fd = -1
                    raw = f.read(MAX_READ_BYTES + 1)
            finally:
                if fd >= 0:
                    os.close(fd)
            if len(raw) > MAX_READ_BYTES:
                raise ValueError(
                    f"file too large to read as text "
                    f"(limit {MAX_READ_BYTES} bytes)")
            return _decode_text_bytes(raw, path)
        if action == "list":
            if not stat.S_ISDIR(os.stat(path).st_mode):
                raise ValueError("filesystem list target is not a directory")
            entries = []
            with os.scandir(path) as it:
                for entry in it:
                    entries.append(entry_name_judged(entry.name))
                    if len(entries) > MAX_LIST_ENTRIES:
                        raise ValueError(
                            f"directory too large to list "
                            f"(limit {MAX_LIST_ENTRIES} entries)")
            return entries
        raise ValueError(f"filesystem has no observe action {action!r}")

    @_observe("filesystem_adapter.execute")
    def execute(self, request: WorldRequest) -> Any:
        action = action_or_none(request.action)
        params = params_or_none(request)
        if params is None or not params_keys_ok(
                params, frozenset({"path", "content"})):
            raise ValueError("filesystem write shape invalid")
        raw_path = path_or_none(params.get("path"))
        # Content judged before any side effect: bad content
        # used to create directories, then crash (interface-check).
        content = content_or_none(params.get("content", ""))
        if raw_path is None or content is None:
            raise ValueError("filesystem write shape invalid")
        path = self._resolve(raw_path)
        if action == "write":
            # 0.4.6 起：敏感路径（审计库/密钥/程序本体/模式配置）**拦截**。
            # 先写审计，再拒绝写入；用户本人的手动操作不走这条拦截。
            # Never trust request metadata for the human bypass:
            # only the adapter/interface construction actor counts.
            from ..common.actor_value import world_actor_or_none

            actor = world_actor_or_none(
                getattr(self, "_actor", None)) or "autonomous"
            if actor != "human":
                from ..security.protected_paths import check_write_blocked

                blocked = check_write_blocked(
                    path,
                    actor=actor,
                    correlation_id=request.correlation_id
                    if type(request.correlation_id) is str else None,
                )
                if blocked:
                    raise ValueError(
                        f"sensitive_path_blocked ({blocked})：AI 不可写入该路径"
                    )
            # Existing non-regular targets (directory/FIFO/device)
            # refuse before side effects instead of crashing on
            # replace with the temp path echoed; the existing
            # mode is preserved (0600 secret / 0755 script used
            # to reset to the umask mode, filesystem-check-b).
            existing_mode = None
            try:
                existing = os.lstat(path)
            except FileNotFoundError:
                existing = None
            if existing is not None:
                if not stat.S_ISREG(existing.st_mode):
                    raise ValueError(
                        "filesystem write target is not a file")
                existing_mode = stat.S_IMODE(existing.st_mode)
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            # A crashed process may leave ``<path>.<...>.tmp`` siblings behind.
            # A fresh write supersedes them: clean best-effort so a retry does
            # not accumulate orphan half-written files next to the target.
            try:
                directory = os.path.dirname(path) or "."
                base = os.path.basename(path)
                for stale in glob.glob(
                    os.path.join(glob.escape(directory), f"{glob.escape(base)}.*.tmp")
                ):
                    # Only long-dead orphans: a fresh sibling temp
                    # is another writer in flight, never delete it.
                    info = os.lstat(stale)
                    if stat.S_ISREG(info.st_mode) and \
                            time.time() - info.st_mtime > 3600:
                        os.unlink(stale)
            except OSError:
                pass
            # Atomic publish: write to a sibling temp file, fsync, then os.replace.
            # A process killed mid-write must never leave a half-written target
            # that could later be mistaken for a successful artifact.
            tmp_path = f"{path}.{uuid.uuid4().hex}.tmp"
            try:
                with open(tmp_path, "w", encoding="utf-8") as f:
                    if existing_mode is not None:
                        os.chmod(tmp_path, existing_mode)
                    f.write(content)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, path)
                # A crashed earlier write may leave the exact
                # ``<path>.partial.tmp`` marker behind; this fresh
                # publish supersedes it, so clear it best-effort
                # (uuid sibling temps of live writers are untouched).
                try:
                    os.unlink(path + ".partial.tmp")
                except OSError:
                    pass
            except BaseException:
                try:
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)
                except OSError:
                    pass
                raise
            return {"written": path}
        raise ValueError(f"filesystem has no execute action {action!r}")


class WorldInterface:
    """§37 WORLD ACTION CONTRACT over registered adapters."""

    def __init__(
        self,
        adapters: Optional[List[WorldAdapter]] = None,
        authorize: Optional[Callable[[WorldRequest], bool]] = None,
        verify: Optional[Callable[[ActionResult], bool]] = None,
        *,
        actor: str = "human",
        host_command_broker: Optional["HostCommandBroker"] = None,
    ) -> None:
        self.adapters: Dict[str, WorldAdapter] = {}
        for adapter in (adapters or []):
            self._register(adapter)
        # Optional explicit host-command broker used for shell actions. When
        # provided, shell dispatch is delegated to it verbatim (caller owns the
        # gate/policy/audit wiring). When None, a default broker is built lazily
        # that enforces the global enablement gate + this interface's authorize
        # policy (see _ensure_shell_broker).
        self._host_command_broker = host_command_broker
        # §37 actor model. ``"human"`` keeps the historical default-allow
        # policy gate (human sovereignty). ``"autonomous"`` flips the default
        # to DENY and additionally blocks host-command (shell=True) execution
        # unless an explicit human-arming policy is injected (see authorize()).
        from ..common.actor_value import world_actor_or_none

        judged_actor = world_actor_or_none(actor)
        if judged_actor is None:
            raise ValueError("actor must be 'human' or 'autonomous'")
        self._actor = judged_actor
        for adapter in self.adapters.values():
            if isinstance(adapter, FilesystemAdapter):
                adapter._actor = judged_actor
        # Policy gate. For a human actor the gate is default-allow (sovereignty);
        # for an autonomous actor it is default-deny and host-command
        # (shell=True) execution is blocked unless an explicit human-arming
        # policy allows it.
        self._authorize_fn = authorize
        self._verify_fn = verify

    def _register(self, adapter: WorldAdapter) -> None:
        # Duplicate/reserved/garbage names refuse: silent
        # overwrite replaced the bounded filesystem adapter,
        # and a fake "shell" adapter observed around the broker
        # pipeline (interface-check 2026-12-28).
        name = adapter_name_or_none(getattr(adapter, "name", None))
        if name is None or not isinstance(adapter, WorldAdapter):
            raise ValueError("adapter name shape invalid or reserved")
        if name in self.adapters:
            raise ValueError(f"adapter {name!r} already registered")
        self.adapters[name] = adapter

    def register_adapter(self, adapter: WorldAdapter) -> None:
        self._register(adapter)
        if isinstance(adapter, FilesystemAdapter):
            adapter._actor = self._judged_actor()

    def _policy_allows(self, request: WorldRequest) -> bool:
        """Injected policy exact-True, else judged-actor default.

        A tampered non-callable policy fails closed instead of
        crashing the gate (interface-check 2026-12-28).
        """
        fn = self._authorize_fn
        if fn is None:
            return self._judged_actor() != "autonomous"
        if not callable(fn):
            return False
        try:
            return verdict_is_true(fn(request))
        except Exception:  # noqa: BLE001 - policy crash denies
            return False

    def _judged_actor(self) -> str:
        """Re-judged interface actor; tampered/garbage is autonomous.

        A shadow/garbage ``_actor`` used to read as the human
        default-allow face (actor-check-b).
        """
        from ..common.actor_value import world_actor_or_none

        return world_actor_or_none(
            getattr(self, "_actor", None)) or "autonomous"

    # ------------------------------------------------------------- §37 contract
    def validate(self, request: WorldRequest) -> bool:
        """Validate the request: known adapter + supported action.

        Shell has no adapter object: it routes through the broker to the
        sole LocalEnvironment execution face (old shell adapter deleted).
        """
        identity = request_identity_or_none(request)
        if identity is None:
            return False
        adapter_name, action = identity
        if adapter_name == "shell":
            return action == "run"
        adapter = self.adapters.get(adapter_name)
        if adapter is None:
            return False
        return adapter.supports(action)

    def authorize(self, request: WorldRequest) -> bool:
        """§37 policy gate — GENUINE, fail-closed where required.

        Shell actions (global default-DENY host-command gate)
        ------------------------------------------------------
        Shell requires the global enablement gate ``JARVIS_HOST_COMMAND_ENABLED``
        to be armed — the SAME gate the ``HostCommandBroker`` uses. When the gate
        is OFF the shell action is denied regardless of actor. When ON, the
        decision follows the injected policy:
          * ``actor="autonomous"`` + ``shell=True`` (real shell, injection surface
            re-opened) still requires the policy to explicitly arm it — this keeps
            AND extends the prior block (the gate plus a human-in-the-loop
            ``authorize`` are both required).
          * otherwise the injected ``authorize`` policy decides; an autonomous
            interface with no policy is default-deny, a human interface is
            default-allow (human sovereignty).
        In ``WorldInterface.execute`` shell is routed through the broker, which
        re-applies this gate; the two layers agree (defense in depth).

        Filesystem scope (autonomous fail-closed)
        -----------------------------------------
        An ``actor="autonomous"`` interface may NOT reach an UNBOUNDED filesystem
        (``FilesystemAdapter(root=None)``): ``read``/``list``/``write`` would
        otherwise hit the entire disk. Such a request is DENIED fail-closed. A
        bounded ``root`` is itself the safety boundary, so it is allowed (and
        ``resolve_in_workspace`` enforces it). A human/legacy actor keeps the
        historical unbounded behaviour.

        Note: world-action authorization is enforced HERE (and by the broker for
        shell), NOT by the executor fence. The fence only provides executor-identity
        fencing — do not treat it as a capability gate.
        """
        identity = request_identity_or_none(request)
        if identity is None:
            return False
        adapter_name, _action = identity
        # ---- Shell: global default-DENY host-command gate (same as broker) ----
        if adapter_name == "shell":
            from .host_command.enablement import is_enabled

            if not is_enabled():
                return False  # global default-DENY gate OFF => shell denied.
            params = params_or_none(request) or {}
            if self._judged_actor() == "autonomous" and shell_flag(
                    params.get("shell")):
                # autonomous raw-shell requires explicit human arming (keep+extend).
                if self._authorize_fn is None \
                        or not self._policy_allows(request):
                    return False
                return True
            # any other shell action falls through to the injected policy below.

        # ---- Filesystem scope (autonomous fail-closed) ----
        if adapter_name == "filesystem":
            adapter = self.adapters.get(adapter_name)
            if isinstance(adapter, FilesystemAdapter):
                valid, root = adapter.judged_root_state()
                if not valid:
                    return False
                if root is None:
                    if self._judged_actor() == "autonomous":
                        # Full-disk exposure for an autonomous actor: deny.
                        return False
                    # human/legacy unbounded root: historical default-allow.
                else:
                    # A bounded root IS the safety boundary; allow unless a
                    # policy explicitly restricts it.
                    if self._authorize_fn is None:
                        return True

        # ---- General policy ----
        return self._policy_allows(request)

    @_observe("world_interface.observe")
    def observe(self, request: WorldRequest) -> Dict[str, Any]:
        """validate -> authorize -> adapter.observe."""
        identity = request_identity_or_none(request)
        if identity is None or not self.validate(request):
            return {"status": "invalid", "error": "unknown adapter.action"}
        adapter_name, _action = identity
        if adapter_name == "shell":
            # Shell has no observe face; broker is its sole route.
            return {"status": "invalid", "error": "unknown shell.observe"}
        if not self.authorize(request):
            return {"status": "denied"}
        try:
            data = self.adapters[adapter_name].observe(request)
            return {"status": "observed", "data": data}
        except Exception as exc:  # noqa: BLE001 - surface adapter error
            return {"status": "error", "error": str(exc)}

    @_observe("world_interface.execute")
    @audited("p15.world.execute", module="src.ai.world_interface")
    def execute(self, request: WorldRequest) -> ActionResult:
        """validate -> authorize -> [shell: HostCommandBroker -> LocalEnvironment].

        Shell actions are routed through the ``HostCommandBroker`` pipeline (global
        default-DENY enablement gate + policy + approval + fail-closed audit) to
        the sole LocalEnvironment execution face. Filesystem/other adapters go through the
        executor fence below.

        The executor fence wrapper around non-shell actions provides EXECUTOR-IDENTITY
        fencing (anti-replay / anti-stale) when ``JARVIS_EXECUTOR_FENCE`` is armed. It
        is intentionally NOT a world-action capability gate: ``capabilities=()`` is an
        empty grant, so the lease's capability check is a no-op (``set(()) ⊆ set(())``
        is always True). World-action authorization is enforced by ``authorize`` / the
        broker — NOT by this fence. The wrapper is kept so that when the fence gate is
        armed every action still acquires a valid executor identity (required by the
        central @kernel_action gate); it simply does not add capability authorization.
        """
        identity = request_identity_or_none(request)
        if identity is None or not self.validate(request):
            return ActionResult(
                action_id=identity[1] if identity else "invalid",
                success=False, error="unknown adapter.action")
        adapter_name, action = identity
        if adapter_name == "shell":
            return self._execute_via_host_command_broker(request)
        from src.kernels.execution.fence import (
            ExecutorFenceDenied,
            executor_session,
        )

        try:
            with executor_session(
                action=f"world.{adapter_name}.{action}",
                capabilities=(),
                ttl_sec=30.0,
            ):
                return self._execute_fenced(request)
        except ExecutorFenceDenied as exc:
            return ActionResult(action_id=action, success=False,
                                error=f"executor fence denied (fail-closed): {exc}")

    def _execute_fenced(self, request: WorldRequest) -> ActionResult:
        # D19-D21 defense-in-depth: if an executor fence context is bound on the
        # call stack, re-validate its IDENTITY (token / expiry / liveness / epoch /
        # replay). NOTE: this is executor-identity fencing only -- the capability
        # argument is () so the lease's capability check is a no-op. World-action
        # authorization is enforced by authorize() (called below), not by this fence.
        identity = request_identity_or_none(request)
        if identity is None:
            return ActionResult(action_id="invalid", success=False,
                                error="unknown adapter.action")
        adapter_name, action = identity
        _fctx = None
        try:
            from src.kernels.execution.fence import (
                ExecutorFenceDenied,
                current_executor_fence,
                get_executor_fence,
            )

            _fctx = current_executor_fence()
            if _fctx is not None:
                get_executor_fence().enforce(
                    _fctx,
                    f"world.{adapter_name}.{action}",
                    (),
                    correlation_id=(request.correlation_id if type(request.correlation_id) is str and request.correlation_id else _fctx.executor_id),
                )
        except ExecutorFenceDenied as exc:
            return ActionResult(action_id=action, success=False,
                                error=f"executor fence denied: {exc}")
        if not self.authorize(request):
            return ActionResult(action_id=action, success=False,
                                error="denied by policy")
        try:
            adapter = self.adapters[adapter_name]
            if isinstance(adapter, FilesystemAdapter):
                adapter._actor = self._judged_actor()
            output = adapter.execute(request)
            return ActionResult(action_id=action, success=True, output=output)
        except Exception as exc:  # noqa: BLE001 - surface adapter error
            return ActionResult(action_id=action, success=False, error=str(exc))

    # --------------------------------------------------------------------- #
    # Shell routing through the genuine HostCommandBroker pipeline
    # --------------------------------------------------------------------- #
    def _execute_via_host_command_broker(self, request: WorldRequest) -> ActionResult:
        """Route a shell action through the HostCommandBroker pipeline.

        The broker enforces the global default-DENY enablement gate
        (``JARVIS_HOST_COMMAND_ENABLED``), the capability/policy, human approval
        escalation, and fail-closed audit BEFORE any command runs. This replaces
        the previous direct process path that bypassed the safe pipeline. The action's audit record is produced by this
        ``WorldInterface``'s ``@audited`` wrapper; the broker's own audit sink is a
        no-op here to avoid double-writes (inject a broker with a real sink via
        ``host_command_broker=`` for broker-level fail-closed audit).
        """
        from .host_command.models import DecisionOutcome

        broker = self._ensure_shell_broker()
        try:
            hcr = self._world_to_host_cmd(request)
        except ValueError as exc:
            return ActionResult(
                action_id="run", success=False, error=str(exc))
        decision = broker.submit(hcr)
        captured = getattr(broker, "_shell_captured", {})
        if decision.outcome is DecisionOutcome.ALLOW:
            return ActionResult(
                action_id="run", success=True,
                output=captured.get("result"),
            )
        return ActionResult(
            action_id="run", success=False, error=decision.reason
        )

    def _ensure_shell_broker(self):
        """Lazily build the default host-command broker for shell dispatch.

        Reuses the broker's real pipeline (gate + policy + approval + audit). The
        decision policy delegates to this interface's injected ``authorize`` (a
        human-in-the-loop policy), preserving the actor model: an autonomous
        interface stays default-deny unless its policy explicitly permits the
        shell action; a human interface is default-allow. If a broker was injected
        at construction it is used verbatim instead.
        """
        if self._host_command_broker is not None:
            return self._host_command_broker
        from .host_command.approval import ApprovalInterface
        from .host_command.broker import HostCommandBroker
        from .host_command.capability import CapabilityCatalog

        captured: dict = {}

        def _executor(req):
            from .host_command.local_executor import (
                local_environment_executor)

            result = local_environment_executor(req)
            captured["result"] = result
            return result

        broker = HostCommandBroker(
            catalog=CapabilityCatalog(),
            policy=_ShellBrokerDelegatePolicy(self),
            approvals=ApprovalInterface.persistent(),
            executor=_executor,
            simulate=False,
            event_sink=_noop_shell_sink,
        )
        # Attribute used by _execute_via_host_command_broker to recover output.
        broker._shell_captured = captured  # type: ignore[attr-defined]
        self._host_command_broker = broker
        return broker

    def _world_to_host_cmd(self, request) -> "HostCommandRequest":
        from .host_command.models import HostCommandRequest

        # Shape judgement (shell-check 2026-12-26): params/metadata
        # garbage, list commands, repr Space/Bot ids and bare-string
        # secret/capability names split into characters all refuse
        # here instead of riding into the broker.
        params = request.params
        metadata = metadata_or_none(request.metadata)
        if not isinstance(params, dict) or metadata is None:
            raise ValueError("invalid shell request shape")
        # ci40 principal-check-c: a metadata actor claim is
        # judged by the principal authority and dropped when
        # garbage; it never overrides the construction actor.
        if "actor" in metadata:
            from ..common.principal_names import principal_or_none

            judged_claim = principal_or_none(metadata.get("actor"))
            metadata = {k: v for k, v in metadata.items()
                        if k != "actor"}
            if judged_claim is not None:
                metadata["actor"] = judged_claim
        command = command_or_none(params.get("command", ""))
        if command is None:
            raise ValueError("invalid shell command shape")
        cwd = params.get("cwd")
        if cwd is not None and (not isinstance(cwd, str)
                                or len(cwd) > 4096 or "\x00" in cwd):
            raise ValueError("invalid shell cwd shape")
        capabilities = capabilities_or_none(
            params.get("capabilities_required", []))
        secrets = secret_names_judged(params.get("secret_names", []))
        space_id = optional_id_or_none(
            params.get("space_id") or metadata.get("space_id") or "")
        bot_key = optional_id_or_none(
            params.get("bot_key") or metadata.get("bot_key") or "")
        timeout = params.get("timeout_seconds")
        if capabilities is None or secrets is None \
                or space_id is None or bot_key is None \
                or (timeout is not None
                    and max_seconds_or_none(timeout) is None):
            raise ValueError("invalid shell request shape")
        return HostCommandRequest(
            command=command,
            actor=self._judged_actor(),
            adapter="shell",
            use_shell=shell_flag(params.get("shell", False)),
            cwd=cwd,
            capabilities_required=capabilities,
            correlation_id=request.correlation_id
            if isinstance(request.correlation_id, str) else None,
            metadata=metadata,
            space_id=space_id,
            bot_key=bot_key,
            secret_names=secrets,
            timeout_seconds=timeout,
        )

    def verify(self, result: ActionResult) -> bool:
        # Exact verdict only: garbage/tampered success and a
        # tampered verifier fail closed (interface-check).
        if result is None:
            return False
        fn = self._verify_fn
        if fn is not None:
            if not callable(fn):
                return False
            try:
                return verdict_is_true(fn(result))
            except Exception:  # noqa: BLE001 - verifier crash denies
                return False
        return verdict_is_true(getattr(result, "success", None))
