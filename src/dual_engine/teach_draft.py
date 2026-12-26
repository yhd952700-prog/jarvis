"""Python calling contract for the dual-engine
teach draft core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Teach draft judgement (recording noise filter --
  mouse_move interval/distance merging and adjacent
  wait merging with stats; event summarisation into
  draft steps -- typing runs merged into one
  manual-input step, pure moves form no step, per-kind
  step formation, risky key judgement, empty /
  too-many-steps gates; draft risk selection order)
  lives ONLY in the TypeScript core
  ``sidecar/src/teach-draft.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/tasks/teach.py`` filter_events /
  summarize_events / draft_risks was deleted when this
  contract landed; those functions are now thin
  adapters that extract typed facts (kind categories,
  numeric conversion outcomes, presence booleans,
  risky-key and title containment outcomes) and refill
  event objects and wording locally by verdict code.
  Event bodies, typed text, urls, labels, keys and
  step titles never cross IPC; redaction stays Python
  and runs before extraction. Deleted-code errors
  surface at their deleted positions via replay
  descriptors re-raised locally for the exact message.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  draft is fabricated.

Space: draft judgement is over already-read facts, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``teach_draft_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``teach.draft``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import contextlib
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

METHODS = frozenset({"filter", "summarize", "risks"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "teach-draft.ts"
)


class TeachDraftContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class TeachDraftRefusalError(TeachDraftContractError):
    """The TS teach draft core refused; ``reason``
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
        raise TeachDraftContractError(
            f"unknown teach draft method: {method}")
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
        error.get("message") or "teach draft core refused")
    reason = error.get("reason")
    if name == "TeachDraftCoreError" \
            and isinstance(reason, str) and reason:
        raise TeachDraftRefusalError(reason, message)
    raise TeachDraftContractError(f"{name}: {message}")


