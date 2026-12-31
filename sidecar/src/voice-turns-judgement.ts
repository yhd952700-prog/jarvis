// Voice turns judgement core: the deterministic
// verdicts behind src/voice/turns.py -- the
// 200-turn rotation cap on start, first-match
// selection for note_event / note_timing /
// finish_turn, the non-empty-transcript overwrite
// gate on finish, and conversation filtering with
// the limit clamp (max(1, min(100, limit))) on
// list. The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python probes
// staged in the old order, extracting typed facts
// only: equality/truthiness booleans, counts and
// limit comparison facts. Transcript text,
// conversation/turn ids, event states and timing
// keys never cross IPC and are refilled locally;
// clock/uuid minting and the in-memory store stay
// Python probe/executor work. A core outage fails
// closed: no verdict is fabricated.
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
// Python equality/truthiness/comparison probes
// stay Python; only their typed facts enter IPC.
// Quirks preserved: rotation drops exactly the
// overflow past 200 after append; note/finish act
// on the first matching turn only; an empty
// transcript never overwrites the stored one; the
// list clamp is max(1, min(100, limit)) evaluated
// in that order, so NaN clamps to 100 and a float
// strictly between 1 and 100 reaches the slice
// and raises there.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: voice turn calls carry no Space of their
// own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VoiceTurnsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "VoiceTurnsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new VoiceTurnsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `voice turns fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `voice turns fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `voice turns fact ${key} is not a count`);
  }
  return value;
}

const MAX_TURNS = 200;

function judgeStart(
  params: Record<string, unknown>,
): Verdict {
  const countBefore = intFact(params, "count_before");
  const overflow = countBefore + 1 - MAX_TURNS;
  return { action: "ok", drop: overflow > 0 ? overflow : 0 };
}

function firstMatch(params: Record<string, unknown>): number {
  const matches = asArr(params.matches);
  for (let i = 0; i < matches.length; i += 1) {
    if (typeof matches[i] !== "boolean") {
      return fail(
        "bad_facts", "voice turns match fact is not boolean");
    }
    if (matches[i]) return i;
  }
  return -1;
}

function judgeNote(
  params: Record<string, unknown>,
): Verdict {
  return { action: "ok", index: firstMatch(params) };
}

function judgeFinish(
  params: Record<string, unknown>,
): Verdict {
  const index = firstMatch(params);
  if (index === -1) {
    return { action: "ok", index, set_transcript: false };
  }
  const truthy = nullableBoolFact(params, "transcript_truthy");
  if (truthy === null) {
    return fail(
      "bad_facts", "voice turns transcript fact missing");
  }
  return { action: "ok", index, set_transcript: truthy };
}

function judgeList(
  params: Record<string, unknown>,
): Verdict {
  const matches = asArr(params.matches);
  const indices: number[] = [];
  for (let i = 0; i < matches.length; i += 1) {
    if (typeof matches[i] !== "boolean") {
      return fail(
        "bad_facts", "voice turns match fact is not boolean");
    }
    if (matches[i]) indices.push(i);
  }
  // Legacy clamp max(1, min(100, limit)): the
  // adapter probed limit < 100 first and, only
  // when that held, limit > 1. NaN fails the first
  // comparison and clamps to 100.
  const lt100 = boolFact(params, "limit_lt_100");
  if (!lt100) {
    return { action: "ok", indices, clamp: "hundred" };
  }
  const gt1 = nullableBoolFact(params, "limit_gt_1");
  if (gt1 === null) {
    return fail(
      "bad_facts", "voice turns limit fact missing");
  }
  return {
    action: "ok",
    indices,
    clamp: gt1 ? "limit" : "one",
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "voice_turns") {
    return fail(
      "unknown_method",
      `unknown voice turns method: ${method}`);
  }
  switch (params.phase) {
    case "start":
      return judgeStart(params);
    case "note":
      return judgeNote(params);
    case "finish":
      return judgeFinish(params);
    case "list":
      return judgeList(params);
    default:
      return fail(
        "unknown_phase",
        `unknown voice turns phase: ${String(params.phase)}`);
  }
}

export interface VoiceTurnsRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchVoiceTurns(
  request: VoiceTurnsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.voice_turns_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VoiceTurnsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchVoiceTurns(request),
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
