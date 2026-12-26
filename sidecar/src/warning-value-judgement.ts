// Warning value judgement core: deterministic
// boundary verdict behind
// src/common/warning_value.py -- alert
// severity/state/type enum names (strip +
// casefold, unknown never reads as a known
// tier), epoch timestamps (finite,
// non-negative, bool is never an epoch),
// finite threshold numbers (bool keeps the
// legacy float() reading 1/0, strings never
// count), evaluation counts (true integers
// in bounds). Former Python verdicts
// deleted; this core is ONE authority.
// Python keeps probes only (kind plus
// float() repr string / integer string;
// capped enum label strings; alert text,
// ids, labels, tags never cross -- their
// shaping stays local for that reason).
// Core unavailable reads fail closed
// (None: caller refuses or skips the row).
// Production callers: observability alert
// models/store. Validator form after
// Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class WarningValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "WarningValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new WarningValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "warning value facts carry no verdict");
}
// Python str.strip() also strips \x1c-\x1f;
// JS trim strips \ufeff which Python keeps.
const PY_WS =
  "\\t\\n\\v\\f\\r \\u001c-\\u001f\\u0085\\u00a0\\u1680" +
  "\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
function pyStrip(s: string): string {
  return s.replace(new RegExp(`^[${PY_WS}]+`), "")
    .replace(new RegExp(`[${PY_WS}]+$`), "");
}
// Python casefold folds a few non-ASCII
// spellings onto ASCII enum letters.
const FOLDS: Record<string, string> = {
  "ß": "ss", "ſ": "s", "K": "k",
  "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl",
  "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st",
};
function casefold(s: string): string {
  let out = "";
  for (const ch of s) out += FOLDS[ch] ?? ch;
  return out.toLowerCase();
}
const ENUMS: Record<string, string[]> = {
  severity: ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
  state: ["FIRING", "RESOLVED", "SUPPRESSED"],
  type: ["METRIC_THRESHOLD", "LOG_PATTERN",
    "SERVICE_DOWN", "ERROR_RATE", "LATENCY", "CUSTOM"],
};
function enumName(method: string, f: Facts): string | null {
  const name = f["name"];
  if (name === null || name === undefined) return null;
  if (typeof name !== "string" || name.length > 64) {
    return invalid();
  }
  const folded = casefold(pyStrip(name));
  for (const member of ENUMS[method]) {
    if (folded === casefold(member) ||
        folded === casefold(member.toLowerCase())) {
      return member;
    }
  }
  return null;
}
const KINDS = new Set(["none", "bool_true", "bool_false",
  "str", "invalid", "value"]);
function numFact(f: Facts): { kind: string; n: number | null } {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return { kind, n: null };
  const raw = o["value"];
  if (typeof raw !== "string" ||
      !/^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$|^-?inf$|^nan$/
        .test(raw)) {
    return invalid();
  }
  return { kind, n: Number(raw) };
}
function epoch(f: Facts): string | null {
  const { kind, n } = numFact(f);
  if (kind !== "value" || n === null ||
      !Number.isFinite(n) || n < 0) return null;
  return String(n);
}
function finite(f: Facts): string | null {
  const { kind, n } = numFact(f);
  if (kind === "bool_true") return "1";
  if (kind === "bool_false") return "0";
  if (kind !== "value" || n === null ||
      !Number.isFinite(n)) return null;
  return String(n);
}
function count(f: Facts): string | null {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (kind !== "int" && kind !== "other") return invalid();
  const low = f["low"];
  const high = f["high"];
  if (typeof low !== "string" || typeof high !== "string" ||
      !/^-?\d+$/.test(low) || !/^-?\d+$/.test(high)) {
    return invalid();
  }
  if (kind !== "int") return null;
  const raw = o["value"];
  if (typeof raw !== "string" || !/^-?\d+$/.test(raw)) {
    return invalid();
  }
  const v = BigInt(raw);
  return v >= BigInt(low) && v <= BigInt(high) ? raw : null;
}

export interface WarningValueRequest {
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
  ["severity", "state", "type", "epoch", "finite", "count"]);
export function dispatchWarningValue(
  request: WarningValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.warning_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown warning value method: ${String(request.method)}`);
  }
  if (request.method === "epoch") {
    return { value: epoch(params) };
  }
  if (request.method === "finite") {
    return { value: finite(params) };
  }
  if (request.method === "count") {
    return { value: count(params) };
  }
  return { name: enumName(request.method, params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as WarningValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchWarningValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
