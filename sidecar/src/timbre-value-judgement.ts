// Timbre value judgement core: deterministic
// boundary verdict behind
// src/common/timbre_value.py -- which voice /
// instrument timbre at product boundaries. A
// requested known cloud TTS voice wins, then a
// known configured voice, then the shipped
// default "alloy"; blank/junk never reaches
// the cloud API. A local voice name is present
// only when a non-blank string was supplied
// (unknown-but-well-formed names pass, the
// local engine owns its table). The MIDI
// program byte is a strict int in [0, 127].
// Bool, numbers (even NaN/Inf), None and junk
// refuse to the default / null instead of
// guessing. Former Python judgement deleted;
// this core is ONE authority. Python keeps
// probes only (sha256 of the stripped name for
// cloud voices, kind for local names, strict-
// int string for program; originals never
// cross). Core unavailable reads fail closed
// (default voice / null), never guessed.
// Production caller: voice providers cloud /
// local voice selection.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TimbreValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "TimbreValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new TimbreValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "timbre value facts carry no verdict");
}
// OpenAI speech known voices by sha256 of the
// stripped name (probe form); anything off this
// table falls back, never forwards.
const CLOUD_VOICES = new Map<string, string>([
  ["65d9d6c5c7c2d5c29e38b777edf8da1dbd764f67deeeaa230724967cafe4e684", "alloy"],
  ["037d390cd4ef796e5d75407fa72cc4708aa8a1ba3c36ed88db6fd3a441b68503", "ash"],
  ["6e1a871327e4b488915a72a2ec515bb7c7a46a079f76a025296f5b8df09b17e6", "ballad"],
  ["f39fd9073457c8ee45820dace49b45d4b9fab3456cacc18a2083df023a95b203", "coral"],
  ["092c79e8f80e559e404bcf660c48f3522b67aba9ff1484b0367e1a4ddef7431d", "echo"],
  ["09cf980b5ff304ac11b7f6d2c5c263da2a867425798ef5cc5d2ebcf55c4fcd23", "fable"],
  ["19e05df6b2e5fb94f3ee7eed2c02d340a1128a00231f5f6949641a143ab3b57a", "nova"],
  ["1c5483264189feefd17a23c6a2da7b2b14946b09774df2779aa071eaf03c9a0d", "onyx"],
  ["7e5d4325a44714fc86a9b6989e41e966a7297bfe7e913c15fb9ab19588e33d61", "sage"],
  ["889bc9c21f29dadf1ec66def76715e84329ec7d6387429b7b410e17c76770662", "shimmer"],
  ["5abde01ff920313c1491f31738d82fbb81abcb0ad831ffc62ab597e7ae63ead4", "verse"],
]);
const DEFAULT_CLOUD_VOICE = "alloy";
const NAME_KINDS = new Set(["none", "blank", "name", "invalid"]);
function nameFact(f: Facts, key: string): string | null {
  const o = asObj(f[key]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !NAME_KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "name") return null;
  const raw = o["value"];
  if (typeof raw !== "string" || !/^[0-9a-f]{64}$/.test(raw)) {
    return invalid();
  }
  return raw;
}
function cloudVoice(f: Facts): string {
  const requested = nameFact(f, "requested");
  if (requested !== null && CLOUD_VOICES.has(requested)) {
    return CLOUD_VOICES.get(requested) as string;
  }
  const configured = nameFact(f, "configured");
  if (configured !== null && CLOUD_VOICES.has(configured)) {
    return CLOUD_VOICES.get(configured) as string;
  }
  return DEFAULT_CLOUD_VOICE;
}
function voiceName(f: Facts): boolean {
  return nameFact(f, "value") !== null;
}
const INT_KINDS = new Set(["none", "bool", "invalid", "value"]);
function program(f: Facts): string | null {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !INT_KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return null;
  const raw = o["value"];
  if (typeof raw !== "string" || !/^-?\d+$/.test(raw)) {
    return invalid();
  }
  const n = BigInt(raw);
  if (n < 0n || n > 127n) return null;
  return n.toString();
}

export interface TimbreValueRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}
function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const v = typeof claimed === "string" ? claimed.trim() : "";
  if (v && v !== envelope) {
    fail("space_mismatch",
      "payload space does not match envelope space");
  }
}
const METHODS = new Set(
  ["cloud_voice", "voice_name", "program"]);
export function dispatchTimbreValue(
  request: TimbreValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.timbre_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown timbre value method: ${String(request.method)}`);
  }
  if (request.method === "cloud_voice") {
    return { voice: cloudVoice(params) };
  }
  if (request.method === "voice_name") {
    return { present: voiceName(params) };
  }
  return { program: program(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as TimbreValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchTimbreValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
