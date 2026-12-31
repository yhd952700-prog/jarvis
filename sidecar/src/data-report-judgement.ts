// Data report judgement core: the deterministic
// verdicts behind src/data_ops/report_render.py --
// render_report gates (Space gate, format
// whitelist, columns shape and cap gate, rows
// shape and cap gate, per-row dict and unknown-
// column gates, title fallback selection, numeric
// summary-column selection with its aggregates,
// and the CSV formula-injection escape decision).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python keeps the probes
// and the Markdown/CSV/HTML rendering as the data
// plane, staged in the legacy order (space, fmt,
// columns, rows, per-row, title, render cells,
// summary) and extracting typed facts only: probe
// outcomes, format / cell classes and numeric
// facts. Space, title, column names and row text
// never cross IPC; values and error text are
// rendered locally. A core outage fails closed:
// no verdict is fabricated either way. Cold path
// only: the gateway data API report endpoint,
// never a render or request loop.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no enterprise/
// ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own report
// guard, moved here verbatim. Quirks preserved:
// caps are columns 50 / rows 5000; unknown
// columns are only judged when rows exist (an
// empty row set never checks them); a blank title
// falls back to the local default label; a
// summary column needs every row numeric (bool
// cells break it, as do text / missing cells);
// aggregates keep Python float semantics (sum in
// row order, NaN poisons sum/avg and holds
// min/max by comparison order, a huge int
// overflows float conversion); CSV cells whose
// rendered text starts with = + - @ tab or CR
// take the quote prefix (so a negative number
// cell is escaped too); probe errors captured by
// the adapter raise only where legacy raised
// them, in legacy order.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DataReportCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DataReportCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DataReportCoreError(reason, message, params);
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
    return fail("bad_facts", "data report error_source is not a string");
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
    return fail("bad_facts", `data report fact ${key} is not a boolean`);
  }
  return value;
}

function needBool(params: Record<string, unknown>, key: string): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail("bad_facts", `data report fact ${key} is missing`);
  }
  return value;
}

function lengthFact(
  params: Record<string, unknown>,
  key: string,
): number | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return fail("bad_facts", `data report fact ${key} is not a length`);
  }
  return value;
}

// Caps live here, not in the adapter: the adapter
// sends shape facts only.
const MAX_COLUMNS = 50;
const MAX_ROWS = 5000;
const FMT_CLASSES = new Set(["markdown", "csv", "html"]);

function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "blank") return { action: "refuse_space" };
  return fail(
    "bad_facts",
    `data report space_kind is unknown: ${String(kind)}`,
  );
}

function fmtPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "member")) return { action: "refuse_fmt" };
  const fmtClass = params.fmt_class;
  if (typeof fmtClass !== "string" || !FMT_CLASSES.has(fmtClass)) {
    // A non-string value whose equality claimed
    // membership still proceeds; the adapter's
    // local render lookup raises exactly where
    // legacy raised.
    return { action: "proceed", fmt_class: "other" };
  }
  return { action: "proceed", fmt_class: fmtClass };
}

function columnsPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "truthy")) return { action: "refuse_columns" };
  const length = lengthFact(params, "length");
  if (length === null) {
    return fail("bad_facts", "data report columns length is missing");
  }
  return length > MAX_COLUMNS
    ? { action: "refuse_columns" }
    : { action: "proceed" };
}

function rowsPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "is_list")) return { action: "refuse_rows" };
  const length = lengthFact(params, "length");
  if (length === null) {
    return fail("bad_facts", "data report rows length is missing");
  }
  return length > MAX_ROWS
    ? { action: "refuse_rows" }
    : { action: "proceed" };
}

function rowPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "is_dict")) return { action: "refuse_row_dict" };
  const unknown = lengthFact(params, "unknown_count");
  if (unknown === null) {
    return fail("bad_facts", "data report unknown_count is missing");
  }
  return unknown > 0
    ? { action: "refuse_unknown" }
    : { action: "proceed" };
}

function titlePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  return needBool(params, "empty")
    ? { action: "use_default_title" }
    : { action: "use_title" };
}

// CSV formula-injection classes: the adapter
// renders each cell locally and sends only the
// leading-character class.
const CSV_PREFIX_CLASSES = new Set(
  ["eq", "plus", "minus", "at", "tab", "cr"],
);
const CSV_CLASSES = new Set([...CSV_PREFIX_CLASSES, "other", "empty"]);

function csvCellsPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const classes = params.classes;
  if (!Array.isArray(classes)) {
    return fail("bad_facts", "data report csv classes are not a list");
  }
  const prefixes = classes.map((cls) => {
    if (typeof cls !== "string" || !CSV_CLASSES.has(cls)) {
      return fail(
        "bad_facts",
        `data report csv class is unknown: ${String(cls)}`,
      );
    }
    return CSV_PREFIX_CLASSES.has(cls);
  });
  return { action: "csv_prefixes", prefixes };
}

// --- numeric summary ---

// Numeric fact: kind int (value = decimal string,
// arbitrary precision), float (value = number,
// special = nan/inf/-inf when non-finite), bool
// (value = 0/1), or other (text / missing /
// container cell) with no value.
interface NumFact {
  kind: string;
  value: unknown;
  special: unknown;
}

function numFact(raw: unknown): NumFact {
  const obj = asObj(raw);
  const kind = obj.kind;
  if (typeof kind !== "string" || !kind) {
    return fail("bad_facts", "data report numeric fact has no kind");
  }
  return { kind, value: obj.value, special: obj.special ?? null };
}

// Float view of a numeric fact, Python int->float
// conversion semantics: an int too large to
// convert overflows instead of becoming Infinity.
function toFloat(fact: NumFact): number | null {
  if (fact.kind === "float") {
    if (fact.special === "nan") return NaN;
    if (fact.special === "inf") return Infinity;
    if (fact.special === "-inf") return -Infinity;
    return typeof fact.value === "number" ? fact.value : null;
  }
  if (fact.kind === "int") {
    if (typeof fact.value !== "string"
      || !/^-?\d+$/.test(fact.value)) return null;
    const asNumber = Number(BigInt(fact.value));
    if (!Number.isFinite(asNumber) && BigInt(fact.value) !== 0n) {
      return null; // overflow marker
    }
    return asNumber;
  }
  return null;
}

function floatFact(value: number): NumFact {
  if (Object.is(value, -0)) {
    // JSON cannot carry the sign of zero; Python
    // min/max can return -0.0 verbatim.
    return { kind: "float", value: null, special: "negzero" };
  }
  if (Number.isNaN(value)) {
    return { kind: "float", value: null, special: "nan" };
  }
  if (value === Infinity) {
    return { kind: "float", value: null, special: "inf" };
  }
  if (value === -Infinity) {
    return { kind: "float", value: null, special: "-inf" };
  }
  return { kind: "float", value, special: null };
}

function summaryPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const rowCount = lengthFact(params, "row_count");
  if (rowCount === null) {
    return fail("bad_facts", "data report row_count is missing");
  }
  const cells = params.cells;
  if (!Array.isArray(cells)) {
    return fail("bad_facts", "data report summary cells are not a list");
  }
  const nums: number[] = [];
  for (const raw of cells) {
    const fact = numFact(raw);
    if (fact.kind !== "int" && fact.kind !== "float") continue;
    const value = toFloat(fact);
    if (value === null) {
      return { action: "raise_overflow", op: "int_to_float" };
    }
    nums.push(value);
  }
  if (nums.length === 0 || nums.length !== rowCount) {
    return { action: "no_summary" };
  }
  // Python sum / min / max in row order: NaN
  // poisons sum and avg, and holds min/max
  // because later comparisons against it fail.
  let total = 0;
  let min = nums[0];
  let max = nums[0];
  for (const value of nums) {
    total += value;
    if (value < min) min = value;
    if (value > max) max = value;
  }
  return {
    action: "summary",
    summary: {
      count: nums.length,
      sum: floatFact(total),
      avg: floatFact(total / nums.length),
      min: floatFact(min),
      max: floatFact(max),
    },
  };
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "fmt":
      return fmtPhase(params);
    case "columns_shape":
      return columnsPhase(params);
    case "rows_shape":
      return rowsPhase(params);
    case "row":
      return rowPhase(params);
    case "title":
      return titlePhase(params);
    case "csv_cells":
      return csvCellsPhase(params);
    case "summary_column":
      return summaryPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown data report phase: ${String(phase)}`,
      );
  }
}

export interface DataReportRequest {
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

export function dispatchDataReport(
  request: DataReportRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.data_report_space_id);
  switch (request.method) {
    case "render_report":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown data report method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DataReportRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDataReport(request),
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
