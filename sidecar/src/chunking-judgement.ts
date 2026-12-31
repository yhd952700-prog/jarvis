// Batch chunking judgement core: the deterministic
// verdicts behind src/common/chunking.py --
// batch size must be a positive integer
// (bool/float/string/zero/negative refused at the
// call site, never deferred to iteration), the
// input must be an iterable record sequence
// (None/string/bytes/bytearray/non-iterable refused,
// mappings batch by key), and batches are
// consecutive with a short tail allowed and zero
// batches for empty input (None elements pass
// through). The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order, extracting typed
// facts only: kind tags, less-than-one booleans,
// probe error sources and the size integer
// string. Elements, text and records never cross
// IPC and are refilled locally; the more-itertools
// chunked execution stays Python probe/executor
// work. A core outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probes and the chunked execution stay
// Python; only their typed facts enter IPC.
// Quirks preserved: validation is immediate at
// the call site in size, input-kind, iterability
// order (an invalid size never probes the input,
// an invalid input kind never probes
// iterability), generator inputs stream lazily,
// and the plan allows a short final batch.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: batch chunking calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ChunkingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ChunkingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ChunkingCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "batch chunking error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function judgePositiveInt(
  phase: string,
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const kind = params.kind;
  if (kind !== "bool" && kind !== "int" && kind !== "other") {
    return fail(
      "bad_facts", `batch chunking ${phase} kind fact missing`);
  }
  if (kind !== "int") {
    return { action: `raise_${phase}` };
  }
  const ltOne = params.lt_one;
  if (typeof ltOne !== "boolean") {
    return fail(
      "bad_facts", `batch chunking ${phase} lt_one is not boolean`);
  }
  if (ltOne) {
    return { action: `raise_${phase}` };
  }
  return { action: "continue" };
}

function judgeItems(
  params: Record<string, unknown>,
): Verdict {
  const kind = params.kind;
  if (kind !== "none" && kind !== "str" && kind !== "bytes"
      && kind !== "bytearray" && kind !== "other") {
    return fail(
      "bad_facts", "batch chunking items kind fact missing");
  }
  if (kind !== "other") {
    return { action: "raise_items" };
  }
  return { action: "continue" };
}

function judgeIter(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const outcome = params.outcome;
  if (outcome === "type_error") {
    return { action: "raise_not_iterable" };
  }
  if (outcome !== "ok") {
    return fail(
      "bad_facts", "batch chunking iter outcome fact missing");
  }
  return { action: "continue" };
}

function judgePlan(
  params: Record<string, unknown>,
): Verdict {
  for (const key of ["size"]) {
    const text = params[key];
    // The positive-integer gate already decided in
    // the size phase via the less-than-one
    // probe; the plan only checks the integer shape
    // so a lying comparison keeps the executor's
    // legacy iteration-time error.
    if (typeof text !== "string" || !/^-?\d+$/.test(text)) {
      return fail(
        "bad_facts",
        `batch chunking ${key} fact is not an integer`);
    }
  }
  // Short tail allowed: the final batch may be
  // shorter than size and empty input yields zero
  // batches; element values (including None)
  // never decide this.
  return {
    action: "plan",
    size: params.size,
    short_tail_allowed: true,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "chunking") {
    return fail(
      "unknown_method",
      `unknown batch chunking method: ${method}`);
  }
  switch (params.phase) {
    case "size":
      return judgePositiveInt(String(params.phase), params);
    case "items":
      return judgeItems(params);
    case "iter":
      return judgeIter(params);
    case "plan":
      return judgePlan(params);
    default:
      return fail(
        "unknown_phase",
        `unknown batch chunking phase: ${String(params.phase)}`);
  }
}

export interface ChunkingRequest {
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

export function dispatchChunking(
  request: ChunkingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.chunking_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ChunkingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchChunking(request),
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
