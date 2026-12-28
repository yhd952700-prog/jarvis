"""Python calling contract for the dual-engine
music playlists judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The music playlists verdicts (formerly in
  ``src/music/playlists.py`` PlaylistStore: the
  Space-required gate, playlist name and track
  title non-empty gates, the add-track playlist
  existence gate, the delete cascade-tracks gate
  and the add-track position max+1 rule) live
  ONLY in the TypeScript core
  ``sidecar/src/music-playlists-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: stripped-text lengths, existence
  boolean, delete rowcount and max-position
  integer-or-null. Space, name, title, id, artist,
  album, source path and license note text never
  cross IPC and are refilled locally; SQLite,
  uuid and clock stay Python executor work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: playlists are bound to a Space, so calls
travel under that Space envelope
(``global_legacy`` only for the empty-Space
refusal). The TS core refuses a payload
``space_id`` / ``music_playlists_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``music.playlists``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""


from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for unbound/empty-Space calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"music_playlists"})


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: judged space, else global bucket.

    playlist-check: evil __str__/strip hooks and secret-shaped
    ids rode the envelope verbatim; judgement is audio_value.
    """
    from src.common.audio_value import playlist_space_or_none

    return playlist_space_or_none(space_id) or GLOBAL_SPACE


CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "music-playlists-judgement.ts"
)


class MusicPlaylistsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MusicPlaylistsRefusalError(MusicPlaylistsContractError):
    """The TS music playlists core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        from src.common.audio_value import (
            playlist_error_parts, playlist_params_or_none)

        parts = playlist_error_parts({
            "name": "MusicPlaylistsCoreError", "reason": reason,
            "message": message, "params": params})
        self.reason = parts["reason"] or "refused"
        judged = playlist_params_or_none(params)
        self.params = judged if judged is not None else {}
        super().__init__(parts["message"])


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    playlist-check: evil method/params hooks, secret-shaped
    space/params and unbounded values never cross IPC; the
    unknown method/space is never echoed.
    """
    from src.common.audio_value import (
        playlist_method_or_none, playlist_params_or_none,
        playlist_space_or_none)

    judged_method = playlist_method_or_none(method, METHODS)
    # ci35: the internal global_legacy envelope bucket is not a
    # user Space (playlist_space_or_none rightly refuses it as
    # one), but envelope_space_id emits exactly it for the
    # empty-Space refusal -- re-judging it here refused every
    # empty-Space call as a shape error instead of the TS
    # core's space-required verdict.
    judged_space = GLOBAL_SPACE if space_id == GLOBAL_SPACE \
        else playlist_space_or_none(space_id)
    judged_params = playlist_params_or_none(params)
    if judged_method is None or judged_space is None \
            or judged_params is None:
        raise MusicPlaylistsContractError(
            "music playlists request shape refused")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.audio_value import (
        playlist_envelope_or_none, playlist_error_parts)

    envelope = playlist_envelope_or_none(response)
    if envelope is None:
        raise MusicPlaylistsContractError(
            "music playlists response shape refused")
    if envelope["ok"] is True:
        return envelope["result"]
    parts = playlist_error_parts(envelope["error"])
    if parts["name"] == "MusicPlaylistsCoreError" and parts["reason"]:
        raise MusicPlaylistsRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MusicPlaylistsContractError(
        f"{parts['name']}: {parts['message']}")


class MusicPlaylistsClient:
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
            from src.common.audio_value import (
                playlist_exception_name)

            raise SidecarUnavailableError(
                "music playlists sidecar unavailable: "
                f"{playlist_exception_name(exc)}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``music.playlists`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.audio_value import (
            playlist_exception_name, playlist_method_or_none,
            playlist_outcome_or_none, playlist_params_or_none,
            playlist_refusal_parts_or_none,
            playlist_space_or_none)

        if type(request) is not dict:
            raise SidecarUnavailableError(
                "music playlists op has no IPC envelope "
                "without a Space"
            )
        _raw_space = dict.get(request, "space_id")
        space_id = GLOBAL_SPACE if _raw_space == GLOBAL_SPACE \
            else playlist_space_or_none(_raw_space)
        method = playlist_method_or_none(
            dict.get(request, "method"), METHODS)
        params = playlist_params_or_none(
            dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "music playlists op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "music.playlists",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            parts = playlist_refusal_parts_or_none(exc)
            if parts is not None:
                return {"ok": False, "error": parts}
            raise SidecarUnavailableError(
                "music playlists sidecar unavailable: "
                f"{playlist_exception_name(exc)}") from exc
        judged = playlist_outcome_or_none(outcome)
        if judged is None:
            raise SidecarUnavailableError(
                "music playlists sidecar outcome refused")
        return {"ok": True, "result": judged["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MusicPlaylistsClient | None = None


def default_client() -> MusicPlaylistsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MusicPlaylistsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MUSIC_PLAYLISTS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MusicPlaylistsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MusicPlaylistsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MusicPlaylistsClient | None = None


def resident_test_client() -> MusicPlaylistsClient:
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
        f'import {{ dispatchMusicPlaylists }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMusicPlaylists(req);"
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
                    "music playlists resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "music playlists resident test driver closed")
            return json.loads(line)

    _resident_client = MusicPlaylistsClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    return default_client().call(method, space_id, params)
