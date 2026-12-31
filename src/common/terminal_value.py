"""Terminal execution shape judgement (terminal check 2026-12-26).

Single authority for what may shape a terminal action beyond the
session face (``session_value`` owns session/bot/space identity,
secret names and session timeouts; this module delegates to it).

Before this, each terminal face str()-ified or bool()-read its
own inputs: ``evaluate_shell(shell_enabled="false",
is_owner="false")`` opened the owner shell, an unknown risk
string read as no-approval-needed, a bare-string argv executed
character by character, a NaN timeout crashed ``communicate``
after spawn leaving the child unkilled, list space/bot ids
became repr workspaces and registry owners, and garbage env
values rode into ``Popen``.  Write faces refuse (None / caller
raises); read faces clean garbage to empty/unknown and never
match a real space, process or approval.
"""
from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Dict, List, Optional

from .session_value import session_id_or_none, session_timeout_or_none
from src.common.policy_value import bytes_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_default
true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_ARGV_ITEMS = 256
MAX_ARGV_ITEM_CHARS = 32768
MAX_ARGV_TOTAL_CHARS = 131072
MAX_ENV_ENTRIES = 512
MAX_ENV_VALUE_CHARS = 262144
MAX_PASSTHROUGH_NAMES = 256
ENV_NAME_MAX_CHARS = 128

_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
RISKS = ("safe", "dangerous", "sensitive", "hardline")
APPROVAL_TIERS = ("ask_first", "run_all", "never_ask", "purchase_always")




def _shadow_text(text: str) -> bool:
    # PUA/unassigned/enclosing/leading-mark shadow delegates to
    # the org authority (terminal-check-e); empty is not shadow.
    if not text:
        return False
    from .org_value import _shadow_text as judged

    return judged(text)


def _split_secret(text: str) -> bool:
    # Separator-split secret delegates to the org authority,
    # judged whole and per token (a benign prefix word glued
    # by compaction hid the secret shape).
    from .org_value import _split_secret as judged

    return judged(text) or any(
        judged(token) for token in text.split())


def terminal_id_or_none(value: Any) -> Optional[str]:
    judged = session_id_or_none(value)
    if judged is None:
        return None
    # Namespace/reserved spellings (agent:alice, human/alice,
    # agent.alice) posed as a second bot/space/session identity
    # beside the bare one (terminal-check-e); judgement
    # delegates to the principal authority, no second table.
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity)

    # Edge/encoded shapes (alice: / alice- / alice..bob / a::b /
    # &#97;lice / conin$) posed beside the bare identity
    # (terminal-check-f); judgement delegates to the principal
    # authority, llama3:8b / cafe / term_abc keep.
    if reserved_principal_identity(judged) \
            or identity_edge_refused(judged) \
            or identity_shape_refused(judged):
        return None
    return judged


def optional_terminal_id(value: Any) -> Optional[str]:
    """Optional bot/session id: blank reads ``""``, garbage None."""
    if value is None or (type(value) is str and value == ""):
        return ""
    return terminal_id_or_none(value)


def argv_or_none(value: Any) -> Optional[List[str]]:
    """Bounded argv list of plain strings, or None.

    A bare string is refused, never split into characters (or
    shell-split: execution is argv-only by design).
    """
    # Exact containers/items only: evil subclass hooks crashed
    # judgement (terminal-check-e).
    if type(value) not in (list, tuple):
        return None
    if not value or len(value) > MAX_ARGV_ITEMS:
        return None
    argv: List[str] = []
    total = 0
    for item in value:
        if type(item) is not str or "\x00" in item \
                or len(item) > MAX_ARGV_ITEM_CHARS:
            return None
        try:
            item.encode("utf-8")
        except UnicodeEncodeError:
            return None
        total += len(item)
        if total > MAX_ARGV_TOTAL_CHARS:
            return None
        argv.append(item)
    if not argv[0].strip():
        return None
    return argv


