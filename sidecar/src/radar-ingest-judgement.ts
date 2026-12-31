// Radar ingest validation judgement core: the
// deterministic verdict behind radar signal ingest
// (src/ai/opportunity_radar.py ingest_signal /
// _validate_interval / _require_space, gateway
// radar_api ingest) -- space non-empty, kind
// five-class set, label non-empty, favorable
// up/down set, series empty / over-500 /
// sample-valid gates, schedule empty / over-200 /
// interval dict shape, interval time-parse and
// end-after-start gates, and file path non-empty.
// This core stores nothing and reads nothing --
// Python keeps space/label/kind/file_path and
// interval label text and passes typed facts only
// (conversion/equality probe outcomes, lengths,
// sample and time-parse outcomes, interval
// comparison probe); original text never crosses
// IPC and is refilled locally. Radar ingest is a
// cold path (one admin user-triggered signal
// registration, not the approval decision / RBAC /
// credential surface; radar.assessment verdict
// judgement already lives in radar-assessment.ts);
// a core outage fails closed and no ingest verdict
// is fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/opportunity_radar.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// radar ingest validation has ONE authority; the
// Python copy is deleted. Quirks preserved: head
// order space -> kind -> label -> favorable before
// any branch gate; series sample validity is
// judged before per-value float conversion;
// interval rows are judged in order, each row
// dict -> time parse -> end-after-start -> label
// conversion. Narrowing registered: ledger
// storage, uuid and timestamps, file
// fingerprinting, the zscore (descriptive-stats
// core) and ISO-parse (python-dateutil) mature
// delegations, and finding / notification / audit
// emission stay Python; only ingest validation
// judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: radar ingest judgement travels under the
// signal's own Space envelope (empty space under
// global_legacy so this core judges the
// rejection); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RadarIngestCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RadarIngestCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RadarIngestCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

function verdict(
  error: string | null,
  code: string | null,
  index: number | null = null,
): Record<string, unknown> {
  return { error, code, index };
}

// Kind match indices mirror SIGNAL_KINDS order:
// 0 price, 1 inventory, 2 file, 3 schedule, 4 task.

function requireSpaceOp(params: Obj): Record<string, unknown> {
  const error = errOr(params.space_error);
  if (error) return verdict(error, null);
  if (params.space_nonempty !== true) {
    return verdict(null, "space_empty");
  }
  return verdict(null, null);
}

function validateOp(params: Obj): Record<string, unknown> {
  const space = requireSpaceOp(params);
  if (space.error || space.code) return space;
  const kindError = errOr(params.kind_error);
  if (kindError) return verdict(kindError, null);
  const kind = params.kind_match;
  if (typeof kind !== "number" || kind < 0 || kind > 4) {
    return verdict(null, "unknown_kind");
  }
  const labelError = errOr(params.label_error);
  if (labelError) return verdict(labelError, null);
  if (params.label_nonempty !== true) {
    return verdict(null, "label_empty");
  }
  const favorableError = errOr(params.favorable_error);
  if (favorableError) return verdict(favorableError, null);
  const favorable = params.favorable_match;
  if (typeof favorable !== "number" || favorable < 0 || favorable > 1) {
    return verdict(null, "bad_favorable");
  }
  if (kind === 0 || kind === 1) {
    const listError = errOr(params.series_list_error);
    if (listError) return verdict(listError, null);
    const length = typeof params.series_length === "number"
      ? params.series_length : 0;
    if (length < 1) return verdict(null, "series_empty");
    if (length > 500) return verdict(null, "series_too_long");
    const sampleError = errOr(params.sample_error);
    if (sampleError) return verdict(sampleError, null);
    if (params.sample_valid !== true) {
      return verdict(null, "sample_invalid");
    }
    const floatError = errOr(params.float_error);
    if (floatError) return verdict(floatError, null);
    return verdict(null, null);
  }
  if (kind === 3) {
    const listError = errOr(params.intervals_list_error);
    if (listError) return verdict(listError, null);
    const length = typeof params.intervals_length === "number"
      ? params.intervals_length : 0;
    if (length < 1) return verdict(null, "intervals_empty");
    if (length > 200) return verdict(null, "intervals_too_many");
    const rows = asList(params.intervals);
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if (row.is_dict !== true) {
        return verdict(null, "interval_not_dict", i);
      }
      const getError = errOr(row.get_error);
      if (getError) return verdict(getError, null, i);
      const parseError = errOr(row.parse_error);
      if (parseError) return verdict(parseError, null, i);
      if (row.parse_valid !== true) {
        return verdict(null, "interval_time_invalid", i);
      }
      const compareError = errOr(row.compare_error);
      if (compareError) return verdict(compareError, null, i);
      if (row.end_after_start !== true) {
        return verdict(null, "interval_end_not_after_start", i);
      }
      const rowLabelError = errOr(row.label_error);
      if (rowLabelError) return verdict(rowLabelError, null, i);
    }
    return verdict(null, null);
  }
  if (kind === 2) {
    const targetError = errOr(params.target_error);
    if (targetError) return verdict(targetError, null);
    if (params.target_nonempty !== true) {
      return verdict(null, "file_path_empty");
    }
    return verdict(null, null);
  }
  return verdict(null, null);
}

// --- dispatch -------------------------------------------------------

export interface RadarIngestRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchRadarIngest(
  request: RadarIngestRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.radar_ingest_space_id);
  switch (request.method) {
    case "validate":
      return validateOp(params);
    case "require_space":
      return requireSpaceOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown radar ingest method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RadarIngestRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRadarIngest(request),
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
