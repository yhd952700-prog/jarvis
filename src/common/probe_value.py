"""Desktop probe judgement (desktop-check).

``src/desktop/probe.py`` took caller/stored values straight into
urllib/socket: container URLs crashed ``http_json`` (documented
never-raises), ``file://`` was actually read then crashed on a
``None`` status, garbage timeouts crashed or hung, ``True``/``0``
read as a free port, garbage ports/hosts crashed bind, ``pick_port``
crashed past 65535, bare-string port lists iterated characters
into URLs (container repr rode the exception), and tampered
``getaddrinfo`` shapes crashed ``lan_addresses`` while ``0.0.0.0``
read as a LAN address. This module is the single authority;
port/timeout judgement delegates to ``show_value``/``timeout_value``.
"""
from __future__ import annotations

import ipaddress
import re
from typing import Any
from urllib.parse import urlsplit

from .show_value import judged_port
from .timeout_value import timeout_seconds_or_default

__all__ = [
    "judged_probe_method",
    "judged_probe_params",
    "judged_probe_space",
    "lan_ip_or_none",
    "owner_label_text",
    "pid_or_none",
    "probe_count_or_none",
    "probe_host_or_none",
    "probe_port_or_none",
    "probe_ports",
    "probe_timeout",
    "probe_error_parts",
    "probe_url_or_none",
    "dependency_probe_verdict_or_none",
    "pid_probe_verdict_or_none",
]

_MAX_URL = 2048
_HOST_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$")


def probe_port_or_none(value: Any) -> int | None:
    """Real int port 1..65535 (delegates show_value), else None."""
    return judged_port(value)


def probe_timeout(value: Any, default: float = 3.0) -> float:
    """Judged probe timeout capped at 60s, else the safe default."""
    return timeout_seconds_or_default(value, default, high=60.0)


def probe_url_or_none(value: Any) -> str | None:
    """Bounded http(s) URL with a host and no credentials, else None.

    Probe targets are gateway base URLs (loopback or LAN); other
    schemes (file/ftp/data) are never probed.
    """
    if not isinstance(value, str) or not value or len(value) > _MAX_URL:
        return None
    if value != value.strip() or any(ord(c) < 33 or ord(c) == 127 for c in value):
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    if port is not None and probe_port_or_none(port) is None:
        return None
    return value


def probe_host_or_none(value: Any) -> str | None:
    """Bounded IP/hostname token for bind probes, else None."""
    if not isinstance(value, str):
        return None
    host = value.strip()
    if not host or len(host) > 253:
        return None
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    if ".." in host or not _HOST_RE.match(host):
        return None
    return host


def probe_count_or_none(value: Any) -> int | None:
    """Real int scan count 1..10000, else None (bool never count)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 10000 else None


def probe_ports(value: Any) -> list[int]:
    """Judged ports from a true list/tuple/range; text never iterates."""
    if not isinstance(value, (list, tuple, range)):
        return []
    out: list[int] = []
    for item in list(value)[:256]:
        port = probe_port_or_none(item)
        if port is not None and port not in out:
            out.append(port)
    return out


def pid_or_none(value: Any) -> int | None:
    """Real int pid 1..2**31-1, else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 2**31 - 1 else None


def lan_ip_or_none(value: Any) -> str | None:
    """Usable LAN IPv4 text; loopback/link-local/multicast/
    unspecified/reserved never read as a LAN address."""
    if not isinstance(value, str):
        return None
    try:
        parsed = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    if parsed.version != 4 or parsed.is_loopback or parsed.is_link_local \
            or parsed.is_multicast or parsed.is_unspecified or parsed.is_reserved:
        return None
    return str(parsed)


def owner_label_text(value: Any) -> str:
    """Bounded single-line owner label; container repr never rides."""
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return text[:300]


# --- probe-check: dual-engine probe contract shapes ---
# dependency_probe / pid_probe adapters took tampered shapes
# straight through (container space repr into envelope,
# unhashable/unknown method crash/echo, bare/secret params,
# huge space, non-mapping unwrap crash, container error repr,
# transport/sidecar raw echo, garbage envelope touching the
# sidecar, non-mapping outcome crash). Judgement delegates to
# failure_value; garbage fails closed, nothing echoes.

def judged_probe_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_probe_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_probe_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def probe_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


# --- probe-check-b: verdict backfill judgement ---
# The pid/dependency probe callers took the verdict straight
# back: a tampered "dead" for a positive pid read as proven
# exited (its temp files become garbage), a tampered
# "missing"/"present"/"healthy"/"no_block" fabricated or hid
# missing core dependencies, a non-mapping verdict crashed,
# and container action/source reprs (secret included) echoed.
# Only the exact shape the TS core emits, consistent with the
# staged facts, is accepted; garbage reads None, fail-closed.

