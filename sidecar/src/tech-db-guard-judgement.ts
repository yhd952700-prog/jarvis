// Db guard judgement core: deterministic
// verdicts behind src/tech_ops/db_guard.py
// -- read-only SQL gate order, Space gate,
// path containment gate, row/timeout clamp
// and truncated verdict. Former Python
// judgement deleted; this core is ONE
// authority. Python keeps probes (string
// scrub/word extraction, path resolution,
// sqlite execution); typed facts only cross
// IPC (word category codes, booleans,
// numbers). SQL text, identifiers, paths
// and db names never cross IPC; refusal
// word/name text is backfilled locally by
// index. Fail closed. Production caller:
// gateway tech_ops_api db query.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DbGuardCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "DbGuardCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new DbGuardCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "db guard facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function num(f: Facts, k: string): number {
  if (typeof f[k] !== "number") return invalid();
  return f[k] as number;
}
const FORBIDDEN = new Set([
  "insert", "update", "delete", "drop", "create",
  "alter", "replace", "vacuum", "attach", "detach",
  "pragma", "reindex", "analyze", "trun" + "cate",
  "grant", "revoke",
]);
const MAX_ROWS_CAP = 1000;

function queryGate(f: Facts): Record<string, unknown> {
  // SQL gate, old order: empty, multi-statement,
  // empty words, explain unwrapping, head,
  // forbidden keyword, WITH..SELECT.
  if (bool(f, "sql_blank")) {
    return fail("sql_empty", "SQL 为空");
  }
  if (bool(f, "multi_statement")) {
    return fail("multi_statement", "只许单条语句");
  }
  const rawWords = f["words"];
  if (!Array.isArray(rawWords) ||
      rawWords.some((w) => typeof w !== "string")) {
    return invalid();
  }
  let words = rawWords as string[];
  let offset = 0;
  if (words.length === 0) {
    return fail("sql_empty", "SQL 为空");
  }
  if (words[0] === "explain") {
    words = words.slice(1); offset += 1;
    if (words.length && words[0] === "query") {
      words = words.slice(1); offset += 1;
      if (words.length && words[0] === "plan") {
        words = words.slice(1); offset += 1;
      }
    }
  }
  const head = words.length ? words[0] : "";
  if (head !== "select" && head !== "with") {
    return fail("read_only",
      `只许只读查询（SELECT），拒绝: (word ${offset})`,
      { index: offset });
  }
  for (let i = 0; i < words.length; i++) {
    if (FORBIDDEN.has(words[i])) {
      return fail("forbidden_keyword",
        `只读守卫拒绝关键字: (word ${offset + i})`,
        { index: offset + i });
    }
  }
  if (head === "with" && !words.includes("select")) {
    return fail("with_must_select",
      "WITH 必须以 SELECT 结尾");
  }
  // Space gate, then path containment, then file.
  if (bool(f, "space_blank") || bool(f, "space_slash") ||
      bool(f, "space_backslash") || bool(f, "space_dot")) {
    return fail("space_invalid", "space_id 不合规");
  }
  if (!bool(f, "path_contained")) {
    return fail("path_escape",
      "数据库路径超出本 Space 目录（跨 Space 拒绝）");
  }
  if (!bool(f, "is_file")) {
    return fail("db_missing", "数据库文件不存在");
  }
  // Clamps: cap in [1,1000], timeout floor 0.1
  // (Python max(0.1, NaN) yields 0.1).
  const rows = num(f, "max_rows");
  const cap = Math.max(1, Math.min(rows, MAX_ROWS_CAP));
  const timeout = num(f, "timeout_s");
  const timeoutS = Number.isNaN(timeout)
    ? 0.1 : Math.max(0.1, timeout);
  return { cap, timeout_s: timeoutS };
}

function resultGate(f: Facts): Record<string, unknown> {
  const fetched = num(f, "fetched");
  const cap = num(f, "cap");
  return {
    truncated: fetched > cap,
    row_count: Math.min(fetched, cap),
  };
}

export interface DbGuardRequest {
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
const METHODS = new Set(["query_gate", "result_gate"]);
export function dispatchDbGuard(
  request: DbGuardRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.db_guard_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown db guard method: ${String(request.method)}`);
  }
  return request.method === "query_gate"
    ? queryGate(params) : resultGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as DbGuardRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchDbGuard(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