def terminal_timeout_or_none(value: Any, *, default: float,
                             low: float, high: float) -> Optional[float]:
    return session_timeout_or_none(value, default=default, low=low, high=high)


def config_timeout_or_none(value: Any) -> Optional[float]:
    """Configured ceiling: strict finite, clamped [1, 3600]."""
    if type(value) not in (int, float):
        return None
    # Giant ints crashed float() conversion (terminal-check-f):
    # bound before converting, never crash judgement.
    if type(value) is int and not -10 ** 18 <= value <= 10 ** 18:
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        return None
    return min(max(number, 1.0), 3600.0)


def config_output_bytes_or_none(value: Any) -> Optional[int]:
    if type(value) is not int or value <= 0:
        return None
    return min(value, 16 * 1024 * 1024)


def env_name_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    name = value.strip()
    if not name or len(name) > ENV_NAME_MAX_CHARS \
            or not _ENV_NAME_RE.match(name):
        return None
    return name


def env_value_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or "\x00" in value \
            or len(value) > MAX_ENV_VALUE_CHARS:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def env_map_clean(value: Any) -> Dict[str, str]:
    """Read-face env cleaning: garbage entries dropped, never repr.

    Shadow-duplicate names (``" PATH "``, case variants -- env
    names are case-insensitive on Windows) never overwrite the
    first spelling (terminal-check-e).
    """
    if type(value) is not dict:
        return {}
    env: Dict[str, str] = {}
    seen = set()
    # A garbage prefix hid judged entries behind the cap and the
    # full items list materialised unbounded (terminal-check-f):
    # bounded scan, collect judged entries to the cap.
    scanned = 0
    for raw_name, raw_value in value.items():
        scanned += 1
        if scanned > 100_000 or len(env) >= MAX_ENV_ENTRIES:
            break
        name = env_name_or_none(raw_name)
        judged = env_value_or_none(raw_value)
        if name is not None and judged is not None \
                and name.casefold() not in seen:
            seen.add(name.casefold())
            env[name] = judged
    return env


def env_map_or_none(value: Any) -> Optional[Dict[str, str]]:
    """Write-face env (vault injection): any garbage refuses."""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_ENV_ENTRIES:
        return None
    env: Dict[str, str] = {}
    seen = set()
    for raw_name, raw_value in value.items():
        name = env_name_or_none(raw_name)
        judged = env_value_or_none(raw_value)
        if name is None or judged is None \
                or name.casefold() in seen:
            return None
        seen.add(name.casefold())
        env[name] = judged
    return env


output_bytes_or_none = bytes_or_none


def pid_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 1, 2 ** 31 - 1, None)


def grace_seconds(value: Any, default: float = 2.0) -> float:
    """Termination grace: strict finite clamped [0.1, 30]."""
    judged = session_timeout_or_none(value, default=default,
                                     low=0.1, high=30.0)
    if judged is not None:
        return judged
    if type(default) in (int, float):
        fallback = session_timeout_or_none(
            default, default=2.0, low=0.1, high=30.0)
        if fallback is not None:
            return fallback
    return 2.0


def risk_or_unknown(value: Any) -> str:
    # exact str only: an evil subclass strip()/lower() hook must never
    # downgrade hardline/sensitive to safe (risk-check-b).
    if type(value) is not str:
        return "unknown"
    # Only OWS padding is presentation; shadow-whitespace padded
    # "safe" read safe instead of unknown-asks (terminal-check-f).
    risk = value.strip(" \t").lower()
    return risk if risk in RISKS else "unknown"


def assessment_text(value: Any, limit: int = 500) -> str:
    """Judged assessment presentation text, or "".

    Exact str only; control/bidi/surrogate shadow text and
    secret-shaped text never ride a tampered assessment row
    (risk-check-c). Secret shape delegates to session_value.
    """
    if type(value) is not str or type(limit) is not int \
            or not 1 <= limit <= 100_000:
        return ""
    for ch in value:
        code = ord(ch)
        if code < 32 or 127 <= code <= 159 or ch in _BIDI_CONTROLS:
            return ""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    # PUA/unassigned/leading-mark shadow and separator-split
    # secret rode assessment text (terminal-check-e).
    if _shadow_text(value) or _split_secret(value):
        return ""
    return value[:limit]


