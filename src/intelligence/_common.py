"""Shared guards for intel thin slices: Space isolation, fail-closed."""
from __future__ import annotations

import math
from typing import Any


class IntelError(ValueError):
    """Invalid input; callers must not fall back to a fabricated result."""


def require_space(space_id: Any) -> str:
    if type(space_id) is not str or not space_id.strip():
        raise IntelError("space_id required")
    return space_id


def finite_number(value: Any, name: str) -> float:
    if type(value) not in (int, float):
        raise IntelError(f"{name} must be a number")
    out = float(value)
    if not math.isfinite(out):
        raise IntelError(f"{name} must be finite")
    return out


def nonneg_int(value: Any, name: str) -> int:
    if type(value) is not int or value < 0:
        raise IntelError(f"{name} must be a non-negative integer")
    return value


def same_space_items(space_id: str, items: Any, name: str) -> tuple[list[dict], int]:
    """Return (items belonging to space, dropped cross-space count).

    Items without a space_id are treated as caller-scoped to this Space;
    items explicitly tagged with another Space are dropped, never leaked.
    """
    if type(space_id) is not str:
        raise IntelError("space_id required")
    if type(items) is not list:
        raise IntelError(f"{name} must be a list")
    kept: list[dict] = []
    dropped = 0
    for item in items:
        if type(item) is not dict:
            raise IntelError(f"{name} entries must be objects")
        tag = item.get("space_id")
        if tag is not None and (type(tag) is not str or tag != space_id):
            dropped += 1
            continue
        kept.append(item)
    return kept, dropped


MISSING = object()


def probe_text_ok(probe: Any, value: Any, source: str) -> bool:
    """Probe ``isinstance(value, str) and value.strip()``."""
    if not isinstance(value, str):
        return False
    try:
        return bool(value.strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(source, exc)
        return False


def probe_finite(probe: Any, value: Any, name: str,
                 action: str) -> float | None:
    """Probe finite_number in legacy order."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        probe.refuse(action, f"{name} must be a number")
        return None
    try:
        out = float(value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("finite_probe", exc)
        return None
    if not math.isfinite(out):
        probe.refuse(action, f"{name} must be finite")
        return None
    return out


def probe_nonneg(probe: Any, value: Any, name: str,
                 action: str) -> int | None:
    """Probe nonneg_int; return the count capped
    for IPC (the TS core only compares it against
    small thresholds; the original is refilled
    locally)."""
    if isinstance(value, bool) or not isinstance(value, int):
        probe.refuse(
            action, f"{name} must be a non-negative integer")
        return None
    try:
        negative = bool(value < 0)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("nonneg_probe", exc)
        return None
    if negative:
        probe.refuse(
            action, f"{name} must be a non-negative integer")
        return None
    return value if value < 1000000 else 1000000


def probe_get(probe: Any, obj: Any, key: str,
              default: Any = MISSING) -> Any:
    try:
        if default is MISSING:
            return obj.get(key)
        return obj.get(key, default)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("get_probe", exc)
        return None


def probe_same_space(probe: Any, space: Any, items: Any,
                     name: str) -> tuple[list[Any], int]:
    """Probe same_space_items in legacy order."""
    if not isinstance(items, list):
        probe.refuse("refuse_items_list", f"{name} must be a list")
        return [], 0
    kept: list[Any] = []
    dropped = 0
    try:
        iterator = iter(items)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("item_probe", exc)
        return [], 0
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("item_probe", exc)
            break
        if not isinstance(item, dict):
            probe.refuse("refuse_items_entry",
                         f"{name} entries must be objects")
            break
        tag = probe_get(probe, item, "space_id")
        if probe.stopped:
            break
        if tag is not None:
            try:
                neq = bool(tag != space)
            except BaseException as exc:  # noqa: BLE001
                probe.error("item_probe", exc)
                break
            if neq:
                dropped += 1
                continue
        kept.append(item)
    return kept, dropped


def codepoints(value: str) -> list[int]:
    return [ord(ch) for ch in str.__str__(value)]


class IntelProbe:
    """Legacy-order probe state: facts for the TS core,
    captured errors and refusal messages rendered
    locally. Probing stops at the first potential
    refusal or probe error, exactly where legacy
    would have raised. The module's own ``_judge``
    (its TS judgement face) is injected; this class
    is the single scaffolding authority for the
    decision / evaluate-plan / recommend-intent
    slices (ci-other-cluster-a12)."""

    def __init__(self, method_kind: str, judge_fn: Any) -> None:
        self.facts: dict[str, Any] = {
            "phase": "body", "method_kind": method_kind,
            "stop": None, "error_source": None}
        self.errors: dict[str, BaseException] = {}
        self.refusals: dict[str, str] = {}
        self._judge_fn = judge_fn

    @property
    def stopped(self) -> bool:
        return self.facts["stop"] is not None

    def refuse(self, action: str, message: str) -> None:
        self.facts["stop"] = action
        self.refusals[action] = message

    def error(self, source: str, exc: BaseException) -> None:
        self.facts["stop"] = "error"
        self.facts["error_source"] = source
        self.errors[source] = exc

    def judge(self, method: str, envelope: str) -> dict[str, Any]:
        return self._judge_fn(method, envelope, self.facts,
                              self.errors, self.refusals)


def probe_space_gate(judge_fn: Any, global_space: str,
                     method: str, space_id: Any, *,
                     label: str, show_action: bool = True) -> str:
    """Probe require_space in legacy order; the TS
    core decides the refusal. An invalid claim
    travels under global_legacy."""
    errors: dict[str, BaseException] = {}
    if not isinstance(space_id, str):
        envelope, kind = global_space, "not_str"
    else:
        try:
            truthy = bool(space_id.strip())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            envelope, kind = global_space, "ok"
            errors["space_probe"] = exc
        else:
            if truthy:
                envelope, kind = str.__str__(space_id), "ok"
            else:
                envelope, kind = global_space, "blank"
    verdict = judge_fn(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "stop": "error" if errors else None,
         "error_source": "space_probe" if errors else None},
        errors, {"refuse_space": "space_id required"})
    if verdict.get("action") != "continue":
        detail = (f": {verdict.get('action')!r}"
                  if show_action else "")
        raise TypeError(
            f"intel {label} space verdict unexpected{detail}")
    return envelope
