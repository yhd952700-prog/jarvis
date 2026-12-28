// Resource steward judgement core: the pressure-level verdict
// (normal / busy / strained from CPU + memory percentages, with
// the owner-active one-notch raise), the hysteresis state
// machine that keeps the level from flapping at a threshold,
// the owner-activity window verdict, and the throttle mapping
// (task weight x level x owner -> run / slow / defer).
// Deterministic judgement only: this core reads no files and
// stores nothing -- Python keeps psutil sampling, the activity
// file / touchpoint timestamps, the sample cache and the
// hysteresis state itself as single truth, and passes the
// current state in as typed facts. Only system facts cross IPC:
// cpu/mem percentages, owner-signal ages in seconds, hysteresis
// state, and the task-weight kind + value -- never a path,
// never a timestamp, never user content, never credentials.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/ai/resource_steward.py):
// - The guard rules are JARVIS's own judgement, moved here
//   verbatim so the steward verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: strained at
//   cpu>=90 or mem>=92, busy at cpu>=70 or mem>=80; owner
//   active (either signal age within [0, 120] seconds) raises
//   a non-strained level one notch when cpu>=40 or mem>=55;
//   hysteresis needs 2 consecutive samples of the same new
//   level before switching, and a sample matching the current
//   level clears the pending change; weight aliases
//   light/low, normal/medium, heavy/high (trim + lower-case),
//   numeric weights <=1 light / >=3 heavy / else normal, any
//   other weight normal; light always runs; strained defers
//   normal/heavy; busy slows, except heavy+owner defers;
//   normal runs, except heavy+owner slows.
// - Sampling failure stays Python-side truth (cpu/mem null):
//   the verdict is conservatively normal with the hysteresis
//   state echoed unchanged, exactly as the old pressure()
//   never raised and never fabricated numbers. The owner
//   window is still judged here from the signal ages.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-finite or
//   negative percentages, non-boolean-shaped facts, unknown
//   levels, or a pending count without a pending level are
//   refused, never silently judged as a calm machine.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (the machine has no Space).
//   Sidecar unavailable fails closed in Python: level strained
//   and throttle defer, never a fabricated calm verdict. The
//   light-weight short-circuit never calls the core, exactly
//   as the old throttle_decision returned run before sampling.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class ResourceStewardCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ResourceStewardCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ResourceStewardCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const LEVELS = ["normal", "busy", "strained"] as const;
type Level = (typeof LEVELS)[number];

const CPU_BUSY_PCT = 70.0;
const CPU_STRAINED_PCT = 90.0;
const MEM_BUSY_PCT = 80.0;
const MEM_STRAINED_PCT = 92.0;
const OWNER_CPU_FLOOR_PCT = 40.0;
const OWNER_MEM_FLOOR_PCT = 55.0;
const OWNER_ACTIVE_WINDOW_SEC = 120.0;
const HYSTERESIS_SAMPLES = 2;

function optFinite(params: Obj, key: string): number | null {
  const raw = params[key];
  if (raw === null || raw === undefined) return null;
  if (typeof raw !== "number" || !Number.isFinite(raw)) {
    return fail(
      "resource_steward_invalid",
      `${key} must be a finite number or null`,
    );
  }
  return raw;
}

function reqLevel(params: Obj, key: string): Level {
  const raw = params[key];
  if (typeof raw !== "string" || !(LEVELS as readonly string[]).includes(raw)) {
    return fail("resource_steward_invalid", `${key} must be a known level`);
  }
  return raw as Level;
}

function optLevel(params: Obj, key: string): Level | null {
  const raw = params[key];
  if (raw === null || raw === undefined) return null;
  return reqLevel(params, key);
}

function ownerActive(params: Obj): boolean {
  for (const key of ["last_activity_age_sec", "activity_file_age_sec"]) {
    const age = optFinite(params, key);
    if (age !== null && age >= 0.0 && age <= OWNER_ACTIVE_WINDOW_SEC) {
      return true;
    }
  }
  return false;
}

function rawLevel(cpu: number, mem: number, owner: boolean): Level {
  let level: Level;
  if (cpu >= CPU_STRAINED_PCT || mem >= MEM_STRAINED_PCT) {
    level = "strained";
  } else if (cpu >= CPU_BUSY_PCT || mem >= MEM_BUSY_PCT) {
    level = "busy";
  } else {
    level = "normal";
  }
  if (owner && level !== "strained") {
    if (cpu >= OWNER_CPU_FLOOR_PCT || mem >= OWNER_MEM_FLOOR_PCT) {
      level = LEVELS[LEVELS.indexOf(level) + 1];
    }
  }
  return level;
}

