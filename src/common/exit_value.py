"""Exit judgement sole authority (exit-check 2026-12-27).

Residual exit surfaces took tampered/stored shapes straight into
exit verdicts: gateway failure classification crashed on a text or
container exit code, read ``True``/``1.0`` as interpreter failure,
and echoed container root/missing-file reprs into the error page;
a terminal runner result's garbage exit code / ``timed_out`` /
output containers rode into session history; a jcode garbage rc
rode into the result dict; a tampered desktop ``returncode``
proved "stopped". Garbage now fails closed: it never proves an
exit, never fakes a category, never echoes. Exit-code judgement
delegates to ``broker_value`` (the existing authority).
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import math
from typing import Any, Optional

from .broker_value import exit_code_or_none

__all__ = [
    "exit_path_or_none",
    "exit_text_or_empty",
    "judged_exit_code",
    "summary_text",
    "terminal_result_or_invalid",
]


def judged_exit_code(value: Any) -> Optional[int]:
    """True process exit code only; garbage reads None (unknown)."""
    return exit_code_or_none(value)


def exit_text_or_empty(value: Any, *, limit: int = 100_000) -> str:
    """Bounded true text only; containers never ride as repr."""
    if type(limit) is not int:
        return ""
    if not isinstance(value, str):
        return ""
    return value[:limit]


def summary_text(value: Any, fallback: str, *, limit: int = 2000) -> str:
    text = exit_text_or_empty(value, limit=limit).strip()
    return text or fallback


def exit_path_or_none(value: Any) -> Optional[str]:
    """True str/Path path text only; garbage reads None, no repr."""
    if (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        return str(value)[:4096]
    if type(value) is str and value.strip():
        return value[:4096]
    return None


def _output_or_empty(value: Any) -> dict:
    if not isinstance(value, dict):
        return {"text": "", "truncated": False, "bytes": 0}
    text = exit_text_or_empty(value.get("text"))
    size = value.get("bytes")
    if type(size) is not int or size < 0:
        size = len(text.encode("utf-8", errors="ignore"))
    return {"text": text,
            "truncated": value.get("truncated") is True,
            "bytes": min(size, 100_000_000)}


def terminal_result_or_invalid(result: Any) -> dict:
    """Terminal runner result history may keep; garbage judged.

    Only the fixed result fields survive: judged exit code, true
    ``timed_out`` only, output dicts cleaned, finite duration.
    Identity/secret/container fields never ride into history.
    """
    if not type(result) is dict:
        return {"exit_code": None, "timed_out": False,
                "stdout": _output_or_empty(None),
                "stderr": {"text": "runner result invalid",
                           "truncated": False, "bytes": 0},
                "duration_ms": 0}
    duration = result.get("duration_ms")
    if type(duration) not in (int, float) \
            or not math.isfinite(duration) or duration < 0:
        duration = 0
    return {"exit_code": judged_exit_code(result.get("exit_code")),
            "timed_out": result.get("timed_out") is True,
            "stdout": _output_or_empty(result.get("stdout")),
            "stderr": _output_or_empty(result.get("stderr")),
            "duration_ms": int(min(duration, 86_400_000))}