class TeachDraftClient:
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
                f"teach draft sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``teach.draft`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "teach draft op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "teach.draft",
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
                    "TeachDraftCoreError":
                return {"ok": False, "error": {
                    "name": "TeachDraftCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "teach draft sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: TeachDraftClient | None = None


def default_client() -> TeachDraftClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = TeachDraftClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_TEACH_DRAFT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> TeachDraftClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return TeachDraftClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: TeachDraftClient | None = None


def resident_test_client() -> TeachDraftClient:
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
        f'import {{ dispatchTeachDraft }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchTeachDraft(req);"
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
                    "teach draft resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "teach draft resident test driver closed")
            return json.loads(line)

    _resident_client = TeachDraftClient(transport)
    return _resident_client


def _float_outcome(value: Any) -> dict[str, Any]:
    """float() conversion outcome exactly as the deleted
    comparisons saw it; the raw value (possibly text)
    never crosses IPC, only the numeric result or the
    failure class. Replay descriptors re-raise locally
    for the exact deleted message."""
    try:
        result = float(value)
    except ValueError:
        return {"state": "error", "text": "", "error": "value",
                "type_name": type(value).__name__}
    except TypeError:
        return {"state": "error", "text": "", "error": "type",
                "type_name": type(value).__name__}
    except OverflowError:
        return {"state": "error", "text": "", "error": "overflow",
                "type_name": type(value).__name__}
    return {"state": "value", "text": repr(result), "error": "",
            "type_name": type(value).__name__}


def _int_outcome(value: Any) -> dict[str, Any]:
    """int() conversion outcome; value travels as text
    so big ints survive IPC exactly."""
    try:
        result = int(value)
    except ValueError:
        return {"state": "error", "text": "", "error": "value",
                "type_name": type(value).__name__}
    except TypeError:
        return {"state": "error", "text": "", "error": "type",
                "type_name": type(value).__name__}
    except OverflowError:
        return {"state": "error", "text": "", "error": "overflow",
                "type_name": type(value).__name__}
    return {"state": "value", "text": str(result), "error": "",
            "type_name": type(value).__name__}


def _kind_fact(event: Any) -> dict[str, Any]:
    if not isinstance(event, dict):
        return {"is_dict": False, "kind_state": "absent",
                "kind": "", "kind_type": type(event).__name__}
    if "kind" not in event:
        return {"is_dict": True, "kind_state": "absent",
                "kind": "", "kind_type": "NoneType"}
    kind = event["kind"]
    return {"is_dict": True, "kind_state": "present",
            "kind": kind if isinstance(kind, str) else "",
            "kind_type": type(kind).__name__}


def _params_state(event: Any) -> tuple[str, str]:
    if not isinstance(event, dict) or "params" not in event:
        return "absent", "NoneType"
    params = event["params"]
    if isinstance(params, dict):
        return "dict", "dict"
    return "other", type(params).__name__


def _filter_fact(event: Any) -> dict[str, Any]:
    fact = _kind_fact(event)
    state, type_name = _params_state(event)
    fact["params_state"] = state
    fact["params_type"] = type_name
    if isinstance(event, dict) and "ts" in event:
        fact["ts"] = _float_outcome(event["ts"])
    else:
        fact["ts"] = {"state": "error", "text": "", "error": "key",
                      "type_name": "NoneType"}
    params = event.get("params") if isinstance(event, dict) else None
    if isinstance(params, dict):
        fact["x"] = _float_outcome(params.get("x", 0))
        fact["y"] = _float_outcome(params.get("y", 0))
        fact["seconds"] = _float_outcome(params.get("seconds") or 0)
    else:
        absent = {"state": "error", "text": "", "error": "params",
                  "type_name": type_name}
        fact["x"] = fact["y"] = fact["seconds"] = absent
    return fact


def _summarize_fact(event: Any) -> dict[str, Any]:
    fact = _kind_fact(event)
    state, type_name = _params_state(event)
    fact["params_state"] = state
    fact["params_type"] = type_name
    seq_raw = event.get("_seq", 0) if isinstance(event, dict) else 0
    fact["seq"] = _int_outcome(seq_raw)
    params = event.get("params") if isinstance(event, dict) else None
    fact["url_present"] = False
    fact["target_present"] = False
    fact["key_present"] = False
    fact["key_risky"] = False
    fact["marker_state"] = "other"
    fact["marker_length"] = {"state": "value", "text": "0",
                             "error": "", "type_name": "int"}
    if isinstance(params, dict):
        fact["url_present"] = bool(str(params.get("url") or ""))
        fact["target_present"] = bool(
            str(params.get("label") or params.get("selector") or ""))
        key = str(params.get("key") or "")
        fact["key_present"] = bool(key)
        fact["key_risky"] = key.lower() in ("enter", "delete", "backspace")
        marker = params.get("text", params.get("value"))
        if (isinstance(marker, dict)
                and marker.get("redacted") is True
                and isinstance(marker.get("sha256"), str)
                and isinstance(marker.get("length"), int)):
            fact["marker_state"] = "redaction"
            fact["marker_length"] = _int_outcome(marker.get("length") or 0)
        elif isinstance(marker, str):
            fact["marker_state"] = "str"
            fact["marker_length"] = {
                "state": "value", "text": str(len(marker)),
                "error": "", "type_name": "int"}
    elif state == "other":
        fact["marker_state"] = "params_other"
    return fact


def _risks_fact(step: Any) -> dict[str, Any]:
    if not isinstance(step, dict):
        return {"is_dict": False, "risk": "", "risk_type": type(step).__name__,
                "title_state": "other", "title_input": False,
                "title_nav": False, "title_hashable": False,
                "approval_truthy": False}
    risk = step.get("risk")
    title = step.get("title", "")
    if isinstance(title, str):
        title_state = "str"
        title_input = "输入" in title
        title_nav = "打开网页" in title
    elif isinstance(title, (list, tuple, dict)):
        title_state = type(title).__name__
        title_input = "输入" in title
        title_nav = "打开网页" in title
    else:
        title_state = "other"
        title_input = title_nav = False
    try:
        hash(title)
        hashable = True
    except TypeError:
        hashable = False
    return {"is_dict": True,
            "risk": risk if isinstance(risk, str) else "",
            "risk_type": type(risk).__name__,
            "title_state": title_state,
            "title_input": title_input,
            "title_nav": title_nav,
            "title_hashable": hashable,
            "approval_truthy": bool(step.get("approval_required"))}


def judge_filter(events: list[Any]) -> dict[str, Any]:
    """Noise-filter verdict from the TS core. Fail
    closed; no kept set is fabricated."""
    verdict = default_client().call("filter", GLOBAL_SPACE, {
        "events": [_filter_fact(event) for event in events],
    })
    return verdict


def judge_summarize(events: list[Any]) -> dict[str, Any]:
    """Draft-step verdict from the TS core over
    already-redacted events. Fail closed."""
    verdict = default_client().call("summarize", GLOBAL_SPACE, {
        "events": [_summarize_fact(event) for event in events],
    })
    return verdict


def judge_risks(steps: list[Any]) -> dict[str, Any]:
    """Draft-risk verdict codes from the TS core.
    Fail closed. Title set-iteration ranks are an
    extraction fact (the deleted code iterated a set);
    the containment judgement stays in the core."""
    facts = [_risks_fact(step) for step in steps]
    kinds: set = set()
    for step in steps:
        if isinstance(step, dict) and step.get("risk") in ("medium", "high"):
            # core replays the hash error in order
            with contextlib.suppress(TypeError):
                kinds.add(step.get("title", ""))
    rank = {title: i for i, title in enumerate(kinds)}
    for fact, step in zip(facts, steps, strict=True):
        title = step.get("title", "") if isinstance(step, dict) else None
        try:
            fact["title_rank"] = rank.get(title, -1)
        except TypeError:
            fact["title_rank"] = -1
    verdict = default_client().call("risks", GLOBAL_SPACE, {
        "steps": facts,
    })
    return verdict