function evaluatePressure(params: Obj): Record<string, unknown> {
  const cpu = optFinite(params, "cpu_pct");
  const mem = optFinite(params, "mem_pct");
  if ((cpu === null) !== (mem === null)) {
    return fail(
      "resource_steward_invalid",
      "cpu_pct and mem_pct must both be present or both null",
    );
  }
  if (cpu !== null && (cpu < 0 || (mem as number) < 0)) {
    return fail(
      "resource_steward_invalid",
      "cpu_pct and mem_pct must not be negative",
    );
  }
  const level = reqLevel(params, "level");
  const pendingLevel = optLevel(params, "pending_level");
  const pendingRaw = params.pending_count;
  if (
    typeof pendingRaw !== "number" ||
    !Number.isInteger(pendingRaw) ||
    pendingRaw < 0
  ) {
    return fail(
      "resource_steward_invalid",
      "pending_count must be a non-negative integer",
    );
  }
  if ((pendingLevel === null) !== (pendingRaw === 0)) {
    return fail(
      "resource_steward_invalid",
      "pending_level and pending_count must agree",
    );
  }
  const owner = ownerActive(params);
  if (cpu === null || mem === null) {
    // Sampling unavailable: conservatively normal, state echoed
    // unchanged (the old pressure() never advanced hysteresis
    // on a failed sample and never fabricated numbers).
    return {
      sampling_unavailable: true,
      owner_active: owner,
      raw_level: null,
      level: "normal",
      pending_level: pendingLevel,
      pending_count: pendingRaw,
    };
  }
  const raw = rawLevel(cpu, mem, owner);
  let nextLevel = level;
  let nextPending: Level | null = pendingLevel;
  let nextCount = pendingRaw;
  if (raw === level) {
    nextPending = null;
    nextCount = 0;
  } else if (raw === pendingLevel) {
    nextCount = pendingRaw + 1;
  } else {
    nextPending = raw;
    nextCount = 1;
  }
  if (nextPending !== null && nextCount >= HYSTERESIS_SAMPLES) {
    nextLevel = raw;
    nextPending = null;
    nextCount = 0;
  }
  return {
    sampling_unavailable: false,
    owner_active: owner,
    raw_level: raw,
    level: nextLevel,
    pending_level: nextPending,
    pending_count: nextCount,
  };
}

const WEIGHT_ALIASES: Record<string, string> = {
  light: "light",
  low: "light",
  normal: "normal",
  medium: "normal",
  heavy: "heavy",
  high: "heavy",
};

function normalizeWeight(params: Obj): string {
  const kind = params.weight_kind;
  if (kind === "number") {
    const value = optFinite(params, "weight_number");
    if (value === null) {
      return fail(
        "resource_steward_invalid",
        "weight_number is required for a numeric weight",
      );
    }
    if (value <= 1) return "light";
    if (value >= 3) return "heavy";
    return "normal";
  }
  if (kind === "string") {
    const text = params.weight_text;
    if (typeof text !== "string") {
      return fail(
        "resource_steward_invalid",
        "weight_text must be a string for a string weight",
      );
    }
    // resource-check: fullwidth/NBSP shadow spellings of
    // "heavy" read normal and dodged the throttle; one
    // NFKC identity, bounded scan.
    // resource-check-b: invisible fillers, enclosing marks,
    // combining accents, Cyrillic/Greek homoglyphs and
    // separator spellings ("hea-vy", "heavy.") were the same
    // dodge.  Fold to one ASCII identity before the alias
    // lookup; unknown words still read normal.
    if (text.length > 64) return "normal";
    const homoglyphs: Record<string, string> = {
      "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
      "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i",
      "\u0458": "j", "\u04bb": "h", "\u03b1": "a", "\u03b5": "e",
      "\u03bf": "o", "\u03c1": "p", "\u03c4": "t", "\u03c5": "u",
      "\u03c7": "x", "\u03b9": "i", "\u03ba": "k", "\u03bd": "v",
      "\u03bc": "u", "\u03b7": "n",
    };
    const folded = text
      .normalize("NFKD")
      .toLowerCase()
      .replace(/[\p{M}\p{Cf}]/gu, "")
      .replace(/[^\p{L}\p{N}]/gu, "")
      .split("")
      .map((ch) => homoglyphs[ch] ?? ch)
      .join("");
    return WEIGHT_ALIASES[folded] ?? "normal";
  }
  if (kind === "other") return "normal";
  return fail(
    "resource_steward_invalid",
    "weight_kind must be number, string or other",
  );
}

function throttleDecision(params: Obj): Record<string, unknown> {
  const weight = normalizeWeight(params);
  if (weight === "light") {
    // Light always runs; the caller never samples for it, so
    // level/owner facts are absent on this leg.
    return { weight, decision: "run" };
  }
  const levelRaw = params.level;
  if (levelRaw === null || levelRaw === undefined) {
    // Needs the current pressure first; decision pending.
    return { weight, decision: null };
  }
  const level = reqLevel(params, "level");
  const ownerRaw = params.owner_active;
  if (typeof ownerRaw !== "boolean") {
    return fail(
      "resource_steward_invalid",
      "owner_active must be a boolean with a level",
    );
  }
  let decision: string;
  if (level === "strained") {
    decision = "defer";
  } else if (level === "busy") {
    decision = weight === "heavy" && ownerRaw ? "defer" : "slow";
  } else {
    decision = weight === "heavy" && ownerRaw ? "slow" : "run";
  }
  return { weight, decision };
}

export interface ResourceStewardRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchResourceSteward(
  request: ResourceStewardRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.resource_steward_space_id);
  switch (request.method) {
    case "evaluate_pressure":
      return evaluatePressure(params);
    case "throttle_decision":
      return throttleDecision(params);
    default:
      return fail(
        "unknown_method",
        `unknown resource steward method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ResourceStewardRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchResourceSteward(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
