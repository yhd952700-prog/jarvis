"""Sandbox shape judgement sole authority (sandbox-check 20261226).

Sandbox surfaces read stored/caller shapes at the exact point where a
wrong reading grants network, writable rootfs, host execution, or an
unbounded run: a stored ``"false"`` must never bool()-read as network
allowed, a garbage risk tier must never degrade-continue past an armed
isolation gate, and garbage limits/timeouts must never crash a backend
or silently become "no limit". Whether a sandbox policy *allows* a
bind/env/network mode stays with the TS security core
(``src.computer.sandbox_policy``); this module only judges shapes,
fail-closed: safety flags are on only for the real ``True`` (off only
for the real ``False`` where the safe default is on), numbers must be
finite and bounded, and text is never str()-ified from containers.
"""
from __future__ import annotations

import math
from typing import Any, Optional
from .policy_value import strict_int
from src.common.policy_value import exact_dict_copy
from src.common.policy_value import finite_nonnegative_or_none as _finite_nonnegative_or_none
from src.common.policy_value import RISK_LEVEL_NAMES as _RISK_TIERS
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
from src.common.policy_value import true_bool as _true_bool
judged_sandbox_space = _failure_space_or_none
judged_sandbox_method = _failure_method_or_none
finite_nonneg_number_or_none = _finite_nonnegative_or_none  # sole authority: policy_value.finite_nonnegative_or_none (ci-other-cluster-a20)

# A sandbox run longer than a day is a hung run, not a limit; config
# timeouts for skill/plugin entrypoints are far smaller (300s import
# bound), so their callers pass a tighter ``high``.
MAX_TIMEOUT_SECONDS = 86_400
MAX_CONFIG_TIMEOUT_SECONDS = 3_600


def bounded_positive_int(value: Any, *, high: int) -> Optional[int]:
    """Finite positive int (integral float ok) capped at ``high``.

    Bool/str/container/NaN/inf/<=0 are garbage and read None (no
    limit declared), never a crash and never an unbounded limit.
    """
    if type(value) is int:
        number = value
    elif type(value) is float and math.isfinite(value) \
            and value == int(value):
        number = int(value)
    else:
        return None
    if number <= 0 or type(high) is not int:
        return None
    return min(number, high)


