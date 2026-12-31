// Text table judgement core: the deterministic
// verdicts behind src/common/text_table.py --
// empty-header / rule / column-cap / separator /
// ragged-row gates, per-character sanitize actions,
// column width max+cap arithmetic, rule-line mode,
// and record key-union selection. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the probes staged in the old order
// and extracts typed facts only: truthiness /
// membership / comparison booleans, per-character
// class codes (K keep-class, W whitespace-class,
// X control-class; never the characters
// themselves), row lengths, rich cell_len numbers
// and the column cap as decimal text. Cell text,
// header text, record keys/values, separator text
// and exception text never cross IPC and are
// refilled locally. rich cell width / truncation /
// padding and string assembly stay Python
// probe/executor work. A core outage fails closed:
// no verdict is fabricated.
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
// Python truthiness/membership/str()/iteration
// probes and exception formatting stay Python; only
// their typed facts enter IPC. Quirks preserved:
// gate order empty-header -> rule -> cap ->
// separator -> ragged row (rows probed one at a
// time, staging stops at the first ragged row),
// bool cap True is a valid cap of 1, an empty
// record set answers "(empty)" before the cap is
// validated, record keys union in first-seen order
// by their str() name, missing record keys refill
// as "" while explicit None keeps its str() form.
// Narrowing: separator sanitize-equality is
// decided from class facts; a separator whose
// __eq__ answers inconsistently with its
// characters is not reproduced. The cap min()
// comparison is a probed fact per column, so a
// cap whose __lt__ answers for itself is followed.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: table rendering claims no Space, so calls
// travel under the global_legacy envelope; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TextTableCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TextTableCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TextTableCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail("bad_facts", `text table fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail("bad_facts", `text table fact ${key} is not boolean`);
  }
  return value;
}

function requiredBool(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = nullableBoolFact(fact, key);
  if (value === null) {
    return fail("bad_facts", `text table ${key} fact missing`);
  }
  return value;
}

function classCodes(
  value: unknown, key: string,
): string {
  if (typeof value !== "string" || !/^[KWX]*$/.test(value)) {
    return fail(
      "bad_facts", `text table fact ${key} is not class codes`);
  }
  return value;
}

function classCodeRows(
  value: unknown, key: string,
): string[] {
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", `text table fact ${key} is not a list`);
  }
  return value.map((entry, index) =>
    classCodes(entry, `${key}[${index}]`));
}

// Sanitize action per character class: K keeps the
// character, W (tab/newline/return) becomes a
// space, X (C0/C1 control, DEL, bidi control, BOM)
// becomes U+FFFD. The characters themselves stay
// in Python; only these actions cross back.
function sanitizeActions(codes: string): string {
  let actions = "";
  for (const code of codes) {
    actions += code === "K" ? "K" : code === "W" ? "S" : "R";
  }
  return actions;
}

function tablePhase(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "headers_truthy")) {
    return { action: "refuse_empty" };
  }
  if (!requiredBool(params, "rule_in")) {
    return { action: "refuse_rule" };
  }
  if (!requiredBool(params, "max_is_none")) {
    if (!requiredBool(params, "max_is_int")
        || requiredBool(params, "max_lt_one")) {
      return { action: "refuse_max" };
    }
  }
  const separatorKind = params.separator_kind;
  if (separatorKind !== "str" && separatorKind !== "other") {
    return fail(
      "bad_facts", "text table separator_kind fact missing");
  }
  const separatorClasses = classCodes(
    params.separator_classes, "separator_classes");
  if (separatorKind !== "str" || /[^K]/.test(separatorClasses)) {
    return { action: "refuse_separator" };
  }
  if (!requiredBool(params, "separator_truthy")) {
    return { action: "refuse_separator" };
  }
  const headClasses = classCodeRows(
    params.head_classes, "head_classes");
  const bodyRaw = params.body_classes;
  if (!Array.isArray(bodyRaw)) {
    return fail(
      "bad_facts", "text table body_classes fact is not a list");
  }
  const bodyClasses = bodyRaw.map((row, index) =>
    classCodeRows(row, `body_classes[${index}]`));
  for (let index = 0; index < bodyClasses.length; index++) {
    if (bodyClasses[index].length !== headClasses.length) {
      return { action: "refuse_ragged", row_index: index };
    }
  }
  return {
    action: "table_ok",
    head_actions: headClasses.map(sanitizeActions),
    body_actions: bodyClasses.map(
      (row) => row.map(sanitizeActions)),
  };
}

