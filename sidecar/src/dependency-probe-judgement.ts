// Dependency-probe judgement core: the deterministic
// verdicts behind src/common/dependency_probe.py --
// per probed dependency, a find_spec result that is
// not None is present and None is missing, an
// ImportError/ValueError from find_spec swallows to
// missing (never present, never propagated) while
// anything else propagates at once, the missing
// list keeps probed order, the health verdict is
// healthy exactly when the missing list is empty
// (no blocks_readiness key then) and degraded
// otherwise, and blocks_readiness is the
// any-blocking short-circuit over the missing
// entries in order, in old short-circuit order.
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python probes staged in the old order
// (registry iteration/unpacking, find_spec, missing
// truthiness, package-name join, per-entry
// blocks_readiness truthiness), extracting typed
// facts only: spec-is-None / exception-class /
// truthiness booleans, the entry index and probe
// error sources. Module/package/capability text,
// exception text/reprs and display strings never
// cross IPC and are refilled locally; find_spec
// execution stays Python probe work. A core outage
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
// Python probes stay Python; only their typed
// facts enter IPC. Quirks preserved: a swallowed
// ImportError/ValueError counts as missing exactly
// like a None spec, the healthy verdict carries
// no blocks_readiness, and the blocking scan
// stops at the first truthy entry without
// touching later entries.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: dependency-probe calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DependencyProbeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DependencyProbeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DependencyProbeCoreError(reason, message, params);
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
      "bad_facts", "dependency_probe error_source is not a name");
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
      "bad_facts", `dependency_probe ${name} is not boolean`);
  }
  return value;
}

function judgeProbe(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) {
    // Legacy except (ImportError, ValueError):
    // present = False, i.e. missing; else propagate.
    return boolFact(params, "is_swallowed_error")
      ? { action: "missing" }
      : raiseVerdict(source);
  }
  // Legacy present = find_spec(module) is not None.
  return boolFact(params, "spec_is_none")
    ? { action: "missing" }
    : { action: "present" };
}

function judgeHealthMissing(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy if not missing: healthy (and no
  // blocks_readiness key is ever produced).
  return boolFact(params, "missing_truthy")
    ? { action: "degraded" }
    : { action: "healthy" };
}

function judgeHealthNames(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  return source
    ? raiseVerdict(source)
    : { action: "continue" };
}

function judgeHealthBlocking(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const index = params.index;
  if (typeof index !== "number"
      || !Number.isInteger(index) || index < 0) {
    return fail(
      "bad_facts", "dependency_probe index is not a count");
  }
  // Legacy any(...): first truthy entry decides
  // True and later entries are never touched.
  if (boolFact(params, "blocking_truthy")) {
    return { action: "blocks" };
  }
  return boolFact(params, "is_last")
    ? { action: "no_block" }
    : { action: "continue" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "dependency_probe") {
    return fail(
      "unknown_method",
      `unknown dependency_probe method: ${method}`);
  }
  switch (params.phase) {
    case "probe":
      return judgeProbe(params);
    case "health_missing":
      return judgeHealthMissing(params);
    case "health_names":
      return judgeHealthNames(params);
    case "health_blocking":
      return judgeHealthBlocking(params);
    default:
      return fail(
        "unknown_phase",
        `unknown dependency_probe phase: ${String(params.phase)}`);
  }
}

export interface DependencyProbeRequest {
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

export function dispatchDependencyProbe(
  request: DependencyProbeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.dependency_probe_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DependencyProbeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDependencyProbe(request),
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
