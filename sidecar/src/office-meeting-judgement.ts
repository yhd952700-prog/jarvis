// Office-meeting judgement core: the deterministic
// verdicts behind src/office/meeting_minutes.py --
// align_transcript (transcript segments aligned to
// speaker turns by maximum overlap, sorted by
// start/end/text/speaker, unknown speakers counted,
// attendees deduped in first-seen order) and
// minutes_input (the general-meeting-notes input
// projection). The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// the probes as the data plane, staged in the
// legacy order (space gate, speaker-names dict
// probe, turn iteration with per-turn span then
// speaker probes, segment iteration with per-
// segment span then text/speaker probes, sort and
// overlap alignment, per-row label probes, then
// title/date probes for the projection) and
// extracting typed facts only: probe outcomes,
// exact float facts and text/speaker comparison
// matrices. Transcript text, speaker names/ids
// and titles never cross IPC; labels, text and
// error text are rendered locally. A core outage
// fails closed: no verdict is fabricated either
// way. Cold path only: the office API meeting-
// minutes endpoint, never a render or request loop.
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
// judgement): the rules are JARVIS's own office
// meeting-alignment guard, moved here verbatim.
// Quirks preserved: turns are parsed before any
// segment is touched; a turn with no speaker is
// refused even if no segment uses it; empty-text
// segments are skipped without probing their
// speaker; rows sort by the full
// (start, end, text, speaker) tuple; overlap must
// be strictly positive and the first turn wins
// ties; a segment with its own speaker never
// consults turns; unknown speakers are labelled
// locally and never join attendees; a falsy
// mapped name falls back to the numbered label;
// title/date are probed only after alignment
// succeeds; probe errors captured by the adapter
// raise only where legacy raised them, in legacy
// order. Narrowing registered: speaker ordering
// inside an exact (start, end, text) tie is
// probed pairwise by the adapter (eq first, then
// lt, identity shortcut for the same object), so
// a non-transitive evil __lt__ whose error or
// side effect legacy Timsort would not have
// triggered on an uncompared pair is not
// reproduced; speaker identity for the names
// lookup stays in Python's dict data plane.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OfficeMeetingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OfficeMeetingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OfficeMeetingCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts",
      "office meeting error_source is not a string",
    );
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `office meeting fact ${key} is not a boolean`,
    );
  }
  return value;
}

function needBool(
  params: Record<string, unknown>,
  key: string,
): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail(
      "bad_facts",
      `office meeting fact ${key} is missing`,
    );
  }
  return value;
}

// An exact float fact: finite values travel as
// their Python repr (round-trips to the same
// double), non-finite as a kind tag (JSON cannot
// carry NaN/Infinity).
function floatFact(value: unknown, key: string): number {
  const obj = asObj(value);
  switch (obj.kind) {
    case "finite": {
      if (typeof obj.repr !== "string" || !obj.repr) {
        return fail(
          "bad_facts",
          `office meeting fact ${key} has no repr`,
        );
      }
      const parsed = Number(obj.repr);
      if (!Number.isFinite(parsed)) {
        return fail(
          "bad_facts",
          `office meeting fact ${key} repr is not finite`,
        );
      }
      return parsed;
    }
    case "nan":
      return Number.NaN;
    case "inf":
      return Number.POSITIVE_INFINITY;
    case "-inf":
      return Number.NEGATIVE_INFINITY;
    default:
      return fail(
        "bad_facts",
        `office meeting fact ${key} kind is unknown`,
      );
  }
}

function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "blank") return { action: "refuse_space" };
  return fail(
    "bad_facts",
    `office meeting space_kind is unknown: ${String(kind)}`,
  );
}

function probePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  return { action: "proceed" };
}

// One pulled turn/segment plus its span probe.
// Legacy _span converts TypeError/ValueError from
// the field probe or float() into the seconds
// refusal; any other probe error propagates raw;
// a finite/order violation is the invalid refusal
// and the speaker/text fields stay unprobed.
function spanPhase(params: Record<string, unknown>): Verdict {
  const pull = params.pull;
  if (pull === "end") return { action: "done" };
  const source = errorSource(params);
  if (source !== null) {
    if (params.error_kind === "converted") {
      return { action: "refuse_span_seconds" };
    }
    if (params.error_kind === "raw") return raiseVerdict(source);
    return fail(
      "bad_facts",
      "office meeting span error_kind is unknown",
    );
  }
  if (pull !== "item") {
    return fail(
      "bad_facts",
      `office meeting pull is unknown: ${String(pull)}`,
    );
  }
  const start = floatFact(params.start, "start");
  const end = floatFact(params.end, "end");
  if (
    !Number.isFinite(start) || !Number.isFinite(end)
    || start < 0 || end < start
  ) {
    return { action: "refuse_span_invalid" };
  }
  return { action: "proceed" };
}

function turnSpeakerPhase(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  return needBool(params, "speaker_none")
    ? { action: "refuse_speaker_missing" }
    : { action: "proceed" };
}

function segmentTextPhase(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  return needBool(params, "text_nonempty")
    ? { action: "include" }
    : { action: "skip" };
}

interface Span {
  start: number;
  end: number;
}

