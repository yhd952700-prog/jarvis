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
- 超时强杀整进程组 + 清残留（深验 2026-12-24）：run 路径建
  telemetry_id 文件、401/失败也落 sessions/session-metadata、
  强杀残留 active_pids/streaming_pids 目录——每次运行后（含失败/
  超时/异常）一律清，Space 拆除走 cleanup_space() 整删 HOME；
- 事件通道优先 --ndjson（默认开）：--json 错误面 stdout 为空、
  不产 JSON 错误，绝不用 --json；成败合 exit+stderr+ndjson
  error 事件判定，绝不只读 stdout；
- 二进制按需下载核 sha256 不捆绑；不在位诚实不可用，不降级 fake。
本适配器为单次任务面，不暴露 --resume：sessions 随每次运行清理，
多轮续会话待 Hughes 连接模型后另行设计（登记触发，不假造）。
审批/Space/审计留 Jarvis 唯一权威，本适配器不作判定。
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import signal
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, Mapping, Optional, Sequence

from src.common.cli_value import argv_text_or_none
from src.common.exit_value import judged_exit_code
from src.common.protocol_value import parse_ndjson_event_lines
from src.common.telemetry_value import judged_env_text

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
#: 每次运行后必清的残留名（深验实测布局：pid 为目录、sessions 为
#: 目录、telemetry_id 为文件；session-metadata* 为 sqlite 及其伴随）。
_RESIDUE_NAMES = frozenset({
    "active_pids", "streaming_pids", "sessions", "telemetry_id"})
