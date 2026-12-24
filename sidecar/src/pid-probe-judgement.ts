// Pid-probe judgement core: the deterministic
// verdicts behind src/common/pid_probe.py --
// whether a pid is proven exited (only then may
// its temp files be treated as garbage): the
// non-positive gate, the self gate, the platform
// branch, the Windows OpenProcess/GetExitCode
// interpretation (ERROR_INVALID_PARAMETER 87 is
// the only proof of absence, STILL_ACTIVE 259 is
// alive, every probe failure counts as alive) and
// the POSIX kill(pid, 0) interpretation (only
// ProcessLookupError proves absence, other
// OSError counts as alive, anything else
// propagates), in old short-circuit order. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes staged in the
// old order (comparisons, os.getpid/os.name,
// ctypes Win32 calls, os.kill), extracting typed
// facts only: exact-int decimal text, comparison
// outcome booleans for non-exact shapes and probe
// error sources. Exception text and reprs never
// cross IPC and are refilled locally; the actual
// probing stays Python executor work. A core
// outage fails closed: no verdict is fabricated.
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
// facts enter IPC. Quirks preserved: a
// non-positive pid never reaches os.getpid, the
// self check never probes the OS, evil
// __le__/__eq__/__bool__ hooks on non-exact pid
// shapes run in the old order and their errors
// re-raise locally with original type/text/args,
// Windows probe exceptions log locally and count
// as alive, POSIX non-OSError propagates.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: pid-probe calls carry no Space of their
// own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PidProbeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PidProbeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PidProbeCoreError(reason, message, params);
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
      "bad_facts", "pid_probe error_source is not a name");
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
      "bad_facts", `pid_probe ${name} is not boolean`);
  }
  return value;
}

function intFact(
  params: Record<string, unknown>, name: string,
): bigint {
  const text = params[name];
  if (typeof text !== "string" || !/^-?\d+$/.test(text)) {
    return fail(
      "bad_facts", `pid_probe ${name} is not integer text`);
  }
  return BigInt(text);
}

function judgeLe(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const dead = boolFact(params, "is_exact_int")
    ? intFact(params, "pid_text") <= 0n
    : boolFact(params, "le_result");
  return { action: dead ? "dead" : "continue" };
}

function judgeSelf(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const alive = boolFact(params, "both_exact_int")
    ? intFact(params, "pid_text")
        === intFact(params, "self_text")
    : boolFact(params, "eq_result");
  return { action: alive ? "alive" : "continue" };
}

function judgePlatform(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const windows = boolFact(params, "name_is_exact_str")
    ? params.name_text === "nt"
    : boolFact(params, "eq_result");
  return { action: windows ? "windows" : "posix" };
}

function judgePosix(params: Record<string, unknown>): Verdict {
  const outcome = params.outcome;
  if (outcome === "ok") return { action: "alive" };
  if (outcome !== "error") {
    return fail(
      "bad_facts", "pid_probe posix outcome is unknown");
  }
  // Old except order: ProcessLookupError first,
  // then OSError; anything else propagates.
  if (boolFact(params, "is_lookup")) {
    return { action: "dead" };
  }
  if (boolFact(params, "is_os_error")) {
    return { action: "alive" };
  }
  const source = errorSource(params);
  if (!source) {
    return fail(
      "bad_facts", "pid_probe posix error has no source");
  }
  return raiseVerdict(source);
}

function judgeWindows(
  params: Record<string, unknown>,
): Verdict {
  switch (params.outcome) {
    case "exception":
      // Probe failure cannot prove exit: alive,
      // with the legacy debug log refilled locally.
      return { action: "alive_log" };
    case "exit_query_failed":
      return { action: "alive" };
    case "no_handle": {
      // 87 = ERROR_INVALID_PARAMETER is the only
      // proof the pid does not exist.
      const alive = boolFact(params, "value_is_exact_int")
        ? intFact(params, "value_text") !== 87n
        : boolFact(params, "cmp_result");
      return { action: alive ? "alive" : "dead" };
    }
    case "exit_code": {
      // 259 = STILL_ACTIVE.
      const alive = boolFact(params, "value_is_exact_int")
        ? intFact(params, "value_text") === 259n
        : boolFact(params, "cmp_result");
      return { action: alive ? "alive" : "dead" };
    }
    default:
      return fail(
        "bad_facts", "pid_probe windows outcome is unknown");
  }
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "pid_probe") {
    return fail(
      "unknown_method",
      `unknown pid_probe method: ${method}`);
  }
  switch (params.phase) {
    case "le":
      return judgeLe(params);
    case "self":
      return judgeSelf(params);
    case "platform":
      return judgePlatform(params);
    case "posix":
      return judgePosix(params);
    case "windows":
      return judgeWindows(params);
    default:
      return fail(
        "unknown_phase",
        `unknown pid_probe phase: ${String(params.phase)}`);
  }
}

export interface PidProbeRequest {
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

export function dispatchPidProbe(
  request: PidProbeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.pid_probe_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PidProbeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPidProbe(request),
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
