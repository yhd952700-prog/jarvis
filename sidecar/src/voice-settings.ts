// Voice tuning settings judgement core: silence-threshold
// option membership (400/600/800/1200 ms), interrupt
// duration/cooldown range validation, stored-value
// sanitisation on load and the JARVIS_VAD_MIN_SILENCE_MS
// environment override verdict as deterministic verdicts.
// This core stores nothing and reads nothing -- Python
// keeps file reads/writes, JSON parsing and user-facing
// error texts as single truth, and passes typed facts
// (value kind plus numeric value) and the raw environment
// string only. File paths, audio, transcripts and
// credentials never cross IPC; error texts are refilled
// locally in Python from the refused field kind.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in src/voice/settings.py):
// - The tuning rules are JARVIS's own judgement, moved
//   here verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: a stored
//   float silence of exactly an option value (800.0) is
//   kept as stored, bool is an int for the range checks
//   (cooldown True/False pass, interrupt True/False fail
//   the range), a float interrupt/cooldown always falls
//   back or refuses even when integral, save validation
//   reports the first refused field in silence ->
//   interrupt -> cooldown order, and the environment
//   override only counts when Python int() parsing of the
//   stripped raw value lands exactly on an option (sign,
//   single underscores between digits, Unicode decimal
//   digits and the 4300-digit conversion limit included).
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (voice
//   tuning is a global device setting). Sidecar unavailable
//   fails closed in Python: the call raises and no tuning
//   verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class VoiceSettingsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "VoiceSettingsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new VoiceSettingsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const SILENCE_OPTIONS_MS: ReadonlyArray<number> = [400, 600, 800, 1200];
const DEFAULT_MIN_SILENCE_MS = 800;
const DEFAULT_INTERRUPT_MIN_MS = 300;
const DEFAULT_INTERRUPT_COOLDOWN_MS = 500;

// Typed fact for one Python value: kind distinguishes the
// Python types the old judgement distinguished (bool is an
// int subclass, float is not), value carries the numeric
// payload for bool/int/float as a decimal string (int) or
// a JSON number / "inf" / "-inf" / "nan" tag (float).
interface Fact {
  kind: string;
  value: unknown;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
  };
}

// Numeric value of a fact for equality/range verdicts, or
// null when the Python value could never satisfy them.
// BigInt keeps huge stored ints exact.
function factNumber(fact: Fact): number | null {
  if (fact.kind === "bool") return fact.value === true ? 1 : 0;
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      const big = BigInt(fact.value);
      if (big > 9007199254740991n || big < -9007199254740991n) {
        return big > 0n ? Infinity : -Infinity;
      }
      return Number(big);
    } catch {
      return null;
    }
  }
  if (fact.kind === "float") {
    if (typeof fact.value === "number") return fact.value;
    if (fact.value === "inf") return Infinity;
    if (fact.value === "-inf") return -Infinity;
    if (fact.value === "nan") return NaN;
  }
  return null;
}

function silenceOk(fact: Fact): boolean {
  // Python: value in (400, 600, 800, 1200) -- numeric
  // equality, so 800.0 passes and True/"800" never do.
  const value = factNumber(fact);
  return value !== null && SILENCE_OPTIONS_MS.includes(value);
}

function interruptOk(fact: Fact): boolean {
  // Python: isinstance(v, int) and 100 <= v <= 1000.
  if (fact.kind !== "int" && fact.kind !== "bool") return false;
  const value = factNumber(fact);
  return value !== null && value >= 100 && value <= 1000;
}

function cooldownOk(fact: Fact): boolean {
  // Python: isinstance(v, int) and 0 <= v <= 2000.
  if (fact.kind !== "int" && fact.kind !== "bool") return false;
  const value = factNumber(fact);
  return value !== null && value >= 0 && value <= 2000;
}

