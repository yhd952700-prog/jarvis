"""jcode 员工编码工具位适配（正式集成，2026-12-23）。

上游 1jehuang/jcode v1.11.7（632b29e，MIT © Jeremy Huang；vendor
ratatui-jcode MIT）。只作员工编码工具位外部子进程，绝不作核心
Runtime（其 serve/ambient/cloud/mobile/account 面永不启用）。
POC + 真 Key 实测已过（JOURNAL-jcode-poc/realkey-2026122x）。

硬条件写死在本适配器，调用方不可放宽：
- 每 Space 独立 HOME/XDG/TMPDIR/工作目录（哈希派生，不共享）；
- JCODE_NO_TELEMETRY=1 + --no-update + JCODE_CODEMODE=0；
- Key 只经 env 注入，不落盘、不进 argv、不进日志；
- proxy/SSL 变量透传（隔离 env -i 曾致静默重试，POC 根因）；
- 工具名单收窄 bash/read/write/apply_patch，禁 gmail/browser/swarm；
- 超时强杀整进程组 + 清 active_pids/streaming_pids 残留；
- 二进制按需下载核 sha256 不捆绑；不在位诚实不可用，不降级 fake。
审批/Space/审计留 Jarvis 唯一权威，本适配器不作判定。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, Mapping, Optional, Sequence

#: 钉版与按需下载校验（linux-x86_64 tar.gz，POC SHA256SUMS 实测）。
JCODE_VERSION = "1.11.7"
JCODE_TARBALL_SHA256 = (
    "b8188deb7f65b1297570bfff213e8e891538895ecf7719018e89810132c7372f")
#: 工具名单唯一权威：只许这四件，其余（含 gmail/browser/swarm）永禁。
ALLOWED_TOOLS = ("bash", "read", "write", "apply_patch")
FORBIDDEN_TOOLS = frozenset({"gmail", "browser", "swarm", "codemode"})
#: 永禁子命令面（第二 Runtime 面）。
FORBIDDEN_SUBCOMMANDS = frozenset({
    "serve", "ambient", "cloud", "mobile", "account", "login",
    "pair", "companion", "dictate", "api-bridge", "self-dev",
})
_PROXY_VARS = (
    "http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
    "all_proxy", "ALL_PROXY", "no_proxy", "NO_PROXY",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE",
)
_DEFAULT_TIMEOUT_S = 300.0
#: provider/model 白名单形：不以 - 开头（防 flag 注入），无空格/分号等。
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
#: Key 注入变量名形：大写下划线且以 _API_KEY 结尾，永不覆盖保留 env。
_KEY_VAR_RE = re.compile(r"^[A-Z][A-Z0-9_]*_API_KEY$")


class JcodeUnavailable(RuntimeError):
    """二进制不在位/校验失败：诚实不可用，绝不降级 fake。"""


def find_jcode_binary(explicit: Optional[str] = None) -> Optional[str]:
    candidate = explicit or os.environ.get("JARVIS_JCODE_BIN") or ""
    if candidate:
        return candidate if os.path.isfile(candidate) and os.access(
            candidate, os.X_OK) else None
    return shutil.which("jcode")


def verify_tarball_sha256(path: str) -> bool:
    """按需下载落盘后核 sha256；不符即拒用（fail-closed）。"""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == JCODE_TARBALL_SHA256


def space_home(base_dir: str, space_id: str, employee_id: str) -> Path:
    """每 Space+员工独立 HOME，哈希派生防路径注入与跨 Space 共享。"""
    if not space_id:
        raise ValueError("space_id required (fail-closed, no default Space)")
    if "\x00" in space_id or "\x00" in employee_id:
        # NUL 是派生分隔符：含 NUL 的 id 可跨界碰撞到另一 Space+员工。
        raise ValueError("space_id/employee_id must not contain NUL")
    digest = hashlib.sha256(
        f"{space_id}\x00{employee_id}".encode()).hexdigest()[:24]
    return Path(base_dir) / f"jcode-{digest}"


def build_env(*, home: Path, workdir: Path, api_key: str,
              provider_key_var: str = "DEEPSEEK_API_KEY",
              parent_env: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """隔离 env：只透传 proxy/SSL/PATH，遥测/更新/codemode 写死关。"""
    if not _KEY_VAR_RE.match(provider_key_var):
        raise ValueError(
            f"provider_key_var must match *_API_KEY: {provider_key_var!r}")
    parent = os.environ if parent_env is None else parent_env
    env: Dict[str, str] = {
        "PATH": parent.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "TMPDIR": str(workdir / "tmp"),
        "TERM": "xterm",
        "LANG": parent.get("LANG", "C.UTF-8"),
        "JCODE_NO_TELEMETRY": "1",
        "JCODE_CODEMODE": "0",
    }
    for name in _PROXY_VARS:
        if parent.get(name):
            env[name] = parent[name]
    if api_key:
        env[provider_key_var] = api_key  # 只经 env，不落盘不进 argv
    return env


def build_argv(binary: str, *, provider: str, model: Optional[str],
               prompt: str, json_events: bool = False) -> list:
    """白名单 argv：run 子命令 + 收窄工具名单 + --no-update。

    禁面只查子命令位（本函数写死的 "run"），绝不查 prompt 内容：
    prompt 恰为 "serve" 是合法任务；prompt 以 -- 分隔作字面 MESSAGE，
    "--jarvis"/"--serverless" 等永不被上游解析为 flag（深验 A 片）。
    json_events=True 加上游 run --ndjson（v1.11.7 run --help 实测），
    默认关。
    """
    for label, value in (("provider", provider), ("model", model)):
        if value is not None and not _NAME_RE.match(value):
            raise ValueError(f"invalid {label}: {value!r}")
    if provider in FORBIDDEN_SUBCOMMANDS:
        raise ValueError(f"forbidden surface: {provider}")
    argv = [binary, "--no-update", "--provider", provider,
            "--tools", ",".join(ALLOWED_TOOLS),
            "--disabled-tools", ",".join(sorted(FORBIDDEN_TOOLS))]
    if model:
        argv += ["--model", model]
    argv += ["run"]
    if json_events:
        argv += ["--ndjson"]
    argv += ["--", prompt]
    return argv


def parse_ndjson_events(stdout: str):
    """逐行解析 --ndjson 输出；解析失败行诚实保留，绝不假造事件。"""
    events, unparsed = [], []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            unparsed.append(line)
    return events, unparsed


class JcodeCodingTool:
    """员工编码工具位：外部子进程，runner 可注入（测试假 CLI）。"""

    name = "jcode_coding"

    def __init__(self, *, binary: Optional[str] = None,
                 base_dir: str, space_id: str, employee_id: str = "",
                 provider: str = "deepseek", model: Optional[str] = None,
                 timeout_s: float = _DEFAULT_TIMEOUT_S,
                 workdir_root: Optional[str] = None,
                 runner: Optional[Callable[..., Any]] = None) -> None:
        if timeout_s <= 0:
            raise ValueError("timeout_s must be positive")
        self._binary = find_jcode_binary(binary)
        self._home = space_home(base_dir, space_id, employee_id)
        self._provider = provider
        self._model = model
        self._timeout_s = timeout_s
        # 可选工作目录围栏：设了则 workdir（symlink 解析后）必须在其内。
        # 不设 = 调用方（Jarvis Space 权威）自担 workdir 选址，如项目目录。
        self._workdir_root = (Path(workdir_root).resolve()
                              if workdir_root else None)
        self._runner = runner

    @property
    def available(self) -> bool:
        return self._binary is not None

    def run_task(self, *, prompt: str, workdir: str, api_key: str,
                 provider_key_var: str = "DEEPSEEK_API_KEY",
                 json_events: bool = False) -> Dict[str, Any]:
        if not self._binary:
            raise JcodeUnavailable(
                "jcode 二进制不在位（按需下载核 sha256 后可用，"
                "未执行任何操作，不降级 fake）")
        if not prompt.strip():
            raise ValueError("prompt required")
        work = Path(workdir)
        if self._workdir_root is not None:
            resolved = work.resolve()
            if resolved != self._workdir_root and \
                    self._workdir_root not in resolved.parents:
                raise ValueError(
                    f"workdir escapes workdir_root: {workdir!r}")
            work = resolved
        (work / "tmp").mkdir(parents=True, exist_ok=True)
        self._home.mkdir(parents=True, exist_ok=True)
        env = build_env(home=self._home, workdir=work, api_key=api_key,
                        provider_key_var=provider_key_var)
        argv = build_argv(self._binary, provider=self._provider,
                          model=self._model, prompt=prompt,
                          json_events=json_events)
        try:
            if self._runner is not None:
                proc = self._runner(argv, env=env, cwd=str(work),
                                    timeout=self._timeout_s)
                stdout, stderr, rc = proc.stdout, proc.stderr, proc.returncode
            else:
                stdout, stderr, rc = self._run_real(argv, env, work)
        finally:
            self._clean_residue()
        result: Dict[str, Any] = {
            "success": rc == 0, "exit_code": rc,
            "stdout": stdout or "", "stderr": stderr or "",
            "tools": list(ALLOWED_TOOLS), "telemetry": "off"}
        if json_events:
            events, unparsed = parse_ndjson_events(stdout or "")
            result["events"] = events
            result["unparsed_lines"] = unparsed
        return result

    def _run_real(self, argv: Sequence[str], env: Dict[str, str],
                  work: Path):
        proc = subprocess.Popen(  # noqa: S603 - 白名单 argv，无 shell
            list(argv), env=env, cwd=str(work),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            start_new_session=True)
        try:
            stdout, stderr = proc.communicate(timeout=self._timeout_s)
        except subprocess.TimeoutExpired:
            # 超时强杀整进程组（静默重试面 POC 实测，须强杀）。
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
            try:
                stdout, stderr = proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                # 有子孙逃出进程组且占住管道：不再无限等，诚实报超时。
                proc.kill()
                proc.wait()
                stdout, stderr = "", ""
            return stdout, (stderr or "") + "\n[jcode timeout killed]", 124
        return stdout, stderr, proc.returncode

    def _clean_residue(self) -> None:
        for name in ("active_pids", "streaming_pids"):
            for path in self._home.rglob(name):
                try:
                    path.unlink()
                except OSError:
                    pass
