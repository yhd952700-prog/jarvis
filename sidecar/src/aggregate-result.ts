// Aggregate result core: the orchestration aggregate
// judgement (per-task completed / cancelled-skipped /
// failed status, outcome counts, overall completed /
// failed / partial verdict, per-label and total usage
// int() conversion, old weird-type error order) as a
// deterministic unit plan. This core stores nothing and
// reads nothing -- Python keeps the task records, goal
// text, outputs, errors, model names and the by_label
// table as single truth and passes typed facts only:
// completed/cancelled booleans, metadata/label/usage
// shape and error markers, numeric kind/value facts.
// Verdict statuses and usage integers (as decimal text,
// exact beyond 2^53) map back locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/orchestration.py aggregate): the rules are
// JARVIS's own judgement, moved here verbatim so the
// aggregate verdict has ONE authority; the Python copy
// is deleted. Quirks preserved: a cancelled task that
// also completed counts completed; any non-completed
// non-cancelled task counts failed whatever its status;
// zero tasks judge overall failed; completed with any
// failed/skipped judges partial; usage integers convert
// with Python int() semantics (float clipping, string
// parsing with Python whitespace/underscores/Unicode
// decimal digits, NaN ValueError, infinity
// OverflowError); the old error order is usage shape,
// per task by_label shape, status, metadata, result
// stringification, label shape, tokens_in, tokens_out,
// model, then total tokens_in/tokens_out/calls.
// Sidecar unavailable fails closed in Python: aggregate
// refuses instead of fabricating an outcome.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// aggregate judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AggregateResultCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AggregateResultCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AggregateResultCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map((v) => asObj(v)) : [];
}