interface Row extends Span {
  speakerNone: boolean;
  textLt: boolean[];
  textEq: boolean[];
  speakerCmp: Record<string, { eq: boolean; lt: boolean }>;
}

function boolArray(value: unknown, key: string): boolean[] {
  if (
    !Array.isArray(value)
    || value.some((entry) => typeof entry !== "boolean")
  ) {
    return fail(
      "bad_facts",
      `office meeting fact ${key} is not a boolean array`,
    );
  }
  return value as boolean[];
}

function parseRows(value: unknown): Row[] {
  if (!Array.isArray(value)) {
    return fail("bad_facts", "office meeting rows is not an array");
  }
  return value.map((entry, index) => {
    const obj = asObj(entry);
    const cmpRaw = asObj(obj.speaker_cmp);
    const speakerCmp: Row["speakerCmp"] = {};
    for (const [key, cmp] of Object.entries(cmpRaw)) {
      const cmpObj = asObj(cmp);
      if (
        typeof cmpObj.eq !== "boolean"
        || typeof cmpObj.lt !== "boolean"
      ) {
        return fail(
          "bad_facts",
          `office meeting row ${index} speaker_cmp is malformed`,
        );
      }
      speakerCmp[key] = { eq: cmpObj.eq, lt: cmpObj.lt };
    }
    return {
      start: floatFact(obj.start, `rows[${index}].start`),
      end: floatFact(obj.end, `rows[${index}].end`),
      speakerNone: needBool(obj, "speaker_none"),
      textLt: boolArray(obj.text_lt, `rows[${index}].text_lt`),
      textEq: boolArray(obj.text_eq, `rows[${index}].text_eq`),
      speakerCmp,
    };
  });
}

function parseTurns(value: unknown): Span[] {
  if (!Array.isArray(value)) {
    return fail("bad_facts", "office meeting turns is not an array");
  }
  return value.map((entry, index) => {
    const obj = asObj(entry);
    return {
      start: floatFact(obj.start, `turns[${index}].start`),
      end: floatFact(obj.end, `turns[${index}].end`),
    };
  });
}

// Legacy tuple order (start, end, text, speaker),
// stable for full ties. Text/speaker order comes
// from the adapter's comparison matrices; the
// speaker matrix only carries exact-tie pairs.
function compareRows(rows: Row[], a: number, b: number): number {
  const left = rows[a];
  const right = rows[b];
  if (left.start !== right.start) {
    return left.start < right.start ? -1 : 1;
  }
  if (left.end !== right.end) {
    return left.end < right.end ? -1 : 1;
  }
  if (!left.textEq[b]) return left.textLt[b] ? -1 : 1;
  const cmp = a < b
    ? left.speakerCmp[String(b)]
    : right.speakerCmp[String(a)];
  if (cmp === undefined) {
    return fail(
      "bad_facts",
      "office meeting speaker_cmp misses a tie pair",
    );
  }
  if (cmp.eq) return a - b;
  // cmp.lt is the later row speaker < earlier row
  // speaker (legacy sort comparison direction).
  const leftLt = a < b ? !cmp.lt : cmp.lt;
  return leftLt ? -1 : 1;
}

function alignPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const turns = parseTurns(params.turns);
  const rows = parseRows(params.rows);
  for (const row of rows) {
    if (
      row.textLt.length !== rows.length
      || row.textEq.length !== rows.length
    ) {
      return fail(
        "bad_facts",
        "office meeting text matrix size mismatch",
      );
    }
  }
  const order = rows.map((_, index) => index);
  order.sort((a, b) => compareRows(rows, a, b));
  return {
    action: "aligned",
    order: order.map((rowIndex) => {
      const row = rows[rowIndex];
      if (!row.speakerNone) {
        return { row: rowIndex, source: "segment", turn: null };
      }
      let best: number | null = null;
      let bestOverlap = 0;
      turns.forEach((turn, turnIndex) => {
        const overlap =
          Math.min(row.end, turn.end)
          - Math.max(row.start, turn.start);
        if (overlap > bestOverlap) {
          best = turnIndex;
          bestOverlap = overlap;
        }
      });
      return best === null
        ? { row: rowIndex, source: "none", turn: null }
        : { row: rowIndex, source: "turn", turn: best };
    }),
  };
}

function labelPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (needBool(params, "unknown")) return { action: "unknown" };
  return needBool(params, "label_eq_attendee")
    ? { action: "duplicate" }
    : { action: "append" };
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "probe":
      return probePhase(params);
    case "turn_span":
    case "segment_span":
      return spanPhase(params);
    case "turn_speaker":
      return turnSpeakerPhase(params);
    case "segment_text":
      return segmentTextPhase(params);
    case "align":
      return alignPhase(params);
    case "label":
      return labelPhase(params);
    case "minutes": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return { action: "project" };
    }
    default:
      return fail(
        "bad_facts",
        `unknown office meeting phase: ${String(phase)}`,
      );
  }
}

export interface OfficeMeetingRequest {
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

export function dispatchOfficeMeeting(
  request: OfficeMeetingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.office_meeting_space_id);
  switch (request.method) {
    case "align_transcript":
    case "minutes_input":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown office meeting method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OfficeMeetingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOfficeMeeting(request),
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
