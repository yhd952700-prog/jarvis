// Opportunity / risk radar assessment judgement core: series
// verdict (favourable / adverse trend with outlier-or-confidence
// gate, latest-outlier watch), schedule interval-overlap pairs,
// file disappearance / change / event verdict, and goal
// overdue/stalled conversion filter. Deterministic judgement
// only: this core reads no files and stores nothing -- Python
// keeps the signal ledger, fingerprinting, forecast / z-score
// cores, finding construction and plan text as single truth.
// Signal labels, Space ids, goal ids, file paths and user
// content never cross IPC: Python sends only integer codes
// (kind / favourable / trend / goal verdict), interval indices
// with epoch facts, flags and the confidence number, never a
// name, an id, user content or a credential.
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
// the deleted Python judgement in src/ai/opportunity_radar.py):
// - The verdict contracts are JARVIS's own judgement, moved
//   here verbatim so the radar has ONE authority; the Python
//   copies are deleted. Quirks preserved: a series under 3
//   samples yields no finding, an unknown favourable / trend
//   code matches neither direction (watch only on a latest
//   outlier), schedule overlap is strict (touching intervals
//   do not conflict) with pairs enumerated in start-sorted
//   order, a vanished file outranks a change which outranks a
//   bare event hint, and only overdue / stalled goals convert.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-integer
//   codes / indices, non-finite epoch / confidence numbers and
//   non-boolean flags are refused (that shaping stays
//   Python-side, the judgement refuses anything else).
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Signal calls travel under the signal's
//   own Space; goal conversion has no single Space and travels
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: the assessment
//   raises and the scan records an error finding -- no verdict
//   is fabricated locally and no Python fallback decision path
//   runs when the core is down. Plans only ever prepare; the
//   requires_approval flag is part of the judgement and the
//   approval boundary is never bypassed here.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class RadarAssessmentCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "RadarAssessmentCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new RadarAssessmentCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function code(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return fail("radar_assessment_invalid", `${name} must be a code`);
  }
  return value;
}

function num(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail("radar_assessment_invalid", `${name} must be a finite number`);
  }
  return value;
}

function flag(value: unknown, name: string): boolean {
  if (typeof value !== "boolean") {
    return fail("radar_assessment_invalid", `${name} must be a boolean`);
  }
  return value;
}

function rows(value: unknown, name: string): Obj[] {
  if (!Array.isArray(value)) {
    return fail("radar_assessment_invalid", `${name} must be a list`);
  }
  return value.map((item) => asObj(item));
}

// Verdict codes: -1 none, 0 opportunity, 1 risk, 2 watch.
// Plan codes are per-method; Python owns the plan text.
function series(params: Obj): Record<string, unknown> {
  const sampleCount = code(params.sample_count, "sample_count");
  const kind = code(params.kind_code, "kind_code"); // 0 price, 1 inventory
  const favourable = code(params.favourable_code, "favourable_code"); // 0 down, 1 up, 2 other
  const trend = code(params.trend_code, "trend_code"); // 0 decreasing, 1 increasing, 2 other
  const confidence = num(params.confidence, "confidence");
  const latestOutlier = flag(params.latest_outlier, "latest_outlier");
  if (sampleCount < 3) {
    return { verdict_code: -1, plan_code: -1, requires_approval: false };
  }
  const movingFavourable =
    (trend === 0 && favourable === 0) || (trend === 1 && favourable === 1);
  const movingAdverse =
    (trend === 1 && favourable === 0) || (trend === 0 && favourable === 1);
  const gated = latestOutlier || confidence >= 0.3;
  if (movingFavourable && gated) {
    return { verdict_code: 0, plan_code: 0, requires_approval: true };
  }
  if (movingAdverse && gated) {
    return {
      verdict_code: 1,
      plan_code: kind === 1 ? 1 : 2,
      requires_approval: true,
    };
  }
  if (latestOutlier) {
    return { verdict_code: 2, plan_code: 3, requires_approval: false };
  }
  return { verdict_code: -1, plan_code: -1, requires_approval: false };
}

function schedule(params: Obj): Record<string, unknown> {
  const intervals = rows(params.intervals, "intervals").map((row) => ({
    index: code(row.index, "intervals.index"),
    start: num(row.start_ts, "intervals.start_ts"),
    end: num(row.end_ts, "intervals.end_ts"),
  }));
  // Stable sort by start, exactly the deleted Python ordering.
  const sorted = [...intervals].sort((a, b) => a.start - b.start);
  const pairs: number[][] = [];
  for (let i = 0; i < sorted.length; i += 1) {
    const left = sorted[i];
    for (let j = i + 1; j < sorted.length; j += 1) {
      const right = sorted[j];
      if (right.start >= left.end) break;
      pairs.push([left.index, right.index]);
    }
  }
  return { pairs };
}

function file(params: Obj): Record<string, unknown> {
  const baselinePresent = flag(params.baseline_present, "baseline_present");
  const currentPresent = flag(params.current_present, "current_present");
  const fingerprintEqual = flag(params.fingerprint_equal, "fingerprint_equal");
  const hinted = flag(params.hinted, "hinted");
  if (!currentPresent && baselinePresent) {
    return { verdict_code: 1, plan_code: 0, requires_approval: false };
  }
  if (baselinePresent && currentPresent && !fingerprintEqual) {
    return { verdict_code: 2, plan_code: 1, requires_approval: true };
  }
  if (hinted) {
    return { verdict_code: 2, plan_code: 2, requires_approval: false };
  }
  return { verdict_code: -1, plan_code: -1, requires_approval: false };
}

function goals(params: Obj): Record<string, unknown> {
  const entries = rows(params.entries, "entries");
  const converted: Record<string, unknown>[] = [];
  for (const entry of entries) {
    const index = code(entry.index, "entries.index");
    const verdict = code(entry.verdict_code, "entries.verdict_code");
    // 0 overdue, 1 stalled convert; anything else is not a finding.
    if (verdict === 0 || verdict === 1) {
      converted.push({ index, verdict_code: verdict });
    }
  }
  return { converted };
}

export interface RadarAssessmentRequest {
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

export function dispatchRadarAssessment(
  request: RadarAssessmentRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.radar_assessment_space_id);
  switch (request.method) {
    case "series":
      return series(params);
    case "schedule":
      return schedule(params);
    case "file":
      return file(params);
    case "goals":
      return goals(params);
    default:
      return fail(
        "unknown_method",
        `unknown radar assessment method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RadarAssessmentRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRadarAssessment(request),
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
