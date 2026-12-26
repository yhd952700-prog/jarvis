"""Python calling contract for the dual-engine scenario
defaults core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Scenario-defaults judgement (unit cost from known
  spend per completed task, lead days/sigma from cycle
  percentiles, defect rate from terminal tasks,
  volatility as daily-cost coefficient of variation;
  every field without a real basis is None, never a
  fabricated default) lives ONLY in the TypeScript core
  ``sidecar/src/scenario-defaults.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/common/metrics_registry.py`` scenario_defaults
  was deleted when this contract landed; that function
  is now a thin adapter that extracts aggregate facts
  (completion counts, cycle percentiles via the numpy
  percentile authority, spend buckets -- in the old
  order, so their errors precede the verdict) and calls
  ``judge_defaults`` below. Ledger rows stay Python
  single truth; only typed facts cross IPC -- counts
  and numeric bucket facts. Assumption text refills
  locally from the verdict; no task id, Space id, model
  name, date, user content or credential crosses.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  defaults are fabricated.

Space: ledger rows arrive already scope-filtered and
the metrics endpoint carries no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``scenario_defaults_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``metrics.scenario_defaults``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"defaults"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "scenario-defaults.ts"
)


class ScenarioDefaultsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ScenarioDefaultsRefusalError(ScenarioDefaultsContractError):
    """The TS scenario defaults core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise ScenarioDefaultsContractError(
            f"unknown scenario defaults method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(
        error.get("message") or "scenario defaults core refused")
    reason = error.get("reason")
    if name == "ScenarioDefaultsCoreError" \
            and isinstance(reason, str) and reason:
        raise ScenarioDefaultsRefusalError(reason, message)
    raise ScenarioDefaultsContractError(f"{name}: {message}")


class ScenarioDefaultsClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"scenario defaults sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.scenario_defaults`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "scenario defaults op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "metrics.scenario_defaults",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ScenarioDefaultsCoreError":
                return {"ok": False, "error": {
                    "name": "ScenarioDefaultsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "scenario defaults sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ScenarioDefaultsClient | None = None


def default_client() -> ScenarioDefaultsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ScenarioDefaultsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SCENARIO_DEFAULTS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ScenarioDefaultsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ScenarioDefaultsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ScenarioDefaultsClient | None = None


def resident_test_client() -> ScenarioDefaultsClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Production uses the supervised
    sidecar transport."""
    global _resident_client
    if _resident_client is not None:
        return _resident_client
    import atexit
    import json
    import subprocess
    import threading

    core_uri = default_ts_core_path().as_uri()
    driver = (
        'import { createInterface } from "node:readline";'
        f'import {{ dispatchScenarioDefaults }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchScenarioDefaults(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason } }) + '\\n');"
        "  }"
        "}"
    )
    node = os.environ.get("JARVIS_NODE_BIN") or "node"
    proc = subprocess.Popen(
        [node, "--input-type=module", "-e", driver],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    atexit.register(proc.terminate)
    lock = threading.Lock()

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        with lock:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "scenario defaults resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "scenario defaults resident test driver closed")
            return json.loads(line)

    _resident_client = ScenarioDefaultsClient(transport)
    return _resident_client


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "AttributeError": AttributeError,
    "ZeroDivisionError": ZeroDivisionError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


def _float_fact(value: Any) -> dict[str, Any]:
    """Fact capture: an aggregate numeric fact or None."""
    if value is None:
        return {"t": "none"}
    converted = float(value)
    if math.isfinite(converted):
        return {"t": "float", "v": converted}
    repr_text = "nan" if math.isnan(converted) else (
        "inf" if converted > 0 else "-inf")
    return {"t": "nonfinite", "repr": repr_text}


def _raise_verdict_error(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message")
            or f"scenario defaults failed: {error}")


def _decode(value: Any) -> float | None:
    return None if value is None else float(value)


def judge_defaults(
    completion: dict[str, Any],
    cycle: dict[str, Any],
    spend: dict[str, Any],
    events: Any,
) -> dict[str, Any]:
    """Scenario-defaults verdict from the TS core.
    Fail closed. Aggregate facts only; assumption text
    and basis refill locally from the verdict. ``events``
    itself never crosses IPC -- only its length, read
    after the verdict as the deleted Python read it at
    return construction."""
    total_known_part = spend["total"]["cost_known_part"]
    verdict = default_client().call(
        "defaults", GLOBAL_SPACE, {
            "completed": completion["completed"],
            "failed": completion["failed"],
            "cycle_sample": cycle["sample"],
            "cycle_p50": _float_fact(cycle["p50_hours"]),
            "cycle_p90": _float_fact(cycle["p90_hours"]),
            "total_known_part": _float_fact(total_known_part),
            "daily_cost_parts": [
                _float_fact(day["cost_known_part"])
                for day in spend["daily"]
            ],
        })
    _raise_verdict_error(verdict)
    raw = verdict["defaults"]
    defaults = {
        "quantity": _decode(raw["quantity"]),
        "fixed_cost": _decode(raw["fixed_cost"]),
        "unit_cost": _decode(raw["unit_cost"]),
        "lead_days": _decode(raw["lead_days"]),
        "lead_std_days": _decode(raw["lead_std_days"]),
        "defect_rate": _decode(raw["defect_rate"]),
        "volatility": _decode(raw["volatility"]),
    }
    completed = completion["completed"]
    failed = completion["failed"]
    total_known = total_known_part or 0.0
    assumptions: list[str] = []
    if verdict["unit_cost_basis"]:
        assumptions.append(
            f"unit_cost=已知总费用 {total_known} / 已完成任务 {completed}"
            "（未定价费用不计入，真实单价可能更高）")
    else:
        assumptions.append(
            "unit_cost 无真实依据（无已完成任务或无已知费用），须手填")
    if verdict["lead_basis"]:
        assumptions.append(
            f"lead_days=完成周期 p50（样本 {verdict['cycle_sample']}），"
            "lead_std_days=(p90-p50)/1.2816 正态近似")
    else:
        assumptions.append(
            f"lead_days 周期样本 {verdict['cycle_sample']} 个"
            "（须 ≥3），须手填")
    if verdict["defect_basis"]:
        assumptions.append(
            "defect_rate=failed/(completed+failed)="
            f"{failed}/{verdict['terminal']}"
            "（任务失败率近似次品/返工率，口径如实标注）")
    else:
        assumptions.append("defect_rate 无终态任务样本，须手填")
    if verdict["volatility_status"] == "derived":
        assumptions.append(
            f"volatility=日已知费用变异系数"
            f"（{verdict['daily_days']} 个有量日）")
    elif verdict["volatility_status"] == "zero_mean":
        assumptions.append(
            "volatility 日费用均值为 0，无依据须手填")
    else:
        assumptions.append(
            f"volatility 有量日 {verdict['daily_days']} 个"
            f"（须 ≥4），须手填")
    return {
        "defaults": defaults,
        "assumptions": assumptions,
        "basis": {"tasks": completion["total"],
                  "completed": completed,
                  "usage_rows": len(events),
                  "unpriced_rows": spend["total"]["unpriced_rows"]},
        "note": verdict["note"],
    }
