// Dated archive judgement core: the deterministic
// verdicts behind src/tasks/dated_archive.py --
// an explicit root wins over default_dir and
// neither refuses, load/list_dates/list_runs
// answer empty/None when the target is absent,
// list_dates keeps only file candidates,
// list_runs skips blank and malformed JSON lines
// and tail-slices by the legacy rows[-limit:]
// rule. The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python probes
// staged in the old order, extracting typed
// facts only: presence/existence/blank/parse
// booleans, candidate indices, row count and
// the limit integer string. Dates, report text,
// run records and paths never cross IPC and are
// refilled locally; file IO and JSON codec work
// stay Python probe/executor work. A core outage
// fails closed: no verdict is fabricated.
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
// Python filesystem/JSON probes and execution
// stay Python; only their typed facts enter IPC.
// Quirks preserved: root wins even when
// default_dir is also given (the callable is
// never probed), a missing runs file answers
// empty before the limit is ever probed, blank
// and malformed JSON lines are skipped while
// other parse errors raise, limit 0 returns the
// whole list and a negative limit drops that
// many rows from the head (rows[-limit:]).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: dated archive calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DatedArchiveCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DatedArchiveCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DatedArchiveCoreError(reason, message, params);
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
    return fail(
      "bad_facts", `dated archive fact ${key} is not boolean`);
  }
  return value;
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "dated archive error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function judgeInit(
  params: Record<string, unknown>,
): Verdict {
  if (boolFact(params, "root_present")) {
    return { action: "use_root" };
  }
  if (boolFact(params, "default_present")) {
    return { action: "use_default" };
  }
  return { action: "refuse_missing" };
}

function judgeProceed(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return { action: "proceed" };
}

function judgeExists(
  phase: string,
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const exists = boolFact(params, "exists");
  if (phase === "load") {
    return { action: exists ? "read_text" : "return_none" };
  }
  return { action: exists ? "read_rows" : "return_empty" };
}

function factRows(
  params: Record<string, unknown>,
): Record<string, unknown>[] {
  const value = params.rows;
  if (!Array.isArray(value)) {
    return fail("bad_facts", "dated archive rows fact missing");
  }
  return value.map((row) => asObj(row));
}

function judgeSelectDates(
  params: Record<string, unknown>,
): Verdict {
  const selected: number[] = [];
  const rows = factRows(params);
  for (let i = 0; i < rows.length; i += 1) {
    const source = errorSource(rows[i]);
    if (source) return raiseVerdict(source);
    if (boolFact(rows[i], "is_file")) selected.push(i);
  }
  return { action: "selected", indices: selected };
}

function judgeSelectRuns(
  params: Record<string, unknown>,
): Verdict {
  const selected: number[] = [];
  const rows = factRows(params);
  for (let i = 0; i < rows.length; i += 1) {
    const source = errorSource(rows[i]);
    if (source) return raiseVerdict(source);
    const earlySource = rows[i].row_source;
    if (typeof earlySource === "string" && earlySource
        && rows[i].blank === null) {
      return raiseVerdict(earlySource);
    }
    if (boolFact(rows[i], "blank")) continue;
    if (boolFact(rows[i], "parse_ok")) {
      selected.push(i);
      continue;
    }
    const kind = rows[i].error_kind;
    if (kind === "json") continue;
    if (kind === "other") {
      const rowSource = rows[i].row_source;
      if (typeof rowSource !== "string" || !rowSource) {
        return fail(
          "bad_facts", "dated archive row_source fact missing");
      }
      return raiseVerdict(rowSource);
    }
    return fail(
      "bad_facts", "dated archive error_kind fact missing");
  }
  return { action: "selected", indices: selected };
}

function judgeLimit(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (params.neg_kind === "bad") {
    return { action: "raise_slice" };
  }
  const count = params.count;
  if (typeof count !== "number" || !Number.isInteger(count)
      || count < 0) {
    return fail(
      "bad_facts", "dated archive count fact is not a count");
  }
  const negText = params.neg;
  if (typeof negText !== "string"
      || !/^-?\d+$/.test(negText)) {
    return fail(
      "bad_facts", "dated archive neg fact is not an integer");
  }
  // Legacy rows[-limit:] start index, computed in
  // BigInt so huge limits keep exact semantics:
  // neg is -limit as probed in the old position;
  // limit 0 (neg 0) keeps all, a negative limit
  // (positive neg) drops that many head rows.
  const neg = BigInt(negText);
  const total = BigInt(count);
  let start: bigint;
  if (neg < 0n) {
    start = total + neg > 0n ? total + neg : 0n;
  } else {
    start = neg > total ? total : neg;
  }
  return { action: "slice", start: Number(start) };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "dated_archive") {
    return fail(
      "unknown_method",
      `unknown dated archive method: ${method}`);
  }
  switch (params.phase) {
    case "init":
      return judgeInit(params);
    case "save":
    case "record_run":
      return judgeProceed(params);
    case "load":
    case "list_dates":
    case "list_runs":
      return judgeExists(String(params.phase), params);
    case "select_dates":
      return judgeSelectDates(params);
    case "select_runs":
      return judgeSelectRuns(params);
    case "limit":
      return judgeLimit(params);
    default:
      return fail(
        "unknown_phase",
        `unknown dated archive phase: ${String(params.phase)}`);
  }
}

export interface DatedArchiveRequest {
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

export function dispatchDatedArchive(
  request: DatedArchiveRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.dated_archive_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DatedArchiveRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDatedArchive(request),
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
