// Ingest job judgement core: the deterministic
// verdicts behind the knowledge ingest job surface
// (_classify_ingest_error / _friendly_ingest_error /
// _Job.progress_percent / _max_queued_jobs in
// src/knowledge/ingest_jobs.py, production callers
// IngestJobManager failure recording, _Job.snapshot
// progress and the queue limit in __init__) -- which
// stable error code an exception maps to (business
// code, ENOSPC disk-full, type-name token service-
// unavailable, extraction failure, OSError fallback,
// generic failure) and whether its user message is
// the known-code text or the generic fallback, the
// determinate progress percent (succeeded 100, paged
// two-phase, chunk, capped at 99.0, Python round to
// one place, else 0.0), and the queued-jobs limit
// (env value parsed and clamped to at least 1, else
// the default 32). The former Python judgement in
// src/knowledge/ingest_jobs.py is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python probes in the old order (code
// getattr / str isinstance / strip, OSError
// isinstance / errno getattr / ENOSPC equality,
// type-name lower + token containment, ExtractionError
// isinstance, OSError isinstance / errno again;
// status equality, page/chunk count gates; env read /
// strip / int parse attempt) and extracts typed facts
// only. Exception text, the business code text, the
// user message text and the raw env text never cross
// IPC; they stay Python data-plane values, refilled
// locally per this verdict. A core outage fails
// closed: no verdict is fabricated.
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
// Python probe execution stays Python; only typed
// facts enter IPC. Quirks preserved: a non-empty
// stripped business code wins over every type rule
// and keeps its own text locally (known-code message
// only when that text is a registered code), ENOSPC
// is checked before the type-name tokens, the token
// rule beats ExtractionError, the trailing OSError
// rule re-reads errno, progress is capped at 99.0
// until succeeded (100.0) with Python half-even
// rounding to one place and paged jobs counting two
// phases, and an empty or unparseable queue-limit
// env value falls back to 32 while a parsed value
// is clamped to at least 1. Unknown methods, phases,
// inconsistent phases and non-boolean / non-numeric
// facts are refused, never faked as a verdict.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: ingest jobs span Spaces, so calls travel
// under the global_legacy envelope; a payload
// claiming a Space must claim the envelope Space.
// The job's own space id never crosses IPC.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IngestJobCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IngestJobCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IngestJobCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts",
    `ingest job fact ${fact} is not valid`);
}

function boolFact(
  params: Record<string, unknown>,
  fact: string,
  expected?: boolean,
): boolean {
  const value = params[fact];
  if (typeof value !== "boolean") return badFacts(fact);
  if (expected !== undefined && value !== expected) {
    return badFacts(fact);
  }
  return value;
}

function numFact(
  params: Record<string, unknown>,
  fact: string,
): number {
  const value = params[fact];
  if (typeof value === "boolean") return value ? 1 : 0;
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return badFacts(fact);
  }
  return value;
}

