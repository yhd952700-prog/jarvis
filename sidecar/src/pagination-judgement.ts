// Pagination judgement core: deterministic
// long-list page bound behind
// src/common/pagination.py -- limit clamps to
// [1, max_limit] with malformed/None/bool
// falling back to the bounded default, offset
// clamps to [0, max_offset] with malformed
// falling back to 0, and paginate meta
// (total normalisation, has_more, next_offset
// always progressing, truncated) is judged
// here so a negative limit never reaches SQL
// (SQLite negative LIMIT = unlimited), a huge
// offset never overflows the SQLite INTEGER
// bind, and an empty page with has_more never
// loops a client on next_offset. Former
// Python judgement deleted; this core is ONE
// authority. Python keeps probes only (value
// kind plus int() conversion to decimal
// strings, so huge ints stay exact through
// BigInt here; item slicing stays Python on
// the verdict page_start/page_len). An
// unavailable core is read by the caller as
// limit 1 / offset 0 (fail closed), never as
// an unbounded page. Production callers:
// ai/conversation_store, ai/distill,
// backup/backup_manager, cli/backup_commands,
// gateway/account_memory, gateway/task_ledger,
// knowledge/documents, knowledge/vector_store,
// security/audit_trail, tasks/reminders,
// tasks/routines, workflow/store.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PaginationCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "PaginationCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new PaginationCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "pagination facts carry no verdict");
}
function asBigInt(v: unknown): bigint {
  if (typeof v !== "string" || !/^-?\d+$/.test(v)) {
    return invalid();
  }
  return BigInt(v);
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
// Probed int fact: {kind, value}; malformed kinds
// carry no value and fall back in the gates.
function fact(f: Facts, name: string): bigint | null {
  const o = asObj(f[name]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return null;
  return asBigInt(o["value"]);
}
function clamp(v: bigint, lo: bigint, hi: bigint): bigint {
  // Legacy max(lo, min(hi, v)) order: hi < lo reads lo.
  const capped = v < hi ? v : hi;
  return capped > lo ? capped : lo;
}
function limitGate(f: Facts): bigint {
  const maxLimit = asBigInt(f["max_limit"]);
  const def = fact(f, "default");
  const fallback = clamp(def ?? 50n, 1n, maxLimit);
  const value = fact(f, "limit");
  return clamp(value ?? fallback, 1n, maxLimit);
}
function offsetGate(f: Facts): bigint {
  const maxOffset = asBigInt(f["max_offset"]);
  const value = fact(f, "offset");
  return clamp(value ?? 0n, 0n, maxOffset);
}
function paginateGate(f: Facts): Record<string, unknown> {
  const limit = limitGate(f);
  const offset = offsetGate(f);
  const itemsLen = asBigInt(f["items_len"]);
  if (itemsLen < 0n) return invalid();
  const totalFact = f["total"];
  let total: bigint;
  let pageStart: bigint;
  let pageLen: bigint;
  if (totalFact === null || totalFact === undefined) {
    total = itemsLen;
    pageStart = offset < itemsLen ? offset : itemsLen;
    const rest = itemsLen - pageStart;
    pageLen = rest < limit ? rest : limit;
  } else {
    const probed = fact(f, "total");
    const visible = offset +
      (itemsLen < limit ? itemsLen : limit);
    const fallback = offset + itemsLen;
    const raw = probed ?? fallback;
    total = raw > visible ? raw : visible;
    pageStart = 0n;
    pageLen = itemsLen < limit ? itemsLen : limit;
  }
  const hasMore = offset + pageLen < total;
  const nextOffset = hasMore
    ? (pageLen > 0n ? offset + pageLen : offset + limit)
    : null;
  return {
    limit: limit.toString(),
    offset: offset.toString(),
    total: total.toString(),
    page_start: pageStart.toString(),
    page_len: pageLen.toString(),
    has_more: hasMore,
    next_offset: nextOffset === null
      ? null : nextOffset.toString(),
    truncated: hasMore,
  };
}

export interface PaginationRequest {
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
  ["clamp_limit", "clamp_offset", "clamp_page", "paginate"]);
export function dispatchPagination(
  request: PaginationRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.pagination_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown pagination method: ${String(request.method)}`);
  }
  if (request.method === "clamp_limit") {
    return { limit: limitGate(params).toString() };
  }
  if (request.method === "clamp_offset") {
    return { offset: offsetGate(params).toString() };
  }
  if (request.method === "clamp_page") {
    return {
      limit: limitGate(params).toString(),
      offset: offsetGate(params).toString(),
    };
  }
  return paginateGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as PaginationRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchPagination(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