_RESIDUE_PREFIXES = ("session-metadata",)
#: stderr 强错误标记：rc=0 却带这些标记同样判失败（合 exit+stderr）。
_STDERR_ERROR_RE = re.compile(
    r"(?im)^\s*(error|fatal)\b|401 unauthorized|"
    r"api_key not found|unauthorized|authentication failed")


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
    if not isinstance(provider_key_var, str) \
            or not _KEY_VAR_RE.match(provider_key_var):
        raise ValueError("provider_key_var must match *_API_KEY")
    if not isinstance(home, (str, Path)) \
            or not isinstance(workdir, (str, Path)) \
            or not str(home) or not str(workdir) \
            or "\x00" in str(home) or "\x00" in str(workdir):
        raise ValueError("invalid home/workdir")
    home, workdir = Path(home), Path(workdir)
    parent = os.environ if parent_env is None else parent_env
    if not isinstance(parent, Mapping):
        parent = {}
    env: Dict[str, str] = {
        "PATH": judged_env_text(parent.get("PATH"),
                                "/usr/local/bin:/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "TMPDIR": str(workdir / "tmp"),
        "TERM": "xterm",
        "LANG": judged_env_text(parent.get("LANG"), "C.UTF-8"),
        "JCODE_NO_TELEMETRY": "1",
        "JCODE_CODEMODE": "0",
    }
    # proxy-check-b: proxy variables judged before passthrough --
    # garbage (javascript:/bad host) dropped instead of riding
    # into the subprocess; NO_PROXY rewritten keeping bypass.
    from src.common.proxy_value import (
        judged_no_proxy_env, proxy_url_or_none)

    for name in _PROXY_VARS:
        raw = parent.get(name)
        if name.lower() == "no_proxy":
            value = judged_no_proxy_env(raw)
        elif name.lower().endswith("_proxy"):
            value = proxy_url_or_none(raw)
        else:
            value = judged_env_text(raw)
        if value:
            env[name] = value
    key = judged_env_text(api_key, max_len=8192)
    if key:
        env[provider_key_var] = key  # 只经 env，不落盘不进 argv
    return env


def build_argv(binary: str, *, provider: str, model: Optional[str],
               prompt: str, json_events: bool = True) -> list:
    """白名单 argv：run 子命令 + 收窄工具名单 + --no-update。

    禁面只查子命令位（本函数写死的 "run"），绝不查 prompt 内容：
    prompt 恰为 "serve" 是合法任务；prompt 以 -- 分隔作字面 MESSAGE，
    "--jarvis"/"--serverless" 等永不被上游解析为 flag（深验 A 片）。
    事件通道优先 --ndjson（默认开，深验 B 片）：错误路径亦产
    start/phase/error 事件；--json 错误面 stdout 为空，永不使用。
    json_events=False 仅供调用方明确要纯文本时关。
    """
    # argv-check: unspawnable text (control chars in the binary
    # path, NUL/surrogates/unbounded prompt) fails here, not as a
    # Popen crash after env/Key assembly.
    if argv_text_or_none(binary, max_len=4096) is None \
            or not binary.strip() or any(
                ord(ch) < 32 or ord(ch) == 127 for ch in binary):
        raise ValueError("invalid binary")
    if argv_text_or_none(prompt) is None:
        raise ValueError("invalid prompt")
    if not isinstance(provider, str) or not _NAME_RE.match(provider):
        raise ValueError("invalid provider")
    if model is not None and (not isinstance(model, str)
                              or not _NAME_RE.match(model)):
        raise ValueError("invalid model")
    if provider in FORBIDDEN_SUBCOMMANDS:
        raise ValueError(f"forbidden surface: {provider}")
    argv = [binary, "--no-update", "--provider", provider,
            "--tools", ",".join(ALLOWED_TOOLS),
            "--disabled-tools", ",".join(sorted(FORBIDDEN_TOOLS))]
    if model:
        argv += ["--model", model]
    argv += ["run"]
    if json_events is True:
        argv += ["--ndjson"]
    argv += ["--", prompt]
    return argv


def parse_ndjson_events(stdout: str):
    """逐行解析 --ndjson 输出；判定委托 protocol_value 唯一权威。

    只收 dict 事件，非 dict/垃圾/超大行诚实保留在 unparsed
    （有界截断），绝不假造事件、绝不因深嵌套崩。
    """
    return parse_ndjson_event_lines(stdout)


def judge_outcome(rc: int, stdout: str, stderr: str, events: Sequence):
    """成败判定合 exit+stderr+ndjson error 事件，绝不只读 stdout。

    垃圾形状 fail-closed：rc 非真 int、events 非真序列、stderr
    非文本一律判失败；error message 只认真文本，容器不以 repr
    骑行进错误文案。返回 (success, error|None)。
    """
    if not isinstance(rc, int) or isinstance(rc, bool):
        return False, "jcode exited with an invalid status"
    if not isinstance(events, (list, tuple)):
        return False, "jcode events are invalid"
    if stderr is not None and not isinstance(stderr, str):
        return False, "jcode stderr is invalid"
    event_error = None
    for event in events:
        if isinstance(event, dict) and (
                event.get("type") == "error" or event.get("error")):
            msg = event.get("message")
            if not isinstance(msg, str) or not msg:
                inner = event.get("error")
                msg = inner if isinstance(inner, str) and inner else None
                if msg is None and isinstance(inner, dict):
                    inner_msg = inner.get("message")
                    msg = inner_msg if isinstance(inner_msg, str) \
                        and inner_msg else None
            event_error = msg or "jcode error event"
            break
    stderr_text = (stderr or "").strip()
    if rc != 0 or event_error or _STDERR_ERROR_RE.search(stderr_text):
        error = event_error or stderr_text or f"jcode exited {rc}"
        return False, error[:4000]
    return True, None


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
                 json_events: bool = True) -> Dict[str, Any]:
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
        residue_remaining: list = []
        try:
            if self._runner is not None:
                proc = self._runner(argv, env=env, cwd=str(work),
                                    timeout=self._timeout_s)
                stdout, stderr, rc = proc.stdout, proc.stderr, proc.returncode
            else:
                stdout, stderr, rc = self._run_real(argv, env, work)
        finally:
            residue_remaining = self._clean_residue()
        events, unparsed = ([], [])
        if json_events:
            events, unparsed = parse_ndjson_events(stdout or "")
        success, error = judge_outcome(
            rc, stdout or "", stderr or "", events)
        result: Dict[str, Any] = {
            "success": success, "exit_code": judged_exit_code(rc), "error": error,
            "stdout": stdout or "", "stderr": stderr or "",
            "tools": list(ALLOWED_TOOLS), "telemetry": "off",
            "residue_clean": not residue_remaining,
            "residue_remaining": residue_remaining}
        if json_events:
            result["events"] = events
            result["unparsed_lines"] = unparsed
        return result

    def _run_real(self, argv: Sequence[str], env: Dict[str, str],
                  work: Path):
        proc = subprocess.Popen(  # noqa: S603 - 白名单 argv，无 shell
            list(argv), env=env, cwd=str(work),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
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

    def cleanup_space(self) -> bool:
        """Space 拆除清理：整删本 Space+员工的 jcode HOME。

        含 sessions/active_pids/streaming_pids/telemetry_id 等全部
        残留（401/失败落的会话亦在内）。只删哈希派生的
        jcode-<digest> 目录本身，symlink 只删链接不跟随。返回
        是否确有删除。进程被强杀、finally 未跑时亦靠此兜底。
        """
        home = self._home
        if home.is_symlink() or home.is_file():
            try:
                home.unlink()
                return True
            except OSError:
                return False
        if not home.is_dir():
            return False
        shutil.rmtree(home, ignore_errors=True)
        return not home.exists()

    def _clean_residue(self) -> list:
        """每次运行后清残留（成功/失败/超时/异常 finally 均跑）。

        深验布局：active_pids/streaming_pids/sessions 是目录
        （旧版 unlink 目录必失败、残留删不掉），telemetry_id 是
        文件，session-metadata* 是 sqlite。os.walk 不跟随
        symlink：链接只删链接，绝不删链接目标（防逃逸 HOME）。
        清后复扫验证，返回仍残留的相对路径清单（空=清零）；
        删不掉不静默吞，调用方据此诚实报未清。
        """
        if not self._home.is_dir() or self._home.is_symlink():
            return []
        for dirpath, dirnames, filenames in os.walk(self._home):
            keep = []
            for name in dirnames:
                path = Path(dirpath) / name
                if name in _RESIDUE_NAMES or name.startswith(
                        _RESIDUE_PREFIXES):
                    try:
                        if path.is_symlink():
                            path.unlink()
                        else:
                            shutil.rmtree(path, ignore_errors=True)
                    except OSError:
                        pass
                elif path.is_symlink():
                    pass  # 不下钻 symlink 目录，链接本身保留
                else:
                    keep.append(name)
            dirnames[:] = keep
            for name in filenames:
                if name in _RESIDUE_NAMES or name.startswith(
                        _RESIDUE_PREFIXES):
                    try:
                        (Path(dirpath) / name).unlink()
                    except OSError:
                        pass

        return _remaining_residue(self._home)


def _remaining_residue(home: Path) -> list:
    """复扫 HOME 内仍存在的残留相对路径（不跟随 symlink）。"""
    found = []
    if not home.is_dir() or home.is_symlink():
        return found
    for dirpath, dirnames, filenames in os.walk(home):
        for name in list(dirnames) + list(filenames):
            if name in _RESIDUE_NAMES or name.startswith(
                    _RESIDUE_PREFIXES):
                found.append(str(
                    (Path(dirpath) / name).relative_to(home)))
        dirnames[:] = [d for d in dirnames
                       if not (Path(dirpath) / d).is_symlink()]
    return sorted(found)
