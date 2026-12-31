// Pool-bounds judgement core: deterministic
// thread-pool worker bound behind
// src/common/pool_bounds.py -- a caller /
// config / env worker count never reaches
// ThreadPoolExecutor raw: astronomical values
// would try to spawn countless threads, 0 or
// negatives crash. The bound clamps to
// [1, cap]; malformed / None / bool / 0 (the
// legacy "unspecified" sentinel) fall back to
// the bounded default; a negative is malformed
// config and clamps to 1. Former Python
// judgement deleted; this core is ONE
// authority. Python keeps probes only (value
// kind plus int() conversion to decimal
// strings, so huge ints stay exact through
// BigInt here). An unavailable core is read
// by the caller as 1 worker (fail closed),
// never as an unbounded count. Production
// callers: ai/employee, ai/goal_task_graph,
// kernels/execution, knowledge/ingest_jobs.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PoolBoundsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "PoolBoundsCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new PoolBoundsCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "pool bounds facts carry no verdict");
}

// Decimal-string integer facts probed in
// Python; anything else carries no verdict.
function asBigInt(v: unknown): bigint {
  if (typeof v !== "string" || !/^-?\d+$/.test(v)) {
    return invalid();
  }
  return BigInt(v);
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);

function boundGate(f: Facts): Record<string, unknown> {
  const kind = f["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  const capRaw = asBigInt(f["cap"]);
  const cap = capRaw > 1n ? capRaw : 1n;
  const defRaw = asBigInt(f["default"]);
  const defBound = defRaw > 1n ? defRaw : 1n;
  const fallback = defBound < cap ? defBound : cap;
  // Malformed value (int() refused) falls back to the bounded
  // default -- the bounded_workers contract (畸形值回落 default),
  // same as none/bool sentinel kinds; never unbounded.
  if (kind === "invalid") return { workers: fallback.toString() };
  if (kind !== "value") return { workers: fallback.toString() };
  const workers = asBigInt(f["workers"]);
  if (workers === 0n) return { workers: fallback.toString() };
  if (workers < 0n) return { workers: "1" };
  return { workers: (workers < cap ? workers : cap).toString() };
}

export interface PoolBoundsRequest {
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
const METHODS = new Set(["bound"]);
export function dispatchPoolBounds(
  request: PoolBoundsRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.pool_bounds_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown pool bounds method: ${String(request.method)}`);
  }
  return boundGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as PoolBoundsRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchPoolBounds(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
