// Subtitle segments core: the subtitle segment cleaning
// judgement (empty-text segments skipped before any time
// validation, field conversion error order, 0 <= start <
// end validity, stable (start, end) sort, speaker label
// number speaker+1, millisecond conversion with Python
// round-half-even including NaN/infinity failure shapes)
// as deterministic rows or codes. This core stores nothing
// and reads nothing -- Python keeps segment extraction,
// the subtitle text itself, pysubs2 SRT/VTT serialization
// and every message text as single truth and passes typed
// facts only: text presence, time values with nan/inf
// kinds, conversion-error markers and the speaker integer.
// Subtitle text never crosses IPC; codes map back locally.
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
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/voice/subtitles.py): the rules are JARVIS's own
// judgement, moved here verbatim so subtitle cleaning
// has ONE authority; the Python copy is deleted. Quirks
// preserved: a segment whose stripped text is empty is
// skipped without validating its times or speaker;
// conversion errors surface in the old per-segment order
// (text, start, end, time validity, speaker); NaN times
// pass the validity comparisons exactly as Python float
// comparisons did and only fail at millisecond
// conversion; sorting is stable on (start, end).
// Sidecar unavailable fails closed in Python: subtitle
// export refuses instead of fabricating output.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// subtitle judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SubtitleSegmentsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SubtitleSegmentsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SubtitleSegmentsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function timeValue(kind: unknown, value: unknown): number {
  if (kind === "nan") return Number.NaN;
  if (kind === "pos_inf") return Number.POSITIVE_INFINITY;
  if (kind === "neg_inf") return Number.NEGATIVE_INFINITY;
  return typeof value === "number" ? value : 0;
}

// Python round(x) with no ndigits: half-even to integer.
function roundHalfEven(x: number): number {
  const floor = Math.floor(x);
  const diff = x - floor;
  let out: number;
  if (diff > 0.5) out = floor + 1;
  else if (diff < 0.5) out = floor;
  else out = floor % 2 === 0 ? floor : floor + 1;
  return out === 0 ? 0 : out;
}

interface Row {
  index: number;
  start: number;
  end: number;
  speakerLabel: number | null;
}


// Python tuple-key sort, faithfully: (start, end) tuple
// comparison (NaN start is neither equal nor less, so the
// end is never consulted for NaN rows) with CPython's
// natural-run + binary-insertion order, so NaN/infinity
// rows land exactly where the deleted Python sort put
// them (millisecond error order depends on it). Without
// NaN the order is total and native stable sort matches.
function rowLess(a: Row, b: Row): boolean {
  if (a.start === b.start) return a.end < b.end;
  return a.start < b.start;
}

function sortRows(rows: Row[]): void {
  const hasNan = rows.some(
    (r) => Number.isNaN(r.start) || Number.isNaN(r.end));
  if (!hasNan) {
    rows.sort((a, b) => (rowLess(a, b) ? -1 : rowLess(b, a) ? 1 : 0));
    return;
  }
  const n = rows.length;
  if (n < 2) return;
  let run = 2;
  if (rowLess(rows[1], rows[0])) {
    while (run < n && rowLess(rows[run], rows[run - 1])) run++;
    rows.splice(0, run, ...rows.slice(0, run).reverse());
  } else {
    while (run < n && !rowLess(rows[run], rows[run - 1])) run++;
  }
  for (let start = run; start < n; start++) {
    const pivot = rows[start];
    let lo = 0;
    let hi = start;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (rowLess(pivot, rows[mid])) hi = mid;
      else lo = mid + 1;
    }
    rows.splice(start, 1);
    rows.splice(lo, 0, pivot);
  }
}

function cleanVerdict(p: Obj): Record<string, unknown> {
  const segments = Array.isArray(p.segments) ? p.segments : [];
  const rows: Row[] = [];
  for (const raw of segments) {
    const seg = asObj(raw);
    const index = typeof seg.index === "number" ? seg.index : 0;
    if (seg.text_error === true) {
      return { code: "field_error", index, field: "text" };
    }
    if (seg.text_present !== true) continue;
    if (seg.start_error === true) {
      return { code: "field_error", index, field: "start" };
    }
    if (seg.end_error === true) {
      return { code: "field_error", index, field: "end" };
    }
    const start = timeValue(seg.start_kind, seg.start);
    const end = timeValue(seg.end_kind, seg.end);
    if (start < 0 || end <= start) {
      return { code: "invalid_time", index };
    }
    if (seg.speaker_error === true) {
      return { code: "field_error", index, field: "speaker" };
    }
    rows.push({
      index,
      start,
      end,
      speakerLabel: seg.speaker_present === true
        && typeof seg.speaker === "number"
        ? seg.speaker + 1
        : null,
    });
  }
  sortRows(rows);
  const out: Array<Record<string, unknown>> = [];
  for (const row of rows) {
    const ms: number[] = [];
    for (const t of [row.start, row.end]) {
      const scaled = t * 1000;
      if (Number.isNaN(scaled)) {
        return { code: "ms_nan", index: row.index };
      }
      if (!Number.isFinite(scaled)) {
        return { code: "ms_overflow", index: row.index };
      }
      ms.push(roundHalfEven(scaled));
    }
    out.push({
      index: row.index,
      start_ms: ms[0],
      end_ms: ms[1],
      speaker_label: row.speakerLabel,
    });
  }
  return { rows: out };
}

export interface SubtitleSegmentsRequest {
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

export function dispatchSubtitleSegments(
  request: SubtitleSegmentsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.subtitle_segments_space_id);
  switch (request.method) {
    case "clean":
      return cleanVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown subtitle segments method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SubtitleSegmentsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSubtitleSegments(request),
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