def bounded_positive_number(value: Any, *, high: float) -> Optional[float]:
    """Finite positive number capped at ``high``; garbage reads None."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    if type(high) not in (int, float) \
            or (type(high) is float and not math.isfinite(high)):
        return None
    return min(number, high)


def timeout_or_default(value: Any, default: int, *,
                       high: int = MAX_TIMEOUT_SECONDS) -> int:
    """A usable timeout in seconds: garbage/<=0/bool/non-finite take
    ``default``; a huge value clamps to ``high`` instead of becoming
    effectively no timeout."""
    if type(high) is not int:
        return default
    high = min(high, MAX_TIMEOUT_SECONDS)
    parsed = bounded_positive_int(value, high=high)
    if parsed is not None:
        return parsed
    # Fractional seconds are legitimate for short runs; keep ceil so a
    # 0.5s limit never rounds down to the default.
    number = bounded_positive_number(value, high=float(high))
    if number is not None:
        return max(1, math.ceil(number))
    return default


def first_timeout(*values: Any, default: int,
                  high: int = MAX_TIMEOUT_SECONDS) -> int:
    """First usable timeout among caller/limit values, else default."""
    if type(high) is not int:
        return default
    for value in values:
        parsed = bounded_positive_number(value, high=float(high))
        if parsed is not None:
            return max(1, math.ceil(parsed))
    return default


def risk_tier(value: Any) -> str:
    """Normalised risk tier; garbage/unknown reads CRITICAL.

    An armed isolation gate must never degrade-continue because the
    tier arrived as ``" CRITICAL "`` or an unrecognised word: unknown
    is treated as the most dangerous tier, fail-closed.
    """
    if isinstance(value, str):
        tier = value.strip().upper()
        if tier in _RISK_TIERS:
            return tier
    return "CRITICAL"


def text_or_empty(value: Any, high: Optional[int] = None) -> str:
    """Strings only; a container identity/output reads empty.

    ``high`` bounds identity text; output text stays unbounded
    (callers opt into max_output_size separately).
    """
    if high is not None and type(high) is not int:
        return ""
    if not isinstance(value, str):
        return ""
    return value[:high] if high is not None else value


dict_or_empty = exact_dict_copy


def metadata_or_empty(value: Any) -> dict:
    """Persisted metadata: secret-named keys never ride to disk.

    Delegates the JSON-shape judgement to log_value (sole
    authority for secret-key dropping / bounded copies).
    """
    if not isinstance(value, dict):
        return {}
    from src.common.log_value import judged_jsonable

    cleaned = judged_jsonable(value)
    return cleaned if isinstance(cleaned, dict) else {}


def str_list(value: Any, *, max_items: int = 256,
             max_len: int = 128) -> list:
    """String entries only; a bare string is one entry, never chars."""
    if type(max_items) is not int or type(max_len) is not int:
        return []
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        items = [item for item in value if type(item) is str]
    else:
        return []
    return [item for item in items if item and len(item) <= max_len][
        :max_items]


def command_list(value: Any) -> Optional[list]:
    """A real argv: non-empty list/tuple of strings, else None.

    A bare string is never an argv (it would exec a file named by the
    whole string or iterate characters into a container command).
    """
    if type(value) not in (list, tuple) or not value:
        return None
    if not all(type(item) is str for item in value):
        return None
    if not value[0]:
        return None
    return list(value)


exit_code_or_none = strict_int


def nonneg_int_or_zero(value: Any, *, high: int = 10 ** 15) -> int:
    if type(value) is not int \
            or value < 0 or type(high) is not int:
        return 0
    return min(value, high)


# --- sandbox-check-b: dual-engine security adapter + verdict refill ---
# The TS security core decides; Python only judges shapes crossing the
# envelope both ways. A garbage verdict must never refill as "safe":
# a missing/garbage blocked-bind reason is a refusal, a garbage
# validate result is an error, secret-named env never rides allowed.


readonly_flag = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)
true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def judged_sandbox_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    # Typed sandbox params (binds/env/config) are judged by the
    # TS security core, the single authority. Secret-shaped
    # string scanning silently dropped dangerous bind specs
    # ("/etc/passwd:/data", "~/.aws/credentials:/data" read as
    # KV credentials) so the core never refused them and the
    # mount plan came back empty instead of bind_blocked
    # (ci33-misc). Secret-named keys still drop in the cleaner;
    # env secret names are blocked by the core's sanitize.
    return failure_params_or_none(value, scan_secrets=False)


def sandbox_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'security core refused')


def _bounded_path(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value or len(value) > 4096 \
            or any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def sandbox_parsed_bind_or_none(value: Any) -> Optional[tuple]:
    """TS split_bind_spec verdict: exactly [host, container, options]."""
    if type(value) not in (list, tuple) or len(value) != 3:
        return None
    host, container, options = value
    if _bounded_path(host) is None or _bounded_path(container) is None:
        return None
    if not isinstance(options, str) or len(options) > 128 \
            or any(ord(c) < 0x20 or ord(c) == 0x7F for c in options):
        return None
    return (host, container, options)


def sandbox_blocked_reason_or_invalid(result: Any) -> Optional[str]:
    """Blocked-bind verdict: None only for the real null reason.

    Missing/garbage reason reads ``invalid_verdict`` (blocked),
    never safe.
    """
    # refusal-check 2026-12-28: evil dict/str hooks crashed the
    # verdict read and secret/bidi reason text rode raw. Exact
    # container only; text judgement delegates to failure_value
    # (NFKC one spelling, split-secret/invisible never ride).
    if type(result) is not dict or "reason" not in result:
        return "invalid_verdict"
    reason = result["reason"]
    if reason is None:
        return None
    from src.common.failure_value import failure_text_or_empty
    text = failure_text_or_empty(reason, 4096)
    return text or "invalid_verdict"


def sandbox_mount_rows_or_none(value: Any) -> Optional[list]:
    """Mount-plan verdict rows; garbage container reads None.

    Garbage rows are skipped (less access, fail-closed); only a
    real False makes a mount writable.
    """
    if type(value) not in (list, tuple):
        return None
    rows = []
    for row in value[:1000]:
        if type(row) is not dict:
            continue
        host = _bounded_path(row.get("host_path"))
        container = _bounded_path(row.get("container_path"))
        if host is None or container is None:
            continue
        rows.append({"host_path": host, "container_path": container,
                     "read_only": row.get("read_only") is not False})
    return rows


def sandbox_env_mapping_or_none(value: Any) -> Optional[dict]:
    """Sanitized-env verdict; secret-named keys never ride allowed."""
    if not isinstance(value, dict):
        return None
    from src.common.log_value import judged_jsonable
    cleaned = judged_jsonable(value)
    if not isinstance(cleaned, dict):
        return None
    return {k: v for k, v in cleaned.items()
            if isinstance(k, str) and isinstance(v, str)}


def sandbox_refusal_reason_or_none(value: Any) -> Optional[str]:
    """Machine refusal reason: bounded ASCII snake_case token only.

    refusal-check 2026-12-28: an evil str subclass crashed the
    read, fullwidth/ß spellings were a second identity beside
    the true token (``islower`` is Unicode-wide), and a
    secret-shaped token rode as the reason despite the
    caller's never-echo-secret contract. Exact str, NFKC one
    spelling, ASCII token, split-secret screen delegates to
    audit_value.
    """
    if type(value) is not str or not value or len(value) > 128:
        return None
    import re
    import unicodedata
    text = unicodedata.normalize("NFKC", value)
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", text) \
            or len(text) > 128:
        return None
    from src.common.audit_value import _split_secret
    return None if _split_secret(text) else text


# --- cua-audit 20261229: sandbox readiness judgement ---
# Learned from trycua/cua (MIT parts; Spaces/Driver Bench are
# FSL-1.1-MIT, design only, no code copied): "Sandboxes need no
# agent inside. Readiness comes from the runtime and optional
# port probes." Jarvis had no readiness authority, so a caller
# could read a garbage/variant runtime state or a truthy probe
# ("true"/1) as ready and dispatch work into a dead sandbox.
# Sole authority here: ready only for the exact runtime state
# "running" with every declared probe the real True; a real
# False probe or a known stopped state is not_ready; anything
# garbage/variant is inconclusive, never ready.

_SANDBOX_STOPPED_STATES = ("stopped", "exited", "failed", "paused")


def judged_sandbox_readiness(runtime_state: Any,
                             port_probes: Any = None) -> str:
    """ready / not_ready / inconclusive; garbage never ready."""
    if type(runtime_state) is not str:
        return "inconclusive"
    if runtime_state in _SANDBOX_STOPPED_STATES:
        return "not_ready"
    if runtime_state != "running":
        return "inconclusive"
    if port_probes is None:
        return "ready"
    if type(port_probes) not in (list, tuple):
        return "inconclusive"
    for probe in port_probes[:1000]:
        if probe is False:
            return "not_ready"
        if probe is not True:
            return "inconclusive"
    return "ready"


# --- openhands-audit 20261229: agent backend placement judgement ---
# Learned from OpenHands/OpenHands (MIT, design only, no code
# copied): agents run on local/Docker/VM/cloud backends, and
# "without a sandbox" the agent-server runs directly on the
# machine with full filesystem access. Jarvis had sandbox
# readiness but no placement authority, so an unsandboxed
# local coding agent could start as if it were contained.
# Sole authority here: sandboxed backends run; unsandboxed
# local runs only with the owner's explicit real-True ack of
# full access; unsandboxed remote never runs (ack cannot
# contain someone else's machine); garbage never runs.

_AGENT_BACKENDS = ("local", "docker", "vm", "cloud")


def judged_agent_backend(mode: Any, sandboxed: Any,
                         owner_ack: Any = False) -> Optional[str]:
    """run_sandboxed / run_full_access_acknowledged /
    refuse_unsandboxed_local / refuse_unsandboxed_remote /
    None for garbage."""
    if type(mode) is not str or mode not in _AGENT_BACKENDS:
        return None
    if sandboxed is True:
        return "run_sandboxed"
    if sandboxed is not False:
        return None
    if mode != "local":
        return "refuse_unsandboxed_remote"
    if owner_ack is True:
        return "run_full_access_acknowledged"
    return "refuse_unsandboxed_local"


def agent_may_run(mode: Any, sandboxed: Any,
                  owner_ack: Any = False) -> bool:
    return judged_agent_backend(mode, sandboxed, owner_ack) in (
        "run_sandboxed", "run_full_access_acknowledged")


# --- E2B audit (queue 58): sandbox lifecycle admission ---
# E2B defaults timeout=5min + onTimeout=kill (state lost) and
# paused retention indefinite; Jarvis inverts both: wanting to
# keep state never defaults to kill, retention is always
# bounded, cloud is never the default (local first, cloud only
# with the owner's real-True approval), a filesystem-only
# snapshot never claims memory restore, auto-resume exists
# only after a pause. Garbage reads None and never runs.

MAX_RETENTION_SECONDS = 30 * 86_400
_DEFAULT_RETENTION_SECONDS = 7 * 86_400
_DEFAULT_TIMEOUT_SECONDS = 300


def judged_sandbox_lifecycle(spec: Any) -> Optional[dict]:
    if type(spec) is not dict:
        return None
    space = spec.get("space")
    if type(space) is not str or not space.strip():
        return None
    backend = spec.get("backend", "local")
    if backend not in ("local", "cloud"):
        return None
    if backend == "cloud" and spec.get("owner_approved") is not True:
        return None
    if spec.get("public_port_exposed") is True \
            and spec.get("owner_approved") is not True:
        return None
    if "timeout_seconds" in spec:
        timeout = bounded_positive_int(
            spec["timeout_seconds"], high=MAX_TIMEOUT_SECONDS)
        if timeout is None:
            return None
    else:
        timeout = _DEFAULT_TIMEOUT_SECONDS
    want_keep = spec.get("want_keep") is True
    on_timeout = spec.get("on_timeout", "pause")
    if on_timeout not in ("pause", "kill"):
        return None
    if want_keep and on_timeout == "kill":
        return None
    auto_resume = spec.get("auto_resume", False)
    if auto_resume is not True and auto_resume is not False:
        return None
    if auto_resume and on_timeout != "pause":
        return None
    snapshot = spec.get("snapshot_kind", "memory")
    if snapshot not in ("memory", "filesystem"):
        return None
    if snapshot == "filesystem":
        if spec.get("resume_memory") is True or auto_resume:
            return None
    if "retention_seconds" in spec:
        retention = bounded_positive_int(
            spec["retention_seconds"], high=MAX_RETENTION_SECONDS)
        if retention is None:
            return None
    else:
        retention = _DEFAULT_RETENTION_SECONDS
    return {
        "space": space.strip(), "backend": backend,
        "timeout_seconds": timeout, "on_timeout": on_timeout,
        "auto_resume": auto_resume, "snapshot_kind": snapshot,
        "retention_seconds": retention,
        "resume_restores_memory": snapshot == "memory",
    }


def sandbox_may_resume(spec: Any, state: Any) -> bool:
    return type(state) is str and state == "paused" \
        and judged_sandbox_lifecycle(spec) is not None
