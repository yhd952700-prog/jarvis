// TOTP shell judgement core: deterministic
// fail-closed gates behind
// src/common/totp_core.py -- digits/period
// params, Base32 secret shape and decoded
// length, counter range, verification code
// shape and window. Former Python judgement
// deleted; this core is ONE authority.
// Python keeps probes (types, character-class
// counts, padding position, Base32 decoding,
// space stripping) and the pyotp computation
// itself; typed facts only cross IPC (codes,
// booleans, numbers). Secret and code text
// never cross IPC. Fail closed. Production
// callers: gateway totp, security
// authentication.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TotpCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "TotpCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new TotpCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "totp facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function num(f: Facts, k: string): number {
  if (typeof f[k] !== "number") return invalid();
  return f[k] as number;
}
const MIN_SECRET_BYTES = 10;
const MAX_PADDING = 6;

function paramsValid(f: Facts): boolean {
  // digits only 6/7/8, period 1..300 seconds;
  // bool is not an int (probed in Python).
  const digitsOk = bool(f, "digits_is_int") &&
    [6, 7, 8].includes(num(f, "digits_value"));
  const period = num(f, "period_value");
  const periodOk = bool(f, "period_is_int") &&
    period >= 1 && period <= 300;
  return digitsOk && periodOk;
}
function paramsGate(f: Facts): Record<string, unknown> {
  return { valid: paramsValid(f) };
}

function secretGate(f: Facts): Record<string, unknown> {
  // Stripped/uppered secret: Base32 alphabet
  // body, at most 6 trailing padding chars,
  // decodes to at least 10 bytes. Weak, empty
  // and internally-spaced secrets refused.
  const valid = bool(f, "secret_is_str") &&
    num(f, "body_len") >= 1 &&
    num(f, "invalid_body_count") === 0 &&
    !bool(f, "has_internal_padding") &&
    num(f, "padding_len") <= MAX_PADDING &&
    bool(f, "decode_ok") &&
    num(f, "decoded_len") >= MIN_SECRET_BYTES;
  return { valid };
}

function counterGate(f: Facts): Record<string, unknown> {
  // Counter 0..2**63-1, bool refused. Python
  // probes sign and bit length so the value
  // itself needs no big-number IPC form.
  const valid = bool(f, "counter_is_int") &&
    num(f, "counter_sign") >= 0 &&
    num(f, "counter_bit_length") <= 63;
  return { valid };
}

function verifyGate(f: Facts): Record<string, unknown> {
  // Old order: code type and params, then
  // code shape (spaces only tolerated,
  // exactly digits ASCII digits), then
  // window 0..2.
  if (!bool(f, "code_is_str") || !paramsValid(f)) {
    return { valid: false };
  }
  if (num(f, "code_len") !== num(f, "digits_value") ||
      !bool(f, "code_all_ascii_digit")) {
    return { valid: false };
  }
  const window = num(f, "window_value");
  const valid = bool(f, "window_is_int") &&
    window >= 0 && window <= 2;
  return { valid };
}

export interface TotpRequest {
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
const METHODS = new Set([
  "params_gate", "secret_gate",
  "counter_gate", "verify_gate",
]);
export function dispatchTotp(
  request: TotpRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.totp_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown totp method: ${String(request.method)}`);
  }
  if (request.method === "params_gate") {
    return paramsGate(params);
  }
  if (request.method === "secret_gate") {
    return secretGate(params);
  }
  if (request.method === "counter_gate") {
    return counterGate(params);
  }
  return verifyGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as TotpRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchTotp(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
