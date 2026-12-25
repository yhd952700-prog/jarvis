// Music playlists judgement core: the deterministic
// verdicts behind PlaylistStore in
// src/music/playlists.py -- the Space-required
// gate, playlist name and track title non-empty
// gates (Space gate first, old order), the
// add-track playlist existence gate, the delete
// cascade-tracks gate (cascade only when a row
// was deleted), and the add-track position rule
// (max position + 1, 0 when no tracks yet).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python probes staged in
// the old order, extracting typed facts only:
// stripped-text lengths, existence boolean,
// delete rowcount and max-position
// integer-or-null. Space, name, title, id,
// artist, album, source path and license note
// text never cross IPC and are refilled
// locally; SQLite, uuid and clock stay Python
// executor work. A core outage fails closed:
// no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python strip/equality probes stay Python;
// only their typed facts enter IPC. Narrowing
// registered: bounded plain records with integer
// lengths/rowcount/max-position. Quirks preserved:
// position is scoped by playlist_id only (the
// old SQL did not filter by Space there), and
// delete cascades tracks only on a deleted row.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: playlists are bound to a Space,
// so calls travel under that Space envelope
// (global_legacy only for the empty-Space
// refusal); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MusicPlaylistsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MusicPlaylistsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MusicPlaylistsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `music playlists fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `music playlists fact ${key} is not an integer`);
  }
  return value;
}

function spaceGate(params: Record<string, unknown>): boolean {
  return intFact(params, "space_len") > 0;
}

function judgeSpace(params: Record<string, unknown>): Verdict {
  return spaceGate(params)
    ? { action: "ok" } : { action: "raise_space" };
}

function judgeCreate(params: Record<string, unknown>): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  if (intFact(params, "name_len") === 0) {
    return { action: "raise_name" };
  }
  return { action: "create" };
}

function judgeDelete(params: Record<string, unknown>): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const deleted = intFact(params, "rowcount") > 0;
  return { deleted, cascade: deleted };
}

function judgeAddTrack(params: Record<string, unknown>): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  if (intFact(params, "title_len") === 0) {
    return { action: "raise_title" };
  }
  if (!boolFact(params, "exists")) {
    return { action: "raise_missing" };
  }
  const maxPosition = params.max_position;
  if (maxPosition !== null
      && (typeof maxPosition !== "number"
        || !Number.isInteger(maxPosition))) {
    return fail(
      "bad_facts",
      "music playlists fact max_position is not an integer or null");
  }
  return {
    action: "add",
    position: maxPosition === null ? 0 : maxPosition + 1,
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "music_playlists") {
    return fail(
      "unknown_method",
      `unknown music playlists method: ${method}`);
  }
  switch (params.phase) {
    case "space": return judgeSpace(params);
    case "create": return judgeCreate(params);
    case "delete": return judgeDelete(params);
    case "add_track": return judgeAddTrack(params);
    default:
      return fail(
        "unknown_phase",
        `unknown music playlists phase: ${String(params.phase)}`);
  }
}

export interface MusicPlaylistsRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchMusicPlaylists(
  request: MusicPlaylistsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.music_playlists_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MusicPlaylistsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMusicPlaylists(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