def _exact_verdict(verdict, expected):
    """Exact TS verdict shape matching the expected action."""
    if type(verdict) is not dict or expected is None:
        return None
    action, source = expected
    if source is None:
        if set(verdict) != {"action"}:
            return None
    elif set(verdict) != {"action", "source"} \
            or verdict.get("source") != source \
            or type(verdict.get("source")) is not str:
        return None
    if type(verdict.get("action")) is not str \
            or verdict["action"] != action:
        return None
    return {"action": action} if source is None \
        else {"action": action, "source": source}


def _bool_fact(params, name):
    value = params.get(name)
    return value if type(value) is bool else None


def _int_text_fact(params, name):
    value = params.get(name)
    if type(value) is not str or not value or len(value) > 20:
        return None
    text = value[1:] if value.startswith("-") else value
    if not text.isdigit():
        return None
    return int(value)


def _error_source(params):
    value = params.get("error_source")
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > 64:
        return ""
    return value


def pid_probe_verdict_or_none(verdict, params):
    """Judged pid-probe verdict consistent with staged facts."""
    if type(params) is not dict:
        return None
    phase = params.get("phase")
    source = _error_source(params)
    if source == "":
        return None
    expected = None
    if phase in ("le", "self", "platform") and source:
        expected = ("raise", source)
    elif phase == "le":
        exact = _bool_fact(params, "is_exact_int")
        if exact is None:
            return None
        if exact:
            pid = _int_text_fact(params, "pid_text")
            if pid is None:
                return None
            dead = pid <= 0
        else:
            dead = _bool_fact(params, "le_result")
            if dead is None:
                return None
        expected = ("dead" if dead else "continue", None)
    elif phase == "self":
        both = _bool_fact(params, "both_exact_int")
        if both is None:
            return None
        if both:
            pid = _int_text_fact(params, "pid_text")
            own = _int_text_fact(params, "self_text")
            if pid is None or own is None:
                return None
            alive = pid == own
        else:
            alive = _bool_fact(params, "eq_result")
            if alive is None:
                return None
        expected = ("alive" if alive else "continue", None)
    elif phase == "platform":
        exact = _bool_fact(params, "name_is_exact_str")
        if exact is None:
            return None
        if exact:
            name = params.get("name_text")
            if type(name) is not str or len(name) > 64:
                return None
            windows = name == "nt"
        else:
            windows = _bool_fact(params, "eq_result")
            if windows is None:
                return None
        expected = ("windows" if windows else "posix", None)
    elif phase == "posix":
        outcome = params.get("outcome")
        if outcome == "ok":
            expected = ("alive", None)
        elif outcome == "error":
            lookup = _bool_fact(params, "is_lookup")
            os_error = _bool_fact(params, "is_os_error")
            if lookup is None or os_error is None:
                return None
            if lookup:
                expected = ("dead", None)
            elif os_error:
                expected = ("alive", None)
            elif source:
                expected = ("raise", source)
            else:
                return None
        else:
            return None
    elif phase == "windows":
        outcome = params.get("outcome")
        if outcome == "exception":
            expected = ("alive_log", None)
        elif outcome == "exit_query_failed":
            expected = ("alive", None)
        elif outcome in ("no_handle", "exit_code"):
            exact = _bool_fact(params, "value_is_exact_int")
            if exact is None:
                return None
            if exact:
                value = _int_text_fact(params, "value_text")
                if value is None:
                    return None
                alive = value != 87 if outcome == "no_handle" \
                    else value == 259
            else:
                alive = _bool_fact(params, "cmp_result")
                if alive is None:
                    return None
            expected = ("alive" if alive else "dead", None)
        else:
            return None
    else:
        return None
    return _exact_verdict(verdict, expected)


def dependency_probe_verdict_or_none(verdict, params):
    """Judged dependency-probe verdict consistent with facts."""
    if type(params) is not dict:
        return None
    phase = params.get("phase")
    source = _error_source(params)
    if source == "":
        return None
    expected = None
    if phase == "probe" and source:
        swallowed = _bool_fact(params, "is_swallowed_error")
        if swallowed is None:
            return None
        expected = ("missing", None) if swallowed \
            else ("raise", source)
    elif phase == "probe":
        spec_none = _bool_fact(params, "spec_is_none")
        if spec_none is None:
            return None
        expected = ("missing" if spec_none else "present", None)
    elif phase in ("health_missing", "health_names",
                   "health_blocking") and source:
        expected = ("raise", source)
    elif phase == "health_missing":
        truthy = _bool_fact(params, "missing_truthy")
        if truthy is None:
            return None
        expected = ("degraded" if truthy else "healthy", None)
    elif phase == "health_names":
        expected = ("continue", None)
    elif phase == "health_blocking":
        index = params.get("index")
        if type(index) is not int or not 0 <= index <= 100000:
            return None
        blocking = _bool_fact(params, "blocking_truthy")
        is_last = _bool_fact(params, "is_last")
        if blocking is None or is_last is None:
            return None
        if blocking:
            expected = ("blocks", None)
        elif is_last:
            expected = ("no_block", None)
        else:
            expected = ("continue", None)
    else:
        return None
    return _exact_verdict(verdict, expected)