// Python round(value, digits): round-half-even on the
// exact binary value, nearest double to the result
// (same form as survey-analysis-judgement.ts).
function pyRound(value: number, digits: number): number {
  if (!Number.isFinite(value) || value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const rawExp = Number((bits >> 52n) & 0x7ffn);
  let mantissa = bits & ((1n << 52n) - 1n);
  let exp: number;
  if (rawExp === 0) {
    exp = -1074;
  } else {
    mantissa |= 1n << 52n;
    exp = rawExp - 1075;
  }
  let numerator = mantissa * 5n ** BigInt(digits);
  let denominator = 1n;
  const shift = exp + digits;
  if (shift >= 0) {
    numerator <<= BigInt(shift);
  } else {
    denominator <<= BigInt(-shift);
  }
  let quotient = numerator / denominator;
  const remainder = numerator % denominator;
  const twice = remainder * 2n;
  if (twice > denominator
      || (twice === denominator && quotient % 2n === 1n)) {
    quotient += 1n;
  }
  if (quotient === 0n) return sign < 0n ? -0 : 0;
  return Number(`${sign * quotient}e-${digits}`);
}

function judgeClassify(params: Record<string, unknown>): Verdict {
  if (params.phase === "code") {
    boolFact(params, "code_taken", true);
    const known = boolFact(params, "message_known");
    return {
      outcome: "code",
      code: null,
      message: known ? "known" : "fallback",
    };
  }
  if (params.phase === "enospc") {
    boolFact(params, "code_taken", false);
    boolFact(params, "enospc_taken", true);
    return { outcome: "fixed", code: "disk_full", message: "known" };
  }
  if (params.phase === "name_token") {
    boolFact(params, "code_taken", false);
    boolFact(params, "enospc_taken", false);
    boolFact(params, "name_token_taken", true);
    return {
      outcome: "fixed",
      code: "service_unavailable",
      message: "known",
    };
  }
  if (params.phase === "extraction") {
    boolFact(params, "code_taken", false);
    boolFact(params, "enospc_taken", false);
    boolFact(params, "name_token_taken", false);
    boolFact(params, "extraction_taken", true);
    return {
      outcome: "fixed",
      code: "extraction_failed",
      message: "known",
    };
  }
  if (params.phase === "oserror") {
    boolFact(params, "code_taken", false);
    boolFact(params, "enospc_taken", false);
    boolFact(params, "name_token_taken", false);
    boolFact(params, "extraction_taken", false);
    boolFact(params, "oserror_taken", true);
    const enospc = boolFact(params, "errno_is_enospc");
    return {
      outcome: "fixed",
      code: enospc ? "disk_full" : "service_unavailable",
      message: "known",
    };
  }
  if (params.phase === "fallback") {
    boolFact(params, "code_taken", false);
    boolFact(params, "enospc_taken", false);
    boolFact(params, "name_token_taken", false);
    boolFact(params, "extraction_taken", false);
    boolFact(params, "oserror_taken", false);
    return { outcome: "fixed", code: "ingest_failed", message: "known" };
  }
  return fail(
    "unknown_phase",
    `unknown ingest job classify phase: ${String(params.phase)}`);
}

function percentText(value: number): string {
  if (Object.is(value, -0)) return "-0.0";
  return String(value);
}

function judgeProgress(params: Record<string, unknown>): Verdict {
  if (params.phase === "succeeded") {
    boolFact(params, "status_succeeded", true);
    return { percent_text: percentText(100.0) };
  }
  if (params.phase === "paged") {
    boolFact(params, "status_succeeded", false);
    const totalPages = numFact(params, "total_pages");
    const done = numFact(params, "extracted_pages")
      + numFact(params, "embedded_pages");
    if (totalPages === 0) return { zero_division: true };
    const percent = done * 100.0 / (2 * totalPages);
    return {
      percent_text: percentText(pyRound(Math.min(percent, 99.0), 1)),
    };
  }
  if (params.phase === "chunked") {
    boolFact(params, "status_succeeded", false);
    const totalPages = numFact(params, "total_pages");
    if (totalPages > 0) return badFacts("total_pages");
    const totalChunks = numFact(params, "total_chunks");
    const processed = numFact(params, "processed_chunks");
    if (totalChunks === 0) return { zero_division: true };
    const percent = processed * 100.0
      / totalChunks;
    return {
      percent_text: percentText(pyRound(Math.min(percent, 99.0), 1)),
    };
  }
  if (params.phase === "idle") {
    boolFact(params, "status_succeeded", false);
    const totalPages = numFact(params, "total_pages");
    if (totalPages > 0) return badFacts("total_pages");
    const totalChunks = numFact(params, "total_chunks");
    if (totalChunks > 0) return badFacts("total_chunks");
    return { percent_text: percentText(0.0) };
  }
  return fail(
    "unknown_phase",
    `unknown ingest job progress phase: ${String(params.phase)}`);
}

function judgeQueueLimit(params: Record<string, unknown>): Verdict {
  const rawEmpty = boolFact(params, "raw_empty");
  if (rawEmpty) return { limit_text: "32" };
  const parseOk = boolFact(params, "parse_ok");
  if (!parseOk) return { limit_text: "32" };
  const valueText = params.value_text;
  if (typeof valueText !== "string"
      || !/^-?\d+$/.test(valueText)) {
    return badFacts("value_text");
  }
  const value = BigInt(valueText);
  return { limit_text: (value < 1n ? 1n : value).toString() };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "classify") return judgeClassify(params);
  if (method === "progress") return judgeProgress(params);
  if (method === "queue_limit") return judgeQueueLimit(params);
  return fail(
    "unknown_method",
    `unknown ingest job method: ${method}`);
}

export interface IngestJobRequest {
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

export function dispatchIngestJob(
  request: IngestJobRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ingest_job_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IngestJobRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIngestJob(request),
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