def tier_or_default(value: Any) -> str:
    # Shadow-whitespace padded never_ask read as the tier instead
    # of the ask_first default (terminal-check-f).
    if type(value) is str \
            and value.strip(" \t").lower() in APPROVAL_TIERS:
        return value.strip(" \t").lower()
    return "ask_first"


def command_text_or_none(value: Any, max_chars: int = 100_000) -> Optional[str]:
    if type(max_chars) is not int or not 1 <= max_chars <= 1_000_000:
        return None
    if type(value) is not str or len(value) > max_chars \
            or "\x00" in value:
        return None
    # Bidi/DEL/C1/PUA shadow only disguises what detection and
    # the approver read (terminal-check-e); tab/newline keep.
    for ch in value:
        code = ord(ch)
        if 127 <= code <= 159 or ch in _BIDI_CONTROLS \
                or unicodedata.category(ch) in ("Co", "Cn", "Me", "Zl", "Zp"):
            return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:  # lone surrogates can never reach a shell
        return None
    return value


def path_or_none(value: Any) -> Optional[Path]:
    """Workspace/root path: exact str/Path only, never a repr."""
    if type(value) in (Path, PosixPath, WindowsPath):
        text = str(value)
    elif type(value) is str:
        text = value.strip()
    else:
        return None
    if not text or len(text) > 4096 or "\x00" in text \
            or _shadow_text(text) \
            or any(ord(ch) < 32 or 127 <= ord(ch) <= 159
                   or ch in _BIDI_CONTROLS for ch in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return Path(text).expanduser()


_ENCODED_TRAVERSAL = re.compile(r"%(?:2e|2f|5c|00)", re.IGNORECASE)


def relative_path_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    rel = value.strip()
    if value != rel or not rel or rel == "." \
            or len(rel) > 1024 or "\x00" in rel:
        return None
    # Backslash traversal, percent-encoded traversal, Windows
    # alias/ADS segments and shadow glyphs rode credential
    # relative paths (terminal-check-e); judgement of reserved
    # stems delegates to the path authority.
    if "\\" in rel or _ENCODED_TRAVERSAL.search(rel) \
            or _shadow_text(rel):
        return None
    from .path_value import _RESERVED_STEMS

    parts = Path(rel).parts
    if Path(rel).is_absolute() or ".." in parts or not parts:
        return None
    for part in parts:
        if part == ".." or ":" in part \
                or part != part.strip() or part.endswith(".") \
                or re.split(r"[.:]", part, maxsplit=1)[0].upper() \
                in _RESERVED_STEMS:
            return None
    return rel


# -- terminal-check-c: gateway/service residual presentation shapes --
# Fake/tampered terminal shapes rode verbatim through the gateway
# (connected="false", history api_key, unbounded reason), a
# surrogate command crashed the approval hash, and a missing
# approval expiry executed.  Presentation faces below keep only
# judged fields; garbage reads disconnected/unknown, never fake
# active/executed, and secret/container fields never ride.
_BIDI_CONTROLS = frozenset(
    chr(c) for c in list(range(0x202A, 0x202F))
    + list(range(0x2066, 0x206A)))
MAX_HISTORY_PRESENTATION = 50
MAX_SESSION_PRESENTATION = 64
MAX_REASON_CHARS = 500


def terminal_command_or_none(value: Any,
                             max_chars: int = 2000) -> Optional[str]:
    """Exact bounded command text, or None.

    Surrogates can never reach a shell (they crashed the approval
    hash with UnicodeEncodeError), DEL/C1/bidi-override controls
    only disguise what the approver reads.
    """
    if type(max_chars) is not int or not 1 <= max_chars <= 100_000:
        return None
    if type(value) is not str:
        return None
    command = value.strip()
    if not command or len(command) > max_chars \
            or _shadow_text(command):
        return None
    for ch in command:
        code = ord(ch)
        if code < 32 or 127 <= code <= 159 or ch in _BIDI_CONTROLS:
            return None
    try:
        command.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return command


def _bounded_text(value: Any, limit: int) -> str:
    # Presentation text: secret/split-secret/shadow/control
    # never rides reason/message/flag_env (terminal-check-e).
    if type(value) is not str or type(limit) is not int:
        return ""
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159
           or ch in _BIDI_CONTROLS for ch in value) \
            or _shadow_text(value) or _split_secret(value):
        return ""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    return value[:limit]


