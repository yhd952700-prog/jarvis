// File-tool judgement core: the deterministic
// verdicts behind FileTool._execute and
// FileTool._safe_resolve in src/ai/tools/builtin.py
// -- the path-escape gate selection, the operation
// dispatch order (read, write, append, list,
// exists, delete, else unknown), the per-operation
// gates with their error selection (read is-file
// and size-over-max_size, write/append queue
// outcome, list exists/is-dir, delete
// exists/is-file/is-dir/empty), the exists triple
// probe form, and the list entry type/size form.
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (operation equality, filesystem state, queue
// outcome, entry state) and the filesystem
// execution as the data plane, passing typed facts
// only (equality/probe booleans, exact numeric
// facts for the size comparison, probe error
// sources); the path and file content never
// cross, the error text is refilled locally from
// the verdict returned here. A probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. A core
// outage fails closed and no file verdict is
// fabricated. Cold path only: one judgement per
// tool operation phase, never a per-row loop
// (list entries are judged in one batch).
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own file
// tool contract, moved here verbatim. Quirks
// preserved: the path-escape gate runs before
// dispatch, so an escaping path beats an unknown
// operation; operation matching is exact and
// case-sensitive in the old elif order, so "READ"
// is unknown; read checks is-file before size
// and size strictly greater than max_size
// rejects (equal passes); write/append share the
// queue outcome gate; list checks exists before
// is-dir; exists probes exists() three times
// (once per result field, each ternary gated on
// its own fresh probe); delete of a missing path
// reports deleted false, delete of a path that
// is neither file nor directory reports deleted
// true without removing anything, and a
// non-empty directory rejects; list entries are
// "directory" iff is_dir() else "file", with size
// present iff is_file() (both probed per entry,
// in that order). Narrowing registered:
// non-standard operands (evil operation equality
// / filesystem probes / queue outcome / entry
// probes, and a size/max_size comparison whose
// operands are not exact int/bool/float) keep
// their Python probes locally in the old order
// and this core selects the error source /
// verdict for the extracted facts; exact
// int/bool/float operands cross as typed facts
// (decimal string / IEEE-754 bits) and the
// comparison itself is exact BigInt arithmetic
// here, matching Python int/float comparison
// including NaN, infinities and huge ints.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class FileToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "FileToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new FileToolCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

const OPERATIONS = ["read", "write", "append", "list", "exists", "delete"];

function resolveGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) {
    return params.is_value_error === true
      ? { action: "escape" }
      : raiseSource(params.error_source);
  }
  return { action: "proceed" };
}

function dispatchOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const eq = Array.isArray(params.eq) ? params.eq : [];
  for (let i = 0; i < OPERATIONS.length; i += 1) {
    if (eq[i] === true) return { action: OPERATIONS[i] };
  }
  return { action: "unknown" };
}

// Exact numeric fact: {kind:"int", value:"<decimal>"}
// or {kind:"float", bits:"<16 hex digits>"}.
type Exact =
  | { kind: "nan" }
  | { kind: "inf"; sign: number }
  | { kind: "finite"; num: bigint; exp: number };

function exactOf(fact: unknown): Exact {
  const obj = asObj(fact);
  if (obj.kind === "int") {
    return { kind: "finite", num: BigInt(String(obj.value)), exp: 0 };
  }
  const bits = BigInt(`0x${String(obj.bits)}`);
  const sign = (bits >> 63n) === 1n ? -1 : 1;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  if (expBits === 0x7ff) {
    return frac !== 0n ? { kind: "nan" } : { kind: "inf", sign };
  }
  if (expBits === 0) {
    return { kind: "finite", num: BigInt(sign) * frac, exp: -1074 };
  }
  return {
    kind: "finite",
    num: BigInt(sign) * (frac + (1n << 52n)),
    exp: expBits - 1075,
  };
}

// Python ``a > b`` for exact int/float operands.
function exactGreater(aFact: unknown, bFact: unknown): boolean {
  const a = exactOf(aFact);
  const b = exactOf(bFact);
  if (a.kind === "nan" || b.kind === "nan") return false;
  if (a.kind === "inf") return a.sign > 0 && !(b.kind === "inf" && b.sign > 0);
  if (b.kind === "inf") return b.sign < 0;
  const minExp = Math.min(a.exp, b.exp);
  const left = a.num << BigInt(a.exp - minExp);
  const right = b.num << BigInt(b.exp - minExp);
  return left > right;
}

function readGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.is_file !== true) return { action: "not_found" };
  const over =
    params.over_local !== undefined
      ? params.over_local === true
      : exactGreater(params.size, params.max_size);
  return over ? { action: "too_big" } : { action: "proceed" };
}

function writeOutcomeOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.ok === true ? { action: "proceed" } : { action: "timeout" };
}

function listGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.exists !== true) return { action: "not_found" };
  if (params.is_dir !== true) return { action: "not_dir" };
  return { action: "proceed" };
}

function listEntriesOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const entries = Array.isArray(params.entries) ? params.entries : [];
  return {
    action: "entries",
    forms: entries.map((entry) => {
      const obj = asObj(entry);
      return {
        type: obj.is_dir === true ? "directory" : "file",
        has_size: obj.is_file === true,
      };
    }),
  };
}

function existsGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  // The old dict refilled the raw probe values and
  // never truthiness-probed them; this core selects
  // only which form each field takes (raw probe
  // value vs literal false), gated on each fresh
  // exists() probe exactly as the old ternaries did.
  return {
    action: "exists",
    file_form: params.file_probe === true,
    dir_form: params.dir_probe === true,
  };
}

function deleteGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.exists !== true) return { action: "missing" };
  if (params.is_file === true) return { action: "unlink" };
  if (params.is_dir === true) {
    return params.empty === true
      ? { action: "rmdir" }
      : { action: "non_empty" };
  }
  return { action: "noop_deleted" };
}

export interface FileToolRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchFileTool(
  request: FileToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.file_tool_space_id);
  switch (request.method) {
    case "file_tool_judgement":
      switch (params.phase) {
        case "resolve_gate":
          return resolveGateOp(params);
        case "dispatch":
          return dispatchOp(params);
        case "read_gate":
          return readGateOp(params);
        case "write_outcome":
          return writeOutcomeOp(params);
        case "list_gate":
          return listGateOp(params);
        case "list_entries":
          return listEntriesOp(params);
        case "exists_gate":
          return existsGateOp(params);
        case "delete_gate":
          return deleteGateOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown file tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown file tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as FileToolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchFileTool(request) }),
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
