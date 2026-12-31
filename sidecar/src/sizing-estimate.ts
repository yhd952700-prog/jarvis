// Sizing estimate judgement core: audit-chain capacity
// projection (total events, storage bytes with SQLite overhead,
// sustained events/sec, usable ceiling, single-writer bottleneck
// verdict). Deterministic judgement only: this core reads no
// files and stores nothing -- Python keeps the benchmark harness
// (append/verify measurement against caller-supplied DBs) and the
// CLI surface as single truth. Only numeric facts cross IPC:
// event rates, retention, byte size, measured ceiling and safety
// margin -- never a name, an id, user content or a credential.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/benchmarks/sizing.py):
// - The projection contracts are JARVIS's own judgement, moved
//   here verbatim so the estimate has ONE authority; the Python
//   copy is deleted. Quirks preserved: storage overhead is a
//   flat 2x, the bottleneck verdict is sustained eps strictly
//   above ceiling * safety_margin (equality is not a
//   bottleneck), and safety_margin has no range check (a margin
//   above 1 or below 0 projects exactly as the old formula did).
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-integer
//   counts, non-finite ceiling/margin and non-positive inputs
//   are refused with the old ValueError messages.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls have no single Space and travel
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: the estimate
//   raises -- no projection is fabricated locally and no Python
//   fallback decision path runs when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class SizingEstimateCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "SizingEstimateCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new SizingEstimateCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function intValue(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("sizing_invalid", `${name} must be an integer`);
  }
  return value;
}

function finiteValue(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail("sizing_invalid", `${name} must be a finite number`);
  }
  return value;
}

function estimate(params: Obj): Record<string, unknown> {
  const eventsPerDay = intValue(params.events_per_day, "events_per_day");
  const retentionDays = intValue(params.retention_days, "retention_days");
  const avgEventBytes = intValue(params.avg_event_bytes, "avg_event_bytes");
  const ceiling = finiteValue(
    params.ceiling_events_per_sec,
    "ceiling_events_per_sec",
  );
  const safetyMargin = finiteValue(params.safety_margin, "safety_margin");
  if (eventsPerDay <= 0 || retentionDays <= 0 || avgEventBytes <= 0) {
    return fail(
      "sizing_invalid",
      "events_per_day/retention_days/avg_event_bytes must be > 0",
    );
  }
  if (ceiling <= 0) {
    return fail(
      "sizing_invalid",
      "ceiling_events_per_sec must be > 0",
    );
  }
  const totalEvents = eventsPerDay * retentionDays;
  const storageBytes = totalEvents * avgEventBytes;
  // SQLite row + index overhead is typically ~1.5-2x raw payload.
  const storageBytesWithOverhead = storageBytes * 2.0;
  const sustainedEps = eventsPerDay / 86400.0;
  const usableCeiling = ceiling * safetyMargin;
  const bottleneck = sustainedEps > usableCeiling;
  return {
    total_events: totalEvents,
    storage_bytes: storageBytes,
    storage_bytes_with_overhead: storageBytesWithOverhead,
    sustained_events_per_sec: sustainedEps,
    usable_ceiling_events_per_sec: usableCeiling,
    single_writer_bottleneck: bottleneck,
  };
}

export interface SizingEstimateRequest {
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

export function dispatchSizingEstimate(
  request: SizingEstimateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.sizing_estimate_space_id);
  switch (request.method) {
    case "estimate":
      return estimate(params);
    default:
      return fail(
        "unknown_method",
        `unknown sizing estimate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SizingEstimateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSizingEstimate(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
