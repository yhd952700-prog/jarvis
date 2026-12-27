// Remote value judgement core: deterministic
// numeric boundary verdict behind
// src/common/remote_value.py -- listen_port
// (true int or pure digit string 1..65535)
// and probe_timeout (finite >0 clamped
// 0.1..30s, garbage reads null so caller
// uses its default). Former Python numeric
// verdicts deleted; this core is ONE
// authority. Python keeps probes only (kind
// plus int/float repr, string codepoints);
// mode/IP/host text stays local. Core
// unavailable: port null, timeout default,
// fail closed. Production callers:
// gateway remote_access and gateway main.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RemoteValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "RemoteValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new RemoteValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "remote value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "int", "float",
  "str", "invalid"]);
interface Fact {
  kind: string;
  text: number[] | null;
  int: bigint | null;
  intOverflow: boolean;
  float: number | null;
  floatOverflow: boolean;
}
function fact(o: Facts): Fact {
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  const rawInt = o["int"];
  const rawFloat = o["float"];
  let int: bigint | null = null;
  let intOverflow = false;
  if (rawInt === "overflow_pos" || rawInt === "overflow_neg") {
    intOverflow = true;
  } else if (typeof rawInt === "string" &&
      /^-?\d+$/.test(rawInt)) {
    int = BigInt(rawInt);
  } else if (rawInt !== null && rawInt !== undefined) {
    return invalid();
  }
  let float: number | null = null;
  let floatOverflow = false;
  if (rawFloat === "overflow") {
    floatOverflow = true;
  } else if (typeof rawFloat === "string" &&
      /^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$|^-?inf$|^nan$/
        .test(rawFloat)) {
    float = Number(rawFloat);
  } else if (rawFloat !== null && rawFloat !== undefined) {
    return invalid();
  }
  const rawText = o["text"];
  let text: number[] | null = null;
  if (Array.isArray(rawText) && rawText.length <= 1024 &&
      rawText.every((c) => Number.isInteger(c) &&
        c >= 0 && c <= 0x10ffff)) {
    text = rawText as number[];
  } else if (rawText !== null && rawText !== undefined) {
    return invalid();
  }
  return { kind, text, int, intOverflow, float,
    floatOverflow };
}
// Python str.strip() whitespace set.
const PY_SPACE = new Set([0x09,0x0a,0x0b,0x0c,0x0d,0x1c,
  0x1d,0x1e,0x1f,0x20,0x85,0xa0,0x1680,0x2000,0x2001,
  0x2002,0x2003,0x2004,0x2005,0x2006,0x2007,0x2008,
  0x2009,0x200a,0x2028,0x2029,0x202f,0x205f,0x3000]);
function listenPort(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  let port: bigint | null = null;
  if (value.kind === "int" && !value.intOverflow) {
    port = value.int;
  } else if (value.kind === "str" && value.text !== null) {
    let lo = 0;
    let hi = value.text.length;
    while (lo < hi && PY_SPACE.has(value.text[lo])) lo++;
    while (hi > lo && PY_SPACE.has(value.text[hi - 1])) hi--;
    const digits = value.text.slice(lo, hi);
    if (digits.length >= 1 && digits.length <= 5 &&
        digits.every((c) => c >= 0x30 && c <= 0x39)) {
      port = BigInt(String.fromCharCode(...digits));
    }
  }
  if (port === null || port < 1n || port > 65535n) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(port) };
}
function probeTimeout(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if ((value.kind !== "int" && value.kind !== "float") ||
      value.floatOverflow || value.float === null ||
      !Number.isFinite(value.float) || value.float <= 0) {
    return { ok: false, value: null };
  }
  const clamped = Math.min(Math.max(value.float, 0.1), 30);
  return { ok: true, value: String(clamped) };
}

export interface RemoteValueRequest {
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
const METHODS = new Set(["listen_port", "probe_timeout"]);
export function dispatchRemoteValue(
  request: RemoteValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.remote_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown remote value method: ${String(request.method)}`);
  }
  if (request.method === "listen_port") {
    return listenPort(params);
  }
  return probeTimeout(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as RemoteValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchRemoteValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
