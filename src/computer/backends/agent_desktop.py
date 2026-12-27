"""agent-desktop 轻量适配：只作观察+动作引擎（C 轻量适配，2026-12-21）。

上游 vercel-labs/agent-desktop 1.4.1（HEAD 433a9ca3，Apache-2.0）：
无模型、无 Agent 循环，snapshot 无障碍树 + 元素 ref fail-closed +
动作回读验证，headless 默认。Jarvis 只经 CLI 子进程用其观察/动作
引擎；guard/lease/Space 开关/审批/审计全留 Jarvis 唯一权威，本
适配器不作任何判定、不直露 MCP、不启用 --headed 物理输入、
clipboard/sandbox provider 默认禁。session 名由 Space+员工哈希派生，
不同 Space 不共享 snapshot 命名空间。二进制不在位时如实不可用
（fail-closed），绝不降级 fake；旧 windows.py 坐标面在真机等价
验证前保留为回退，等价后删旧（见 JOURNAL-agent-desktop-audit）。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from ...common.cli_value import argv_items_or_none, argv_text_or_none
from ...common.computer_value import (
    finite_seconds_or_default, forbidden_keys, label_or_empty, strict_coord,
    text_or_none)
from ...automation.contracts import (
    ActionCapability,
    ActionRequest,
    AutomationActionResult,
    AutomationError,
    BackendKind,
    Observation,
    Reversibility,
    TargetScope,
)
from .windows import ALLOWED_APPS

#: 只读类（观察，不改桌面状态）。
READ_ACTIONS = frozenset({"snapshot", "find", "get", "list_windows", "foreground"})
#: 写类（改桌面状态；审批在 Jarvis 审批中心，本适配器不放行判定）。
WRITE_ACTIONS = frozenset({"click_ref", "type_ref", "select_ref", "scroll_ref",
                           "open", "focus", "close"})
ALLOWED_ACTIONS = READ_ACTIONS | WRITE_ACTIONS
_REVERSIBLE = frozenset({"focus", "foreground", "snapshot", "find", "get",
                         "list_windows"})
#: 永禁面：物理输入/MCP 直露/剪贴板/任意脚本/强制关闭。
FORBIDDEN_PARAMS = frozenset({"headed", "mcp", "clipboard", "sandbox",
                              "eval", "force", "script"})
_REF_RE = re.compile(r"^@[\w.-]+:e\d+$")
_TIMEOUT_S = 30.0


def _forbidden_param_keys(params: Any) -> set:
    """Forbidden keys normalised and searched recursively, cycle-safe
    (a cyclic params dict must not hang the write gate)."""
    return forbidden_keys(params, FORBIDDEN_PARAMS)


def _bundled_candidates() -> list:
    """随包 agent-desktop 候选（程序根 runtime-agent-desktop/，钉版校验）。"""
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    return [root / "runtime-agent-desktop" / "agent-desktop.exe",
            root / "runtime-agent-desktop" / "agent-desktop"]


def find_agent_desktop_binary(explicit: Optional[str] = None) -> Optional[str]:
    """二进制发现：显式 > 环境变量 > 随包钉版 > PATH。在位才算可用。"""
    candidate = explicit if isinstance(explicit, str) and explicit else \
        os.environ.get("JARVIS_AGENT_DESKTOP_BIN") or ""
    if candidate:
        try:
            return candidate if os.path.isfile(candidate) \
                and os.access(candidate, os.X_OK) else None
        except (OSError, ValueError):
            return None
    for bundled in _bundled_candidates():
        if bundled.is_file():
            return str(bundled)
    return shutil.which("agent-desktop")


class AgentDesktopBackend:
    """CLI 子进程引擎适配器。runner 可注入（测试用假 CLI），生产走 subprocess。"""

    kind = BackendKind.NATIVE
    is_real_backend = True

    def __init__(self, *, binary: Optional[str] = None,
                 space_id: str = "", employee_id: str = "",
                 runner: Optional[Callable[..., Any]] = None,
                 timeout_s: float = _TIMEOUT_S,
                 estop_active: Optional[Callable[[], bool]] = None) -> None:
        if not isinstance(space_id, str) or not isinstance(employee_id, str):
            # Container identity repr-hashing would collide sessions
            # across Spaces; refuse instead of inventing an identity.
            raise ValueError("invalid_space_or_employee_identity")
        self._binary = find_agent_desktop_binary(binary)
        digest = hashlib.sha256(
            f"{space_id}\x00{employee_id}".encode()).hexdigest()[:16]
        self._session = f"jarvis-{digest}"
        self._runner = runner
        # 急停复核可注入（测试）；生产默认进程级 EmergencyStop 单例，
        # 与会话/工具共享同一取消令牌，不造第二急停权威。
        self._estop_active = estop_active
        self._timeout_s = finite_seconds_or_default(
            timeout_s, _TIMEOUT_S, low=0.1, high=600.0)
        self._lock = threading.Lock()
        self._revision = 0
        self._focus: Optional[str] = None

    @property
    def available(self) -> bool:
        return self._binary is not None

    @property
    def session(self) -> str:
        return self._session

    def _require_binary(self) -> str:
        if not self._binary:
            raise AutomationError(
                "native_backend_unavailable",
                "agent-desktop 二进制不在位（未执行任何操作，不降级 fake）")
        return self._binary

    def _check_estop(self) -> None:
        """写命令发出前紧邻复核急停：会话层检查与 get 复核之间
        急停触发时，写 CLI 绝不发出（TOCTOU fail-closed）。"""
        try:
            if self._estop_active is not None:
                # Only exact False is inactive; garbage/raising
                # callbacks stop writes (fail-closed).
                active = self._estop_active() is not False
            else:
                from ...automation.estop import get_emergency_stop
                active = get_emergency_stop().active is not False
        except Exception:
            active = True
        if active:
            raise AutomationError(
                "emergency_stopped", "急停已触发，写动作未发出")

    def _run_cli(self, args: Sequence[str],
                 stdin_text: Optional[str] = None,
                 *, write: bool = False) -> Dict[str, Any]:
        """跑一条白名单 CLI 命令，解析上游 JSON 信封；超时杀进程如实失败。

        上游契约（docs/json-output，合同 2.7）：每命令打印一个信封
        {version, ok, command, data|error}，成功 ok=true 且 data 在位，
        失败 ok=false + error.code（退出码 1/2）。形状不符（非 JSON、
        非信封、ok 非 true、command 与所发命令不符、缺 data）一律
        fail-closed，绝不凭退出码 0 当成功。返回 data（非对象 data
        包成 {"result": data}）。
        """
        if write:
            self._check_estop()
        binary = self._require_binary()
        # argv-check: bare strings never split per character,
        # containers never ride into the child argv, stdin garbage
        # never reaches the runner, and callers cannot smuggle a
        # second --session past the Space-derived one.
        clean_args = argv_items_or_none(args, allow_empty=False)
        clean_stdin = None if stdin_text is None else \
            argv_text_or_none(stdin_text)
        if clean_args is None or (stdin_text is not None
                                  and clean_stdin is None) or any(
                a == "--session" or a.startswith("--session=")
                for a in clean_args or []):
            raise AutomationError(
                "agent_desktop_bad_argv",
                "agent-desktop 参数形状非法（fail-closed）")
        stdin_text = clean_stdin
        argv: List[str] = [binary, *clean_args, "--session", self._session]
        if any(a.strip().lower() in (
                "--headed", "--mcp", "--clipboard", "--sandbox",
                "--eval", "--force", "--script",
                "clipboard", "sandbox", "mcp", "eval", "script")
               for a in argv):
            raise AutomationError("forbidden_surface", "永禁面不许进入 CLI 参数")
        if self._runner is not None:
            try:
                proc = self._runner(argv, input=stdin_text,
                                    timeout=self._timeout_s)
            except Exception as exc:
                raise AutomationError(
                    "agent_desktop_runner_failed",
                    "agent-desktop runner failed (fail-closed)") from exc
            stdout = getattr(proc, "stdout", None)
            returncode = getattr(proc, "returncode", None)
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", "replace")
            if not isinstance(stdout, str) or isinstance(returncode, bool) \
                    or not isinstance(returncode, int):
                raise AutomationError(
                    "agent_desktop_bad_envelope",
                    "agent-desktop runner shape mismatch (fail-closed)")
        else:
            try:
                proc = subprocess.run(  # noqa: S603 - 白名单 argv，无 shell
                    argv, input=stdin_text, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=self._timeout_s)
            except subprocess.TimeoutExpired as exc:
                raise AutomationError(
                    "agent_desktop_timeout", "agent-desktop 命令超时已杀") from exc
            stdout, returncode = proc.stdout, proc.returncode
        try:
            payload = json.loads(stdout or "")
        except (ValueError, TypeError):
            payload = None
        if not isinstance(payload, dict):
            raise AutomationError(
                "agent_desktop_bad_envelope",
                "agent-desktop 输出不是 JSON 信封对象（fail-closed）")
        # 合同版本门：只认 2.x 字符串（钉版 1.4.1 合同 2.7）；
        # 缺失/非字符串/异主版本即形状漂移，fail-closed 不猜兼容。
        version = payload.get("version")
        if not isinstance(version, str) \
                or not re.fullmatch(r"2\.\d+", version):
            raise AutomationError(
                "agent_desktop_bad_envelope",
                "agent-desktop 信封 version 非合同 2.x（fail-closed）")
        # ok=true 却带 error 是矛盾信封，不许当成功。
        if payload.get("ok") is True and payload.get("error"):
            raise AutomationError(
                "agent_desktop_bad_envelope",
                "agent-desktop 成功信封带 error（fail-closed）")
        error = payload.get("error")
        error_code = ""
        if isinstance(error, dict):
            error_code = str(error.get("code") or "")
        elif isinstance(error, str):
            error_code = error
        if returncode != 0 or payload.get("ok") is not True:
            code = error_code or str(payload.get("code") or "") \
                or f"exit_{returncode}"
            raise AutomationError(code, f"agent-desktop 失败：{code}")
        if str(payload.get("command") or "") != str(args[0]):
            raise AutomationError(
                "agent_desktop_bad_envelope",
                "agent-desktop 信封 command 与所发命令不符（fail-closed）")
        if "data" not in payload:
            raise AutomationError(
                "agent_desktop_bad_envelope",
                "agent-desktop 成功信封缺 data（fail-closed）")
        data = payload["data"]
        return data if isinstance(data, dict) else {"result": data}

    # ------------------------------------------------------------------ 看
    def observe(self, scope: TargetScope = TargetScope.SCREEN) -> Observation:
        # snapshot data 带 ref_count/tree（不在顶层，见上游契约）；
        # ref_count 形状不符即 fail-closed，不报假计数。
        data = self._run_cli(["snapshot"])
        ref_count = data.get("ref_count")
        if not isinstance(ref_count, int) or isinstance(ref_count, bool) \
                or ref_count < 0:
            raise AutomationError(
                "agent_desktop_bad_envelope",
                "agent-desktop snapshot data.ref_count 形状不符"
                "（fail-closed）")
        count = ref_count
        with self._lock:
            self._revision += 1
            revision = self._revision
        # 只回计数与结构摘要，不回控件文本（私人桌面内容走现有审计口径）。
        return Observation(
            focus=self._focus, scope=scope, captured_at=time.time(),
            summary={"element_count": count, "revision": revision},
            backend="agent-desktop", elements_supported=True)

    def read_foreground_elements(self) -> Dict[str, Any]:
        try:
            obs = self.observe(TargetScope.WINDOW)
        except AutomationError as exc:
            return {"supported": False, "count": 0, "reason": exc.reason}
        return {"supported": True,
                "count": int(obs.summary.get("element_count", 0)), "reason": ""}

    # ------------------------------------------------------------------ 能力
    def capability(self, request: ActionRequest) -> ActionCapability:
        action = label_or_empty(getattr(request, "action", ""), 160).lower()
        if action not in ALLOWED_ACTIONS:
            return ActionCapability(action=action or "<empty>",
                                    reversibility=Reversibility.IRREVERSIBLE,
                                    reason="unsupported_action")
        if action in _REVERSIBLE:
            return ActionCapability(action=action,
                                    reversibility=Reversibility.REVERSIBLE,
                                    reason="read_or_focus_only")
        return ActionCapability(action=action,
                                reversibility=Reversibility.IRREVERSIBLE,
                                reason="desktop_write_cannot_be_undone")

    # ------------------------------------------------------------------ 做
    def execute(self, request: ActionRequest) -> AutomationActionResult:
        action = label_or_empty(getattr(request, "action", ""), 160).lower()
        if not isinstance(getattr(request, "params", None), dict):
            return self._failed(request, "params_invalid")
        if action not in ALLOWED_ACTIONS:
            return self._failed(request, "unsupported_action")
        bad = _forbidden_param_keys(request.params)
        if bad:
            return self._failed(request, f"forbidden_param:{sorted(bad)[0]}")
        try:
            detail = self._dispatch(action, request)
        except AutomationError as exc:
            return self._failed(request, exc.reason)
        with self._lock:
            self._revision += 1
            revision = self._revision
        return AutomationActionResult(
            status="executed", action=label_or_empty(getattr(request, "action", ""), 160), ok=True,
            observation=self._observe_best_effort(),
            detail={"detail": detail, "revision": revision,
                    "backend": "agent-desktop"})

    def _dispatch(self, action: str, request: ActionRequest) -> str:
        params = request.params
        if action in ("snapshot", "list_windows", "foreground"):
            self.observe()
            return "snapshot_taken"
        if action in ("find", "get"):
            ref = self._ref(request)
            if action == "get":
                self._verify_ref(ref)
            else:
                self._run_cli([action, ref])
            return f"{action}_done"
        if action == "open":
            app = label_or_empty(params.get("app") or getattr(request, "target_ref", "")).lower()
            spec = ALLOWED_APPS.get(app)
            if spec is None or not spec.get("exe"):
                raise AutomationError("app_not_allowed", "程序不在白名单")
            self._run_cli(["launch", spec["exe"]], write=True)
            self._focus = spec["label"]
            return "app_opened"
        if action in ("focus", "close"):
            ref = self._ref(request)
            # ref 写动作一律先 get 复核（含 focus/close），不只点击类。
            self._verify_ref(ref)
            self._run_cli([action, ref], write=True)
            if action == "close":
                self._focus = None
            return f"{action}_applied"
        if action in ("click_ref", "select_ref", "scroll_ref", "type_ref"):
            ref = self._ref(request)
            # 点击前验证（NOCA 门）：写动作前紧邻复核 ref 仍可解析——
            # 目标已消失/窗口已变时上游 get fail-closed，写命令绝不发出。
            # ref 是语义定位，元素移动后仍跟随元素本身，不按旧坐标点。
            self._verify_ref(ref)
            if action == "click_ref":
                self._run_cli(["click", ref], write=True)
                return "click_applied"
            if action == "select_ref":
                self._run_cli(["select", ref], write=True)
                return "select_applied"
            if action == "scroll_ref":
                dy = strict_coord(params.get("dy", 0))
                if dy is None:
                    raise AutomationError("invalid_scroll_delta",
                                          "scroll dy must be an integer")
                self._run_cli(["scroll", ref, "--dy", str(dy)], write=True)
                return "scroll_applied"
            text = text_or_none(params.get("text", ""))
            if text is None:
                raise AutomationError("invalid_type_text",
                                      "type text must be bounded text")
            # 文本走 stdin 不进 argv（进程列表可见面不泄输入）。
            self._run_cli(["type", ref, "--stdin"], stdin_text=text, write=True)
            return "type_applied"
        raise AutomationError("unsupported_action", action)

    def _verify_ref(self, ref: str) -> None:
        """写动作前 get 复核：上游 get 成功 data={property, ref, value}
        （value 可为 null 但键必须在；旧形状 ref_id 亦认）。data.ref
        必须正是所查 ref，形状任何不符都 fail-closed 不发写命令。"""
        data = self._run_cli(["get", ref])
        seen = data.get("ref") or data.get("ref_id")
        if seen != ref or "value" not in data or (
                "property" in data
                and not isinstance(data["property"], str)):
            raise AutomationError(
                "ref_recheck_shape_mismatch",
                "agent-desktop get 复核形状不符（fail-closed，不执行写动作）",
            )

    def _ref(self, request: ActionRequest) -> str:
        ref = label_or_empty(request.params.get("ref") or getattr(request, "target_ref", ""))
        if not _REF_RE.match(ref):
            raise AutomationError(
                "invalid_ref", "元素 ref 须为 @snapshot:eN 形，裸坐标/裸 @eN 拒")
        return ref

    def rollback(self, *, request: ActionRequest,
                 result: AutomationActionResult) -> AutomationActionResult:
        if getattr(result, "ok", None) is not True:
            return self._failed(request, "rollback_of_failed_action")
        return self._failed(request, "action_not_reversible")

    # -- DesktopBackend 坐标面：语义引擎不提供物理键鼠，如实拒绝 ----------
    def mouse_position(self):
        raise AutomationError("unsupported_action",
                              "agent-desktop headless 无物理指针面")
    mouse_move = mouse_click = mouse_scroll = key_press = key_text = \
        screenshot = mouse_position

    def _observe_best_effort(self) -> Optional[Observation]:
        try:
            return self.observe(TargetScope.WINDOW)
        except AutomationError:
            return Observation(focus=self._focus, scope=TargetScope.WINDOW,
                               captured_at=time.time(), backend="agent-desktop")

    def _failed(self, request: ActionRequest, error: str) -> AutomationActionResult:
        return AutomationActionResult(
            status="failed",
            action=label_or_empty(getattr(request, "action", ""), 160),
            ok=False,
            error=error,
            observation=self._observe_best_effort(),
        )


__all__ = ["ALLOWED_ACTIONS", "READ_ACTIONS", "WRITE_ACTIONS",
           "FORBIDDEN_PARAMS", "AgentDesktopBackend",
           "find_agent_desktop_binary"]
