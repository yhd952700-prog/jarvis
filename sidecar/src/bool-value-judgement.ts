// Bool value judgement core: deterministic
// boundary verdict behind
// src/common/bool_value.py -- stored/config/
// safety flags coerced with bool(value) read
// the string "false" as True (allow_shell,
// pump allow, plugin approved, audit verified,
// CORS allow_credentials, enabled switches all
// turned ON). Former Python judgement deleted;
// this core is ONE authority, word tables here.
// Python keeps probes only (kind plus typed
// fact: real bool, float() repr string for
// numbers, sha256 of the strip+casefold word
// for strings; originals never cross IPC).
// Invalid/missing yields null and the caller
// lands on its default, so safety sites fail
// closed. Core unavailable likewise reads the
// caller's default, never fabricated.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BoolValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "BoolValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new BoolValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "bool value facts carry no verdict");
}
const TRUE_WORDS = ["1", "true", "yes", "on",
  "enable", "enabled"];
const FALSE_WORDS = ["0", "false", "no", "off",
  "disable", "disabled"];
function wordHash(word: string): string {
  return createHash("sha256").update(word, "utf8")
    .digest("hex");
}
const TRUE_HASHES = new Set(TRUE_WORDS.map(wordHash));
const FALSE_HASHES = new Set(FALSE_WORDS.map(wordHash));
const KINDS = new Set(
  ["none", "bool", "number", "word", "invalid"]);
function verdict(f: Facts): boolean | null {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind === "bool") {
    return typeof o["value"] === "boolean"
      ? o["value"] : invalid();
  }
  if (kind === "number") {
    const raw = o["value"];
    if (typeof raw !== "string" || raw.trim() === "") {
      return invalid();
    }
    const n = Number(raw);
    if (!Number.isFinite(n)) return null;
    if (n === 1) return true;
    if (n === 0) return false;
    return null;
  }
  if (kind === "word") {
    const raw = o["value"];
    if (typeof raw !== "string" ||
        !/^[0-9a-f]{64}$/.test(raw)) {
      return invalid();
    }
    if (TRUE_HASHES.has(raw)) return true;
    if (FALSE_HASHES.has(raw)) return false;
    return null;
  }
  return null;
}

export interface BoolValueRequest {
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
const METHODS = new Set(["parse_bool"]);
export function dispatchBoolValue(
  request: BoolValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.bool_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown bool value method: ${String(request.method)}`);
  }
  return { parsed: verdict(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as BoolValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchBoolValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
