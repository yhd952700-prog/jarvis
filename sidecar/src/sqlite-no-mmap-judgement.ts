// Sqlite-no-mmap judgement core: the deterministic
// verdicts behind src/common/sqlite_no_mmap.py --
// journal-mode readback normalisation (a sqlite
// error or an empty row reads as "", anything else
// propagates, the value lower-cases), delete/memory
// acceptance (already no-mmap shapes switch
// nothing), the bounded switch retry (20 attempts,
// only OperationalError retries after a 0.1s sleep,
// the last OperationalError re-raises after the
// final sleep, anything else propagates at once),
// the post-switch gate (still not delete/memory is
// a loud RuntimeError, never a silent WAL), the
// pragma sequence (mmap_size, synchronous,
// busy_timeout) and the connect-failure close gate
// (an Exception from apply closes then re-raises,
// a BaseException propagates without close), in
// old short-circuit order. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes staged in the old order (sqlite3
// execute/fetchone, row truthiness/item/str/lower,
// membership equality, the switch execute, sleep,
// connect/close), extracting typed facts only:
// equality/truthiness/exception-class booleans,
// the switch attempt count and probe error
// sources. Mode text, exception text/reprs, the
// database path and pragma arguments never cross
// IPC and are refilled locally; sqlite3 execution
// stays Python executor work. A core outage fails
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
// Python probes stay Python; only their typed
// facts enter IPC. Quirks preserved: a sqlite
// error reading the mode swallows to "" (so apply
// still attempts the switch), memory is accepted
// as-is, the sleep runs after every failed switch
// attempt including the twentieth, pragma
// arguments interpolate locally in legacy order
// after the mmap pragma executes.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: sqlite-no-mmap calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SqliteNoMmapCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SqliteNoMmapCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SqliteNoMmapCoreError(reason, message, params);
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
      "bad_facts", "sqlite_no_mmap error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>, name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `sqlite_no_mmap ${name} is not boolean`);
  }
  return value;
}

function judgeJournalProbe(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (!source) return { action: "continue" };
  // Legacy except sqlite3.Error: return "".
  if (boolFact(params, "is_sqlite_error")) {
    return { action: "empty" };
  }
  return raiseVerdict(source);
}

function judgeJournalRow(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return {
    action: boolFact(params, "row_truthy") ? "value" : "empty",
  };
}

// Membership equality probe failure propagates;
// otherwise delete/memory are the accepted shapes.
function acceptable(
  params: Record<string, unknown>,
): boolean | Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "eq_delete")
    || boolFact(params, "eq_memory");
}

function judgeInitial(
  params: Record<string, unknown>,
): Verdict {
  const verdict = acceptable(params);
  if (typeof verdict !== "boolean") return verdict;
  return { action: verdict ? "continue" : "switch" };
}

const SWITCH_ATTEMPTS = 20;
const SWITCH_DELAY_MS = 100;

function judgeSwitchAttempt(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (!source) return { action: "done" };
  if (!boolFact(params, "is_operational")) {
    return raiseVerdict(source);
  }
  const attempt = params.attempt;
  if (typeof attempt !== "number"
      || !Number.isInteger(attempt) || attempt < 0) {
    return fail(
      "bad_facts", "sqlite_no_mmap attempt is not a count");
  }
  // Legacy sleeps after every OperationalError,
  // including the twentieth, then re-raises it.
  return attempt + 1 >= SWITCH_ATTEMPTS
    ? { action: "exhausted", source, delay_ms: SWITCH_DELAY_MS }
    : { action: "retry", delay_ms: SWITCH_DELAY_MS };
}

function judgeFinal(
  params: Record<string, unknown>,
): Verdict {
  const verdict = acceptable(params);
  if (typeof verdict !== "boolean") return verdict;
  if (!verdict) return { action: "raise_runtime" };
  return {
    action: "pragmas",
    pragmas: ["mmap_size", "synchronous", "busy_timeout"],
  };
}

function judgeConnect(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  return source
    ? raiseVerdict(source)
    : { action: "continue" };
}

function judgeApplyOutcome(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (!source) return { action: "return" };
  // Legacy except Exception: close, then re-raise.
  // A BaseException propagates without close.
  return boolFact(params, "is_exception")
    ? { action: "close_raise", source }
    : raiseVerdict(source);
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "sqlite_no_mmap") {
    return fail(
      "unknown_method",
      `unknown sqlite_no_mmap method: ${method}`);
  }
  switch (params.phase) {
    case "journal_probe":
      return judgeJournalProbe(params);
    case "journal_row":
      return judgeJournalRow(params);
    case "initial":
      return judgeInitial(params);
    case "switch_attempt":
      return judgeSwitchAttempt(params);
    case "final":
      return judgeFinal(params);
    case "connect":
      return judgeConnect(params);
    case "apply_outcome":
      return judgeApplyOutcome(params);
    default:
      return fail(
        "unknown_phase",
        `unknown sqlite_no_mmap phase: ${String(params.phase)}`);
  }
}

export interface SqliteNoMmapRequest {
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

export function dispatchSqliteNoMmap(
  request: SqliteNoMmapRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.sqlite_no_mmap_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SqliteNoMmapRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSqliteNoMmap(request),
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
