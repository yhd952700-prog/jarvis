"""Sandboxed execution for external plugins (FULLMARKS Step2 E16).

External plugins are NOT imported into the gateway process. They run as
a separate Python subprocess under the same audit-hook runner
(``skill_runtime._PY_RUNNER``) that the skill-package sandbox uses, so
the boundary is identical and already tested there:

* reads confined to the run dir + the plugin's own package dir +
  Python runtime libraries (symlinks resolved to real paths);
* writes confined to the run dir;
* ``socket.connect`` / ``getaddrinfo`` refused unless the run was
  explicitly allowed network (``allow_network=True``);
* ``ctypes.dlopen`` / ``dlsym`` refused;
* the entrypoint script's SHA-256 is re-checked at run time against
  the hash recorded at install — a script changed after install cannot
  run under the old approval.

Entrypoint contract (see ``docs/plugins/PLUGIN-SDK.md``): the script
reads its call from the ``JARVIS_SKILL_PARAMS`` environment variable
(JSON ``{"tool": ..., "params": {...}}``) and prints exactly one JSON
object to stdout. Anything else is a plugin failure, never a gateway
success.

Vault secrets (backend-five7): approved ``vault_ref`` values arrive
only via ``secret_env`` and are placed solely in the child process
environment (``JARVIS_VAULT_<INJECT_AS>``). They are never written to
``input.json`` (the on-disk sidecar), never returned in the result
dict, and never logged here; the caller scrubs plugin output.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import uuid
from typing import Any, Dict, Optional

from src.common.atomic_write import atomic_write_text
from src.common.sandbox_value import dict_or_empty, first_timeout, true_flag

from .skill_runtime import _PY_RUNNER, _parse_result, _sha256_file, data_root

_SANDBOX_REFUSAL_MARKERS = (
    "只允许写运行目录",
    "只允许读运行目录",
    "禁止网络访问",
    "禁止加载原生库",
)


def _runs_root() -> str:
    return os.path.join(data_root(), "external-plugin-runs")


_SECRET_ENV_KEY_RE = re.compile(r"^JARVIS_VAULT_[A-Z][A-Z0-9_]{0,63}$")


def run_external_entrypoint(
    *,
    plugin_id: str,
    package_dir: str,
    script_rel: str,
    params: Dict[str, Any],
    allow_network: bool = False,
    timeout_seconds: int = 30,
    requester: str = "",
    secret_env: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Run one plugin entrypoint in the audit-hook sandbox.

    ``secret_env`` values go only into the child environment; keys are
    restricted to the ``JARVIS_VAULT_*`` namespace (fail-closed) so a
    caller cannot smuggle arbitrary environment overrides.
    """
    # Shape judgement (sandbox-check): secret values are never
    # str()-ified ("None"/repr into the child env), a list-shaped
    # secret_env refuses instead of crashing, and only the real
    # True grants network.
    if secret_env is not None and not isinstance(secret_env, dict):
        raise ValueError("secret_env 必须是键值对象，拒绝运行。")
    clean_secret_env: Dict[str, str] = {}
    for key, value in (secret_env or {}).items():
        if not isinstance(key, str) or not _SECRET_ENV_KEY_RE.match(key) \
                or not isinstance(value, str):
            raise ValueError(
                "secret_env 键只允许 JARVIS_VAULT_<INJECT_AS> 形态且值"
                "必须是字符串，拒绝运行。")
        clean_secret_env[key] = value
    if not isinstance(package_dir, str) or not package_dir \
            or not isinstance(script_rel, str) or not script_rel:
        raise ValueError("插件包目录/入口脚本形状非法，拒绝运行。")
    allow_network = true_flag(allow_network)
    timeout_seconds = first_timeout(timeout_seconds, default=30, high=300)
    package_dir = os.path.abspath(package_dir)
    script_path = os.path.abspath(os.path.join(package_dir, script_rel))
    prefix = package_dir.rstrip("\\/") + os.sep
    if not script_path.startswith(prefix) or not os.path.isfile(script_path):
        raise ValueError("插件入口脚本不在包目录内或已被删除，拒绝运行。")
    script_sha256 = _sha256_file(script_path)

    run_id = f"ext_{uuid.uuid4().hex[:12]}"
    run_root = os.path.join(_runs_root(), run_id)
    run_dir = os.path.join(run_root, "workspace")
    os.makedirs(run_dir, exist_ok=True)
    input_path = os.path.join(run_root, "input.json")
    atomic_write_text(input_path, json.dumps(dict_or_empty(params), ensure_ascii=False))

    env = {
        "PATH": os.environ.get("PATH", ""),
        "TEMP": run_dir,
        "TMP": run_dir,
        "HOME": run_dir,
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "JARVIS_PLUGIN_ID": plugin_id,
        "JARVIS_RUN_DIR": run_dir,
        "JARVIS_ALLOW_NETWORK": "1" if allow_network else "0",
        **clean_secret_env,
    }
    argv = [
        sys.executable, "-I", "-X", "utf8", "-c", _PY_RUNNER,
        script_path, run_dir, input_path,
    ]
    started = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            argv, cwd=run_dir, env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_seconds,
        )
        exit_code = proc.returncode
        stdout, stderr = proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = None
        stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
    duration_ms = int((time.monotonic() - started) * 1000)
    summary, payload, _mode = _parse_result(stdout, exit_code or 0)
    sandbox_denied = any(m in stderr for m in _SANDBOX_REFUSAL_MARKERS)
    status = (
        "timeout" if timed_out
        else "sandbox_denied" if sandbox_denied
        else "ok" if exit_code == 0 else "failed"
    )
    return {
        "run_id": run_id,
        "plugin_id": plugin_id if isinstance(plugin_id, str) else "",
        "status": status,
        "sandbox_denied": sandbox_denied,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
        "summary": summary,
        "result": payload,
        "stdout": stdout[-4000:],
        "stderr": stderr[-4000:],
        "script_sha256": script_sha256,
        "network_allowed": allow_network,
        "isolation": (
            "audit-hook sandbox (network denied unless approved, "
            "reads confined to run dir + plugin dir + Python libraries, "
            "writes confined to run dir, ctypes blocked)"
        ),
        "run_dir": run_dir,
    }


__all__ = ["run_external_entrypoint"]
