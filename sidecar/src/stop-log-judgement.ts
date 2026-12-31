// Stop-log judgement core: the deterministic
// verdicts behind src/desktop/stop_log.py --
// gateway stop attribution line (source empty
// falls back to unknown, caller_pid None falls
// back to unknown(caller_pid_unavailable) else
// int coercion, at None takes time.time then
// localtime/strftime moment, graceful/forced
// tri-state unknown/True/False) and append
// (describe-then-stamp, directory/open/write
// success True, OSError False, other errors
// propagate). The former Python judgement is
// deleted; this core is the ONE authority.
// It stores nothing and reads nothing --
// Python keeps the probes (int coercion,
// time/localtime/strftime, source/flag
// truthiness and formatting, Path
// parent/directory/open/write, in the old order)
// as the data plane, passing typed facts only:
// presence booleans and outcome enums. Source
// text, pid/moment/stamp text, log paths, log
// line text and exception text never cross IPC
// and are refilled locally. A core outage fails
// closed and no stop-log verdict is fabricated.
// Cold path only: desktop gateway stop logging.
//
// Upstream provenance: validator judgement
// form after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*.
// Directory-level licence:
// packages/shared/package.json declares
// "license": "MIT", covered by the
// repository root LICENSE (MIT); no
// upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in
// these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
// Upstream source was not checked out or
// copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// stop-log contract, moved here verbatim.
// Quirks preserved: pid is coerced before the
// moment is taken; source truthiness and
// formatting precede the graceful/forced flag
// probes; append describes before stamping
// and only OSError from directory/open/write
// becomes False while other errors propagate.
// Narrowing registered: evil source/pid/at/
// flag/time/strftime/Path/directory/open/write
// hooks keep their Python probes locally in
// the old order (probe sequencing
// short-circuits exactly where the old code
// did); only typed facts cross, and this core
// selects the verdict and error stage for the
// extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: stop-log judgement carries no
// Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class StopLogCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "StopLogCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new StopLogCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function isTrue(value: unknown): boolean {
  return value === true;
}

function errorStage(facts: Facts): string | null {
  return typeof facts.error_stage === "string" && facts.error_stage
    ? facts.error_stage
    : null;
}

function flagLabel(state: unknown): string {
  if (state === "true") return "True";
  if (state === "false") return "False";
  return "unknown";
}

function describeVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return {
    action: "line",
    source: isTrue(facts.source_present) ? "value" : "unknown",
    pid: isTrue(facts.pid_present) ? "value" : "unknown",
    graceful: flagLabel(facts.graceful_state),
    forced: flagLabel(facts.forced_state),
  };
}

function appendVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return facts.outcome === "oserror"
    ? { action: "false" }
    : { action: "true" };
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "describe":
      return describeVerdict(params);
    case "append":
      return appendVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown stop log op: ${String(params.op)}`,
      );
  }
}

export interface StopLogRequest {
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

export function dispatchStopLog(
  request: StopLogRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.stop_log_space_id);
  switch (request.method) {
    case "stop_log_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown stop log method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as StopLogRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchStopLog(request),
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