function asStr(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function asBool(value: unknown): boolean {
  return value === true;
}

// Python str.strip() whitespace set (str.isspace).
const PY_WS = new Set([
  "\t", "\n", "\v", "\f", "\r", " ", "\x1c", "\x1d", "\x1e", "\x1f",
  "\x85", "\xa0", "\u1680", "\u2000", "\u2001", "\u2002", "\u2003",
  "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

function pyStrip(text: string): string {
  const chars = [...text];
  let start = 0;
  let end = chars.length;
  while (start < end && PY_WS.has(chars[start])) start++;
  while (end > start && PY_WS.has(chars[end - 1])) end--;
  return chars.slice(start, end).join("");
}

class OldError extends Error {
  code: string;
  taskIndex: number;
  constructor(code: string, taskIndex: number) {
    super(code);
    this.code = code;
    this.taskIndex = taskIndex;
  }
}

// Unicode decimal-digit (Nd) block starts; within a block
// the digit value is (codePoint - start) % 10. Python
// int(str) accepts any Nd digit.
const ND_STARTS = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66,
  0xbe6, 0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040,
  0x1090, 0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50,
  0x1bb0, 0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0,
  0xaa50, 0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0,
  0x11136, 0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0,
  0x11730, 0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50,
  0x16a60, 0x16ac0, 0x16b50, 0x1d7ce, 0x1e140, 0x1e2f0, 0x1e4f0,
  0x1e950, 0x1fbf0,
];

function ndDigit(ch: string): number {
  const cp = ch.codePointAt(0) ?? -1;
  for (const start of ND_STARTS) {
    const len = start === 0x1d7ce ? 50 : 10;
    if (cp >= start && cp < start + len) return (cp - start) % 10;
  }
  return -1;
}

// Python int(str): stripped, optional sign, Nd digits with
// single underscores between digits.
function pyIntString(text: string, taskIndex: number): bigint {
  const chars = [...pyStrip(text)];
  let i = 0;
  let negative = false;
  if (chars[i] === "+" || chars[i] === "-") {
    negative = chars[i] === "-";
    i++;
  }
  let value = 0n;
  let digits = 0;
  let prevDigit = false;
  for (; i < chars.length; i++) {
    const ch = chars[i];
    if (ch === "_") {
      if (!prevDigit) throw new OldError("value", taskIndex);
      prevDigit = false;
      continue;
    }
    const digit = ndDigit(ch);
    if (digit < 0) throw new OldError("value", taskIndex);
    value = value * 10n + BigInt(digit);
    digits++;
    prevDigit = true;
  }
  if (digits === 0 || !prevDigit) throw new OldError("value", taskIndex);
  return negative ? -value : value;
}

// Python float(text) for a repr/fact string.
function pyFloatText(text: string, taskIndex: number): number {
  const cleaned = pyStrip(text);
  const lower = cleaned.toLowerCase();
  if (lower === "inf" || lower === "+inf" || lower === "infinity" ||
      lower === "+infinity") return Infinity;
  if (lower === "-inf" || lower === "-infinity") return -Infinity;
  if (lower === "nan" || lower === "+nan" || lower === "-nan") return NaN;
  if (!/^[+-]?(?:[0-9](?:_?[0-9])*)?(?:\.(?:[0-9](?:_?[0-9])*)?)?(?:[eE][+-]?[0-9](?:_?[0-9])*)?$/.test(cleaned) ||
      !/[0-9]/.test(cleaned)) {
    throw new OldError("value", taskIndex);
  }
  return Number(cleaned.replace(/_/g, ""));
}

// Python int(value) over a typed fact; BigInt keeps exact
// integers beyond 2^53.
function pyIntFact(fact: Obj, taskIndex: number): bigint {
  const kind = asStr(fact.kind);
  const text = asStr(fact.text);
  if (kind === "error") throw new OldError(text || "type", taskIndex);
  if (kind === "int") {
    try {
      return BigInt(text);
    } catch {
      throw new OldError("value", taskIndex);
    }
  }
  if (kind === "float") {
    const value = pyFloatText(text, taskIndex);
    if (Number.isNaN(value)) throw new OldError("value", taskIndex);
    if (!Number.isFinite(value)) throw new OldError("overflow", taskIndex);
    return BigInt(Math.trunc(value));
  }
  if (kind === "str") return pyIntString(text, taskIndex);
  if (kind === "decimal") {
    // Decimal text from Python str(Decimal): int() clips
    // toward zero; NaN is ValueError, Infinity OverflowError.
    const lower = text.toLowerCase();
    if (lower.includes("nan")) throw new OldError("value", taskIndex);
    if (lower.includes("inf")) throw new OldError("overflow", taskIndex);
    const match = /^([+-]?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(text);
    if (!match) throw new OldError("value", taskIndex);
    const digits = BigInt(match[2] + (match[3] ?? ""));
    const scale = BigInt(match[4] ?? "0") - BigInt((match[3] ?? "").length);
    const magnitude = scale >= 0n
      ? digits * 10n ** scale
      : digits / 10n ** -scale;
    return match[1] === "-" ? -magnitude : magnitude;
  }
  if (kind === "fraction") {
    const [num, den] = text.split("/");
    try {
      return BigInt(num) / BigInt(den);
    } catch {
      throw new OldError("value", taskIndex);
    }
  }
  throw new OldError("type", taskIndex);
}

function aggregateVerdict(p: Obj): Record<string, unknown> {
  try {
    const usageError = asStr(p.usage_error);
    if (usageError) throw new OldError(usageError, -1);
    const byLabelError = asBool(p.by_label_error);
    const tasks = asArr(p.tasks);
    const items: Record<string, unknown>[] = [];
    let completed = 0;
    let failed = 0;
    let skipped = 0;
    tasks.forEach((task, index) => {
      if (byLabelError) throw new OldError("attribute", index);
      const labelLookupError = asStr(task.label_lookup_error);
      if (labelLookupError) throw new OldError(labelLookupError, index);
      const statusError = asStr(task.status_error);
      if (statusError) throw new OldError(statusError, index);
      let status: string;
      if (asBool(task.completed)) {
        status = "completed";
        completed++;
      } else {
        const metadataError = asStr(task.metadata_error);
        if (metadataError) throw new OldError(metadataError, index);
        if (asBool(task.cancelled)) {
          status = "skipped";
          skipped++;
        } else {
          status = "failed";
          failed++;
        }
      }
      const metadataError = asStr(task.metadata_error);
      if (metadataError) throw new OldError(metadataError, index);
      const resultError = asStr(task.result_error);
      if (resultError) throw new OldError(resultError, index);
      if (asBool(task.label_error)) {
        throw new OldError("attribute", index);
      }
      const tokensIn = pyIntFact(asObj(task.tokens_in), index);
      const tokensOut = pyIntFact(asObj(task.tokens_out), index);
      if (asBool(task.model_error)) {
        throw new OldError("attribute", index);
      }
      items.push({
        status,
        tokens_in: tokensIn.toString(),
        tokens_out: tokensOut.toString(),
      });
    });
    const overall = completed > 0 && failed === 0 && skipped === 0
      ? "completed"
      : completed === 0
        ? "failed"
        : "partial";
    const totals = asObj(p.totals);
    const totalIn = pyIntFact(asObj(totals.tokens_in), -1);
    const totalOut = pyIntFact(asObj(totals.tokens_out), -1);
    const calls = pyIntFact(asObj(totals.calls), -1);
    return {
      items,
      completed,
      failed,
      skipped,
      overall,
      usage_total: {
        tokens_in: totalIn.toString(),
        tokens_out: totalOut.toString(),
        calls: calls.toString(),
      },
    };
  } catch (error) {
    if (error instanceof OldError) {
      return { error: { code: error.code, task_index: error.taskIndex } };
    }
    throw error;
  }
}

export interface AggregateResultRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchAggregateResult(
  request: AggregateResultRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.aggregate_result_space_id);
  switch (request.method) {
    case "aggregate":
      return aggregateVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown aggregate result method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AggregateResultRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAggregateResult(request),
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
