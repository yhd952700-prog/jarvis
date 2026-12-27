"""Python calling contract for the dual-engine
memory sleep core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Near-duplicate clustering judgement (threshold
  type/range fail-closed, empty texts never
  participate, cosine at or above threshold unions,
  clusters of two or more ascending in first-seen
  group order) lives ONLY in the TypeScript core
  ``sidecar/src/memory-sleep.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/kernels/memory/sleep.py`` duplicate_clusters
  was deleted when this contract landed; that function
  is now a thin adapter that calls judge_clusters
  below, which extracts typed facts in the old order
  (threshold validated by the core before any
  tokenisation; token presence and pairwise cosine
  outcomes from the regex/numpy authorities, so
  refusal errors surface exactly where the deleted
  code would have raised). Memory texts and tokens
  never cross IPC; consolidation writes stay Python
  single truth.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  cluster is fabricated.

Space: clustering rows carry no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``memory_sleep_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``memory.sleep``; the default client is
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

METHODS = frozenset({"validate", "clusters"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "memory-sleep.ts"
)


class MemorySleepContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MemorySleepRefusalError(MemorySleepContractError):
    """The TS memory sleep core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Container/overlong garbage reads the global bucket, never a
    str() repr (secrets included) into the IPC envelope."""
    from src.common.memory_value import judged_memory_space
    return judged_memory_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.memory_value import (
        judged_memory_method, judged_memory_params)
    judged_method = judged_memory_method(method, METHODS)
    if judged_method is None:
        raise MemorySleepContractError(
            "unknown memory sleep method")
    judged_params = judged_memory_params(params)
    if judged_params is None:
        raise MemorySleepContractError(
            "memory sleep params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.memory_value import memory_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = memory_error_parts(error, "memory sleep core refused")
    if parts["name"] == "MemorySleepCoreError" and parts["reason"]:
        raise MemorySleepRefusalError(parts["reason"], parts["message"])
    raise MemorySleepContractError(
        f"{parts['name']}: {parts['message']}")


class MemorySleepClient:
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
                "memory sleep sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``memory.sleep`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.memory_value import (
            judged_memory_method, judged_memory_params,
            judged_memory_space, memory_error_parts)
        space_id = judged_memory_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "memory sleep op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "memory.sleep",
                {
                    "space_id": space_id,
                    "op": judged_memory_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_memory_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "MemorySleepCoreError":
                parts = memory_error_parts({
                    "name": "MemorySleepCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}, "memory sleep core refused")
                return {"ok": False, "error": parts}
            raise SidecarUnavailableError(
                "memory sleep sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "memory sleep sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MemorySleepClient | None = None


def default_client() -> MemorySleepClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MemorySleepClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MEMORY_SLEEP_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MemorySleepClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MemorySleepClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MemorySleepClient | None = None


def resident_test_client() -> MemorySleepClient:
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
        f'import {{ dispatchMemorySleep }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMemorySleep(req);"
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
                    "memory sleep resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "memory sleep resident test driver closed")
            return json.loads(line)

    _resident_client = MemorySleepClient(transport)
    return _resident_client


def _threshold_fact(threshold: Any) -> dict[str, Any]:
    """Threshold fact classified exactly as the deleted
    isinstance gate saw it: bool is its own kind (type
    refusal, not 1), int/float subclasses keep their
    kind, everything else is "other". The value travels
    as text so NaN/inf/big ints survive IPC exactly;
    the refusal message refills locally with the
    original repr."""
    if isinstance(threshold, bool):
        return {"threshold_kind": "bool",
                "threshold_text": str(threshold)}
    if isinstance(threshold, int):
        return {"threshold_kind": "int",
                "threshold_text": str(threshold)}
    if isinstance(threshold, float):
        if math.isnan(threshold):
            text = "nan"
        elif math.isinf(threshold):
            text = "inf" if threshold > 0 else "-inf"
        else:
            text = repr(float(threshold))
        return {"threshold_kind": "float",
                "threshold_text": text}
    return {"threshold_kind": "other", "threshold_text": ""}


def judge_clusters(texts: Any, threshold: Any,
                   segment_tokens: Any,
                   cosine_similarity: Any,
                   tf_vector: Any,
                   error_type: type) -> list[list[int]]:
    """Near-duplicate cluster verdict from the TS core.
    Fail closed. Two-phase in deleted order: the core
    validates the threshold before any tokenisation,
    then Python extracts token-presence and pairwise
    cosine outcome facts (regex/numpy authorities) in
    deleted pair order and the core unions/groups.
    Memory text and tokens never cross IPC."""
    client = default_client()
    fact = _threshold_fact(threshold)
    verdict = client.call("validate", GLOBAL_SPACE, fact)
    error = verdict.get("error")
    if error == "threshold_type":
        raise error_type(
            f"threshold 必须是数值，实际 {threshold!r}")
    if error == "threshold_range":
        raise error_type(
            f"threshold 须在 (0,1]，实际 {threshold!r}")
    token_lists = [segment_tokens(text) if text else []
                   for text in texts]
    vocab = sorted({tok for tokens in token_lists
                    for tok in tokens})
    if not vocab:
        return []
    vectors = [tf_vector(tokens, vocab)
               for tokens in token_lists]
    # Deleted code sized the union-find with len(texts)
    # after vectorising: a generator (already consumed)
    # raises TypeError here, exactly as before.
    count = len(texts)
    present = [bool(tokens) for tokens in token_lists]
    sims: list[float] = []
    for i in range(count):
        if not token_lists[i]:
            continue
        for j in range(i + 1, count):
            if not token_lists[j]:
                continue
            sims.append(float(cosine_similarity(
                vectors[i], vectors[j])))
    verdict = client.call("clusters", GLOBAL_SPACE, {
        "present": present,
        "sims": sims,
        "threshold_text": fact["threshold_text"],
    })
    return [[int(i) for i in group]
            for group in verdict["clusters"]]
