// Ops guard core: the ops-console owner-clean guard,
// drilldown export-format choice and batch-merge
// judgement (owner_clean: first forbidden developer-metric
// key in DFS pre-order, dict key checked before its value,
// only dict/list traversed; export_format: str(fmt).lower()
// == "csv" chooses CSV, everything else JSON; batch:
// max(1, int(max_batch)) clamp, flush when the queue
// reaches max_batch, empty flush is a no-op, caller must
// return exactly one result per prompt) as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps the payload, drilldown rows, prompt queue
// and caller as single truth and passes typed facts only:
// identity-encoded payload key codes with the forbidden
// key codes, the system format string, and queue/result
// counts with the int(max_batch) conversion outcome.
// Payload keys/values, prompts, results and credentials
// never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/ops_console.py assert_owner_clean /
// export_drilldown / BatchMerger):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: tuples
//   and other non-dict/list payloads are never
//   traversed, a forbidden key is reported before any
//   forbidden key inside its own value, the format
//   string is not stripped (" csv" is JSON), max_batch
//   clamps to at least 1 with arbitrary-precision int
//   values kept exact, and a batch flush clears the
//   queue before the caller runs (Python adapter).
//   Conversion failures report the Python error name.
// - Fact encoding is Python-side shape conversion only:
//   payload structure becomes a typed node tree with
//   str(key) identity-encoded to codes (entry ids keep
//   the original key for the error message Python-side),
//   fmt crosses as its str() form, and int(max_batch)
//   outcomes (decimal value or error name) are captured;
//   which outcome applies is judged only here. Custom
//   objects with side-effecting __str__/__int__, dict
//   subclasses with overridden items(), and cyclic
//   payloads (the adapter encoding pass recurses like
//   the old judgement) are outside the typed surface.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing (the ops console is for the local
//   owner). Sidecar unavailable fails closed in Python:
//   the call raises, no clean verdict, export or batch
//   decision is fabricated. Payload rendering, CSV/JSON
//   rendering, the prompt queue and the caller stay
//   Python over this verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class OpsGuardCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OpsGuardCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OpsGuardCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function ownerClean(params: Obj): Record<string, unknown> {
  const forbidden = new Set(
    (Array.isArray(params.forbidden_codes) ? params.forbidden_codes : [])
      .filter((code): code is number => typeof code === "number"),
  );
  // Iterative DFS pre-order: dict entry key checked before
  // its value, list items in order; first forbidden wins.
  const stack: unknown[] = [params.root];
  while (stack.length > 0) {
    const node = asObj(stack.pop());
    if (node.kind === "dict") {
      const entries = Array.isArray(node.entries) ? node.entries : [];
      // Push a marker-free expansion: process entries in
      // order by pushing reversed entry nodes; each entry
      // node checks its key, then expands its value.
      for (let i = entries.length - 1; i >= 0; i -= 1) {
        stack.push({ kind: "entry", entry: entries[i] });
      }
    } else if (node.kind === "entry") {
      const entry = asObj(node.entry);
      if (
        typeof entry.key_code === "number" &&
        forbidden.has(entry.key_code)
      ) {
        return {
          forbidden_entry:
            typeof entry.id === "number" ? entry.id : null,
          error: null,
        };
      }
      stack.push(entry.value);
    } else if (node.kind === "list") {
      const items = Array.isArray(node.items) ? node.items : [];
      for (let i = items.length - 1; i >= 0; i -= 1) {
        stack.push(items[i]);
      }
    }
    // kind "other" (and anything unknown): never traversed.
  }
  return { forbidden_entry: null, error: null };
}

function exportFormat(params: Obj): Record<string, unknown> {
  const text = typeof params.fmt_text === "string" ? params.fmt_text : "";
  if (text.toLowerCase() === "csv") {
    return { format: "csv", content_type: "text/csv", error: null };
  }
  return {
    format: "json",
    content_type: "application/json",
    error: null,
  };
}

function batchInit(params: Obj): Record<string, unknown> {
  const fact = asObj(params.max_batch);
  if (typeof fact.error === "string") {
    return { max_batch: null, error: fact.error };
  }
  let value: bigint;
  try {
    value = BigInt(typeof fact.value === "string" ? fact.value : "0");
  } catch {
    return { max_batch: null, error: "ValueError" };
  }
  const clamped = value < 1n ? 1n : value;
  return { max_batch: clamped.toString(), error: null };
}

function countOf(raw: unknown): number {
  return typeof raw === "number" && Number.isFinite(raw) ? raw : 0;
}

function batchAdd(params: Obj): Record<string, unknown> {
  let maxBatch: bigint;
  try {
    maxBatch = BigInt(
      typeof params.max_batch === "string" ? params.max_batch : "1",
    );
  } catch {
    maxBatch = 1n;
  }
  return {
    flush: BigInt(Math.trunc(countOf(params.queue_len))) >= maxBatch,
    error: null,
  };
}

function batchFlush(params: Obj): Record<string, unknown> {
  const queueLen = Math.trunc(countOf(params.queue_len));
  return { empty: queueLen === 0, batch_size: queueLen, error: null };
}

function batchValidate(params: Obj): Record<string, unknown> {
  return {
    ok:
      Math.trunc(countOf(params.batch_size)) ===
      Math.trunc(countOf(params.result_count)),
    error: null,
  };
}

export interface OpsGuardRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchOpsGuard(
  request: OpsGuardRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ops_guard_space_id);
  switch (request.method) {
    case "owner_clean":
      return ownerClean(params);
    case "export_format":
      return exportFormat(params);
    case "batch_init":
      return batchInit(params);
    case "batch_add":
      return batchAdd(params);
    case "batch_flush":
      return batchFlush(params);
    case "batch_validate":
      return batchValidate(params);
    default:
      return fail(
        "unknown_method",
        `unknown ops guard method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OpsGuardRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOpsGuard(request),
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