def _finite_number(value: Any, *, low: float, high: float) -> Optional[float]:
    if type(low) not in (int, float) or type(high) not in (int, float) \
            or (type(low) is float and not math.isfinite(low)) \
            or (type(high) is float and not math.isfinite(high)):
        return None
    if type(value) not in (int, float):
        return None
    # Giant ints crashed float() in presentation/approval
    # judgement (terminal-check-f): bound before converting.
    if type(value) is int and not -10 ** 18 <= value <= 10 ** 18:
        return None
    number = float(value)
    if not math.isfinite(number) or not low <= number <= high:
        return None
    return number + 0.0 if number == 0 else number


def terminal_history_entry_presentation(value: Any) -> Optional[Dict[str, Any]]:
    """One judged history entry, or None for a garbage row."""
    if type(value) is not dict:
        return None
    from .exit_value import terminal_result_or_invalid
    from .session_value import secret_names_or_none

    result = terminal_result_or_invalid(value)
    command = terminal_command_or_none(value.get("command"))
    if command and _split_secret(command):
        command = None
    raw_argv = argv_or_none(value.get("argv"))
    argv = None if raw_argv is None else [
        "[redacted]" if _split_secret(item) else item
        for item in raw_argv]
    names = secret_names_or_none(value.get("secret_names"))
    timeout = _finite_number(value.get("timeout_seconds"),
                             low=0.0, high=3600.0)
    ts = _finite_number(value.get("ts"), low=0.0, high=4102444800.0)
    return {
        **result,
        "command": command or "",
        "argv": argv or [],
        "approval_id": terminal_id_or_none(
            value.get("approval_id")) or "",
        "space_id": terminal_id_or_none(value.get("space_id")) or "",
        "risk": risk_or_unknown(value.get("risk")),
        "secret_names": names or [],
        "timeout_seconds": timeout if timeout is not None else 0,
        "ts": ts if ts is not None else 0,
    }


def terminal_session_presentation(value: Any) -> Dict[str, Any]:
    """Judged session shape; garbage reads unknown, never active."""
    if type(value) is not dict:
        value = {}
    status = value.get("status")
    pending = value.get("pending_approval_ids")
    judged_pending: List[str] = []
    if type(pending) in (list, tuple):
        # Bounded scan without materialising a tampered huge list
        # (terminal-check-f); garbage prefix cannot hide judged ids.
        scanned = 0
        for item in pending:
            scanned += 1
            if scanned > 100_000 \
                    or len(judged_pending) >= MAX_SESSION_PRESENTATION:
                break
            judged = terminal_id_or_none(item)
            if judged and judged not in judged_pending:
                judged_pending.append(judged)
    history = value.get("history")
    judged_history: List[Dict[str, Any]] = []
    if type(history) in (list, tuple):
        # Tail window by index, never a full copy of a tampered
        # huge history (terminal-check-f).
        for item in history[-MAX_HISTORY_PRESENTATION:]:
            entry = terminal_history_entry_presentation(item)
            if entry is not None:
                judged_history.append(entry)
    created = _finite_number(value.get("created_at"),
                             low=0.0, high=4102444800.0)
    return {
        "session_id": terminal_id_or_none(value.get("session_id")) or "",
        "bot_key": terminal_id_or_none(value.get("bot_key")) or "",
        "space_id": terminal_id_or_none(value.get("space_id")) or "",
        "status": status if type(status) is str
        and status in ("active", "closed") else "unknown",
        "created_at": created if created is not None else 0,
        "pending_approval_ids": sorted(judged_pending),
        "history": judged_history,
    }