// Unicode decimal-digit block starts (category Nd, digit
// zero of each block), matching Python int() acceptance.
const ND_ZERO_STARTS: ReadonlyArray<number> = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6,
  0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040, 0x1090,
  0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50, 0x1bb0,
  0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0, 0xaa50,
  0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0, 0x11136,
  0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0, 0x11730,
  0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50, 0x16a60,
  0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec, 0x1d7f6,
  0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0,
];

function ndDigit(ch: string): number | null {
  const cp = ch.codePointAt(0);
  if (cp === undefined) return null;
  for (const start of ND_ZERO_STARTS) {
    if (cp >= start && cp <= start + 9) return cp - start;
  }
  return null;
}

const PY_WHITESPACE = new Set([
  " ", "\t", "\n", "\v", "\f", "\r", "\u001c", "\u001d", "\u001e",
  "\u001f", "\u0085", "\u00a0", "\u1680", "\u2000", "\u2001", "\u2002",
  "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

// Python int(str) for the environment override: strip,
// optional sign, decimal digits with single underscores
// strictly between digits, 4300-digit conversion limit.
// Returns the parsed value capped far beyond every option,
// or null when Python would raise ValueError.
export function parsePythonInt(raw: string): number | null {
  const chars = Array.from(raw);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  if (lo >= hi) return null;
  let sign = 1;
  if (chars[lo] === "+" || chars[lo] === "-") {
    sign = chars[lo] === "-" ? -1 : 1;
    lo += 1;
  }
  if (lo >= hi) return null;
  let digits = 0;
  let value = 0;
  let prevDigit = false;
  for (let i = lo; i < hi; i += 1) {
    const ch = chars[i];
    if (ch === "_") {
      if (!prevDigit || i + 1 >= hi || ndDigit(chars[i + 1]) === null) {
        return null;
      }
      prevDigit = false;
      continue;
    }
    const digit = ndDigit(ch);
    if (digit === null) return null;
    digits += 1;
    if (digits > 4300) return null;
    if (value <= 100000) value = value * 10 + digit;
    prevDigit = true;
  }
  if (!prevDigit) return null;
  return sign * value;
}

function resolveLoad(params: Obj): Record<string, unknown> {
  const silence = asFact(params.silence);
  const interrupt = asFact(params.interrupt_min);
  const cooldown = asFact(params.cooldown);
  const envRaw = typeof params.env_raw === "string" ? params.env_raw : null;
  const envValue = envRaw === null ? null : parsePythonInt(envRaw);
  const envOverride = envValue !== null &&
    SILENCE_OPTIONS_MS.includes(envValue);
  return {
    silence_source: envOverride
      ? "env"
      : silenceOk(silence)
        ? "stored"
        : "default",
    silence_value: envOverride ? envValue : DEFAULT_MIN_SILENCE_MS,
    env_override: envOverride,
    interrupt_source: interruptOk(interrupt) ? "stored" : "default",
    interrupt_value: DEFAULT_INTERRUPT_MIN_MS,
    cooldown_source: cooldownOk(cooldown) ? "stored" : "default",
    cooldown_value: DEFAULT_INTERRUPT_COOLDOWN_MS,
  };
}

function validateSave(params: Obj): Record<string, unknown> {
  if (!silenceOk(asFact(params.silence))) {
    return { ok: false, field: "silence" };
  }
  if (!interruptOk(asFact(params.interrupt_min))) {
    return { ok: false, field: "interrupt_min" };
  }
  if (!cooldownOk(asFact(params.cooldown))) {
    return { ok: false, field: "cooldown" };
  }
  return { ok: true, field: null };
}

export interface VoiceSettingsRequest {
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

export function dispatchVoiceSettings(
  request: VoiceSettingsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.voice_settings_space_id);
  switch (request.method) {
    case "resolve_load":
      return resolveLoad(params);
    case "validate_save":
      return validateSave(params);
    default:
      return fail(
        "unknown_method",
        `unknown voice settings method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VoiceSettingsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchVoiceSettings(request),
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