function widthsPhase(
  params: Record<string, unknown>,
): Verdict {
  const columns = params.column_cell_lens;
  if (!Array.isArray(columns)) {
    return fail(
      "bad_facts",
      "text table column_cell_lens fact is not a list");
  }
  let cap: bigint | null = null;
  const capText = params.max_text;
  if (capText !== null && capText !== undefined) {
    if (typeof capText !== "string" || !/^-?\d+$/.test(capText)) {
      return fail(
        "bad_facts",
        "text table fact max_text is not decimal text");
    }
    cap = BigInt(capText);
  }
  const capLt = params.cap_lt_widths;
  if (!Array.isArray(capLt) || capLt.length !== columns.length) {
    return fail(
      "bad_facts",
      "text table cap_lt_widths fact is not a list");
  }
  const widths = columns.map((column, columnIndex) => {
    if (!Array.isArray(column) || column.length === 0) {
      return fail(
        "bad_facts",
        `text table column_cell_lens[${columnIndex}] is empty`);
    }
    let width = 0;
    for (const len of column) {
      if (typeof len !== "number" || !Number.isInteger(len)
          || len < 0) {
        return fail(
          "bad_facts",
          "text table cell_len fact is not a count");
      }
      if (len > width) width = len;
    }
    if (cap !== null) {
      const lt = capLt[columnIndex];
      if (typeof lt !== "boolean") {
        return fail(
          "bad_facts",
          "text table cap_lt_widths fact is not boolean");
      }
      if (lt) width = Number(cap);
    }
    return width;
  });
  return { action: "widths", widths };
}

function ruleLinePhase(
  params: Record<string, unknown>,
): Verdict {
  if (requiredBool(params, "rule_eq_columns")) {
    return { action: "rule_columns" };
  }
  const headerLineLen = params.header_line_len;
  if (typeof headerLineLen !== "number"
      || !Number.isInteger(headerLineLen) || headerLineLen < 0) {
    return fail(
      "bad_facts",
      "text table header_line_len fact is not a count");
  }
  return { action: "rule_full", rule_width: headerLineLen };
}

function recordKeysPhase(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "records_truthy")) {
    return { action: "record_empty" };
  }
  const records = params.records;
  if (!Array.isArray(records)) {
    return fail(
      "bad_facts", "text table records fact is not a list");
  }
  const selected: Record<string, unknown>[] = [];
  for (let index = 0; index < records.length; index++) {
    const record = asObj(records[index]);
    if (!requiredBool(record, "is_mapping")) {
      return { action: "refuse_non_mapping", record_index: index };
    }
    const seen = record.key_seen;
    if (!Array.isArray(seen)) {
      return fail(
        "bad_facts",
        `text table records[${index}].key_seen is not a list`);
    }
    for (let keyIndex = 0; keyIndex < seen.length; keyIndex++) {
      if (typeof seen[keyIndex] !== "boolean") {
        return fail(
          "bad_facts",
          "text table key_seen fact is not boolean");
      }
      if (!seen[keyIndex]) {
        selected.push(
          { record_index: index, key_index: keyIndex });
      }
    }
  }
  if (selected.length === 0) {
    return { action: "refuse_no_keys" };
  }
  return { action: "record_ok", selected };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "text_table") {
    return fail(
      "unknown_method", `unknown text table method: ${method}`);
  }
  switch (params.phase) {
    case "table":
      return tablePhase(params);
    case "widths":
      return widthsPhase(params);
    case "rule_line":
      return ruleLinePhase(params);
    case "record_keys":
      return recordKeysPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown text table phase: ${String(params.phase)}`,
      );
  }
}

export interface TextTableRequest {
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

export function dispatchTextTable(
  request: TextTableRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.text_table_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TextTableRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTextTable(request),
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