def terminal_state_presentation(value: Any) -> Dict[str, Any]:
    """Judged terminal state; only literal True reads connected."""
    if type(value) is not dict:
        value = {}
    connected = true_flag(value.get("connected")) \
        and true_flag(value.get("enabled"))
    sessions = value.get("sessions")
    judged_sessions: List[Dict[str, Any]] = []
    if type(sessions) in (list, tuple):
        scanned = 0
        for item in sessions:
            scanned += 1
            if scanned > 100_000 \
                    or len(judged_sessions) >= MAX_SESSION_PRESENTATION:
                break
            if type(item) is dict:
                judged_sessions.append(
                    terminal_session_presentation(item))
    return {
        "connected": connected,
        "enabled": connected,
        "approval_required": True,
        "flag_env": _bounded_text(value.get("flag_env"), 128),
        "backend": "local",
        "space_required": True,
        "sessions": judged_sessions,
        "reason": "" if connected else _bounded_text(
            value.get("reason"), MAX_REASON_CHARS),
    }


def terminal_command_result_presentation(value: Any) -> Dict[str, Any]:
    """Judged run_command result; garbage never reads executed."""
    if type(value) is not dict:
        value = {}
    status = value.get("status")
    if type(status) is not str \
            or status not in ("pending_approval", "executed"):
        status = "unknown"
    entry = terminal_history_entry_presentation(value) or {}
    timeout = _finite_number(value.get("timeout_seconds"),
                             low=0.0, high=3600.0)
    out: Dict[str, Any] = {
        "status": status,
        "session_id": terminal_id_or_none(value.get("session_id")) or "",
        "space_id": terminal_id_or_none(value.get("space_id")) or "",
        "risk": risk_or_unknown(value.get("risk")),
        "command": entry.get("command") or "",
        "timeout_seconds": timeout if timeout is not None else 0,
    }
    approval_id = terminal_id_or_none(value.get("approval_id"))
    if approval_id:
        out["approval_id"] = approval_id
    if status == "pending_approval":
        out["requires_approval"] = True
        out["tier_requires_approval"] = true_flag(
            value.get("tier_requires_approval"))
        out["message"] = _bounded_text(value.get("message"),
                                       MAX_REASON_CHARS)
    if status == "executed":
        for key in ("exit_code", "timed_out", "stdout", "stderr",
                    "duration_ms", "argv", "secret_names", "ts"):
            if key in entry:
                out[key] = entry[key]
    return out


def terminal_approval_judged(value: Any, *, kind: str,
                             session_id: str, space_id: str,
                             now: float) -> bool:
    """Exact approval shape: kind/ref/space/status/expiry judged.

    A tampered row with a missing/garbage expiry previously read
    as never-expiring and executed; expiry must be a finite
    epoch in the future (bounded, never a string/bool/inf).
    """
    if type(value) is not dict or type(kind) is not str \
            or type(session_id) is not str \
            or type(space_id) is not str \
            or type(now) not in (int, float) \
            or (type(now) is int and not -10 ** 18 <= now <= 10 ** 18) \
            or not math.isfinite(float(now)):
        return False
    # Exact types before equality: evil __eq__ hooks posed /
    # crashed (terminal-check-e).
    if type(value.get("kind")) is not str \
            or value.get("kind") != kind:
        return False
    if type(value.get("ref_id")) is not str \
            or value.get("ref_id") != session_id:
        return False
    approval_space = value.get("space_id")
    if approval_space is not None and not (
            type(approval_space) is str and approval_space == ""):
        if type(approval_space) is not str \
                or approval_space != space_id:
            return False
    if type(value.get("status")) is not str \
            or value.get("status") != "approved":
        return False
    expiry = _finite_number(value.get("expires_at"), low=0.0,
                            high=4102444800.0)
    return expiry is not None and expiry > now
