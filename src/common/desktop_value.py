"""Desktop verdict/input shape judgement sole authority
(desktop-check-b 2026-12-27).

Residual desktop surfaces took tampered shapes straight
through: the window-icon / stop-log / no-window-flags
adapters consumed TS verdicts unjudged (index -1 wrapped to
the last icon candidate, 999 crashed, a fake ``uri`` verdict
minted ``data:image/png;base64,None``, a fake apply ``true``
reported icon success, container graceful crashed the stop
line, append ``true`` on OSError faked a written log, and
``probe_flag`` on POSIX / a container CREATE_NO_WINDOW rode
out as creationflags); stop-log inputs rode raw (container
source repr with secrets into the log, newline source forged
log lines, ``graceful="false"`` read True, bool/negative/
float pid, inf/nan ``at`` crashed); and the diagnostics-dir
env override rode raw (newline/control/relative/unbounded).
Judgement here only accepts the exact verdict the TS core
would emit for the staged facts, exact input shapes, and a
bounded absolute env dir; garbage fails closed, nothing
echoes. Probe/shortcut/icon/tray/stop judged surfaces and
the TS cores are not redone.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Optional

_SOURCE_RE = re.compile(r"[A-Za-z0-9_.\-]{1,64}")
_PID_MAX = 999_999_999
_AT_MAX = 4_102_444_800.0  # 2100-01-01 UTC
_FLAG_MAX = 0xFFFF_FFFF
_DIR_MAX = 1024


def _exact_verdict(verdict: Any, expected: Optional[dict]) -> Optional[dict]:
    if expected is None or type(verdict) is not dict:
        return None
    if set(verdict) != set(expected):
        return None
    for key, want in expected.items():
        got = verdict[key]
        if type(got) is not type(want) or got != want:
            return None
    return dict(expected)


def _stage(facts: Any) -> Optional[str]:
    if type(facts) is not dict:
        return None
    stage = facts.get("error_stage")
    if type(stage) is str and stage:
        return stage
    return None


def window_icon_verdict_or_none(
    verdict: Any, op: str, facts: Any, *, has_exc: bool,
) -> Optional[dict]:
    """Exact TS window-icon verdict for the staged facts."""
    if type(facts) is not dict:
        return None
    stage = _stage(facts)
    if stage is not None:
        expected = {"action": "raise_probe", "stage": stage} \
            if has_exc else None
        return _exact_verdict(verdict, expected)
    if op in ("icon", "png"):
        hits = facts.get("hits")
        if type(hits) is not list or any(type(h) is not bool for h in hits):
            return None
        index = next((i for i, h in enumerate(hits) if h), -1)
        expected = {"action": "path", "index": index} if index >= 0 \
            else {"action": "none"}
    elif op == "data_uri":
        if facts.get("present") is not True:
            expected = {"action": "empty"}
        elif facts.get("outcome") == "oserror":
            expected = {"action": "warn_empty"} if has_exc else None
        elif facts.get("outcome") == "ok":
            expected = {"action": "uri"}
        else:
            expected = None
    elif op == "apply":
        if (facts.get("icon_present") is True
                and facts.get("icon_outcome") == "ok") or (
                facts.get("png_present") is True
                and facts.get("png_outcome") == "ok"):
            expected = {"action": "true"}
        elif facts.get("png_present") is True \
                and facts.get("png_outcome") == "exception":
            expected = {"action": "warn_false"} if has_exc else None
        else:
            expected = {"action": "false"}
    else:
        return None
    return _exact_verdict(verdict, expected)


def stop_log_verdict_or_none(
    verdict: Any, op: str, facts: Any, *, has_exc: bool,
) -> Optional[dict]:
    """Exact TS stop-log verdict for the staged facts."""
    if type(facts) is not dict:
        return None
    stage = _stage(facts)
    if stage is not None:
        expected = {"action": "raise_probe", "stage": stage} \
            if has_exc else None
        return _exact_verdict(verdict, expected)
    if op == "describe":
        def label(state: Any) -> str:
            return "True" if state == "true" else \
                "False" if state == "false" else "unknown"

        expected = {
            "action": "line",
            "source": "value" if facts.get("source_present") is True
            else "unknown",
            "pid": "value" if facts.get("pid_present") is True
            else "unknown",
            "graceful": label(facts.get("graceful_state")),
            "forced": label(facts.get("forced_state")),
        }
    elif op == "append":
        if facts.get("outcome") == "oserror":
            expected = {"action": "false"}
        elif facts.get("outcome") == "ok":
            expected = {"action": "true"}
        else:
            expected = None
    else:
        return None
    return _exact_verdict(verdict, expected)


def platform_verdict_or_none(
    verdict: Any, op: str, facts: Any, *, has_exc: bool,
) -> Optional[dict]:
    """Exact TS no-window-flags verdict for the staged facts."""
    if type(facts) is not dict:
        return None
    if op == "platform":
        if facts.get("outcome") == "error":
            stage = _stage(facts)
            expected = {"action": "raise_probe", "stage": stage} \
                if stage is not None and has_exc else None
        elif facts.get("is_nt") is True:
            expected = {"action": "probe_flag"}
        elif facts.get("is_nt") is False:
            expected = {"action": "return_zero"}
        else:
            expected = None
    elif op == "flag":
        if facts.get("outcome") == "flag":
            expected = {"action": "return_flag"}
        elif facts.get("outcome") == "error":
            stage = _stage(facts)
            expected = {"action": "raise_probe", "stage": stage} \
                if stage is not None and has_exc else None
        else:
            expected = None
    else:
        return None
    return _exact_verdict(verdict, expected)


def judged_creation_flag(value: Any) -> Optional[int]:
    """Exact bounded creationflags int; garbage reads None."""
    if type(value) is int and 0 <= value <= _FLAG_MAX:
        return value
    return None


def judged_stop_source(value: Any) -> Optional[str]:
    """Single-token bounded stop source; garbage reads None."""
    if type(value) is str and _SOURCE_RE.fullmatch(value):
        return value
    return None


def judged_caller_pid(value: Any) -> Optional[int]:
    """Exact pid (legacy digit string kept); garbage None."""
    if type(value) is int and 1 <= value <= _PID_MAX:
        return value
    if type(value) is str and value.isascii() and value.isdigit() \
            and len(value) <= 9:
        pid = int(value)
        if 1 <= pid <= _PID_MAX:
            return pid
    return None


def judged_stop_flag_state(value: Any) -> str:
    """Tri-state flag: exact bool / legacy int 0-1 only."""
    if value is None:
        return "none"
    if value is True or (type(value) is int and value == 1):
        return "true"
    if value is False or (type(value) is int and value == 0):
        return "false"
    return "none"


def judged_stop_at(value: Any) -> Optional[float]:
    """Exact finite bounded epoch; garbage reads None."""
    if type(value) in (int, float) and math.isfinite(value) \
            and 0 <= value <= _AT_MAX:
        return float(value)
    return None


def judged_env_dir(value: Any) -> Optional[Path]:
    """Bounded absolute env dir (``~`` expanded); garbage None."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > _DIR_MAX:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    path = Path(text).expanduser()
    if not path.is_absolute():
        return None
    return path
