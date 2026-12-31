"""子进程环境策略（适配 Hermes local_env_policy + env_passthrough）。

口径：
- 子进程环境默认剥掉一切密钥样变量（*KEY*/*TOKEN*/*SECRET*/*PASSWORD*/
  *CREDENTIAL*/*AUTH* 及已知 provider 凭证名），环境里的密钥不因终端
  命令而扩散。
- passthrough 注册表只放行非密钥变量名；密钥样名字注册即拒绝
  （上游 env_passthrough 同口径：blocklist 不能被 passthrough 绕过）。
- 凭证只经 vault 短时注入：调用方在执行瞬间把 secret_provider 取到的
  值作为 injected 传入，只进子进程 env，不落盘、不进日志/历史；
  输出回显时由 local 层按值擦除。
"""
from __future__ import annotations

import os
import re
import threading
from typing import Dict, Iterable, Optional

SECRET_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "AUTH")
# Segment markers (terminal-check-f): DB_PASS / MYSQL_PWD /
# SESSION_COOKIE / MY_PRIVATE / MASTER_PASSPHRASE / SIGNING_SALT /
# MNEMONIC / SEED_PHRASE leaked into the child env because only
# whole-substring markers were judged. Segments split on "_" so
# benign compounds (COMPASS, BYPASS) keep.
SECRET_SEGMENTS = frozenset({
    "PASS", "PASSWD", "PWD", "PASSPHRASE", "PRIVATE", "BEARER",
    "COOKIE", "MNEMONIC", "SEED", "SALT", "DSN", "SIGNING",
    "ENCRYPTION",
})
# Connection-string names carry embedded credentials by shape.
SECRET_SUFFIXES = ("_DATABASE_URL", "_REDIS_URL", "_MONGODB_URI",
                   "_AMQP_URL", "_CONNECTION_STRING")
# 已知 provider/平台凭证名（Hermes local_env_policy blocklist 本地面子集，
# 密钥样后缀规则之外再点名，防无标记名漏过）。
BLOCKED_ENV_NAMES = frozenset({
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY",
    "GEMINI_API_KEY", "DEEPSEEK_API_KEY", "OPENROUTER_API_KEY",
    "GH_TOKEN", "GITHUB_TOKEN", "AWS_BEARER_TOKEN_BEDROCK",
    "GOOGLE_APPLICATION_CREDENTIALS", "VERTEX_CREDENTIALS_PATH",
    "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET", "DAYTONA_API_KEY",
    "VERCEL_TOKEN", "VERCEL_OIDC_TOKEN", "EMAIL_PASSWORD",
})
_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_lock = threading.Lock()
_passthrough: set = set()


def is_secret_env_name(name: str) -> bool:
    # Exact str only; garbage/evil names read secret (fail-closed
    # strip, never a hook-decided pass) -- terminal-check-f.
    if type(name) is not str or not name:
        return True
    upper = name.upper()
    if upper in BLOCKED_ENV_NAMES \
            or upper in ("DATABASE_URL", "REDIS_URL", "MONGODB_URI",
                         "AMQP_URL", "CONNECTION_STRING", "DSN") \
            or upper.endswith(SECRET_SUFFIXES):
        return True
    if any(m in upper for m in SECRET_MARKERS):
        return True
    return any(seg in SECRET_SEGMENTS for seg in upper.split("_"))


def register_env_passthrough(var_names: Iterable[str]) -> list:
    """登记可透传的非密钥变量名；密钥样/非法名拒绝并返回被拒名单。"""
    from src.common.policy_value import str_entries

    from src.common.terminal_value import (
        MAX_PASSTHROUGH_NAMES, env_name_or_none)

    refused = []
    with _lock:
        for raw in str_entries(var_names):
            name = env_name_or_none(raw)
            if name is None or is_secret_env_name(name) \
                    or (name not in _passthrough
                        and len(_passthrough) >= MAX_PASSTHROUGH_NAMES):
                refused.append(raw if isinstance(raw, str) else "")
            else:
                _passthrough.add(name)
    return refused


def clear_env_passthrough() -> None:
    with _lock:
        _passthrough.clear()


def child_env(*, injected: Optional[Dict[str, str]] = None,
              base: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """构造子进程环境：剥密钥 + passthrough 已登记名 + vault 注入值。

    injected 只接受合法变量名；值原样进 env（调用方负责只在执行瞬间
    从 vault 取、且不把值写进任何持久面）。
    """
    from src.common.terminal_value import env_map_clean

    # Garbage base/injected entries are dropped, never repr-ified
    # into Popen (non-str values / NUL crashed spawn).
    source = env_map_clean(os.environ if base is None else base)
    env = {k: v for k, v in source.items() if not is_secret_env_name(k)}
    with _lock:
        allowed = set(_passthrough)
    for name in allowed:
        if name in source and not is_secret_env_name(name):
            env[name] = source[name]
    for name, value in env_map_clean(injected).items():
        env[name] = value
    return env


def scrub_secret_values(text: str, values: Iterable[str]) -> str:
    """把注入密钥的明文值从输出文本里擦除（防命令回显密钥）。"""
    # Exact str text only: an evil subclass replace() hook must
    # not decide scrubbing (terminal-check-f).
    out = text if type(text) is str else ""
    # Vault values arrive as SecretStr (str subclass, masked
    # repr); exact-type entry judgement dropped them, so the
    # echoed secret survived scrubbing. Read the underlying
    # plain str directly (subclass hooks never run).
    if isinstance(values, str):
        items = [values]
    else:
        # Bounded slice: list(values) materialised an unbounded
        # iterable before the cap (terminal-check-f).
        try:
            from itertools import islice

            items = list(islice(iter(values), 1000))
        except Exception:
            items = []
    for value in items:
        if isinstance(value, str):
            needle = str.__str__(value)
            if len(needle) >= 4:
                out = out.replace(needle, "[redacted]")
    return out
