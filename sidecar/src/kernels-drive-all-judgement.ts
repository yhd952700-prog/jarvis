// Kernels drive-all judgement core: the deterministic
// verdicts behind the kernel registry bulk lifecycle
// drivers (initialize_all / shutdown_all / pause_all /
// resume_all, admin cold write) -- per-kernel absent
// bucket selection (no-canonical vs skipped-not-
// present), drive outcome bucket (done vs errors),
// and the result key per action. The former Python
// judgement in src/kernels/_registry.py (_drive_all)
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python probes
// registry entries in the old order (accessor, then
// entry.reason only when absent, then the action
// call), extracting typed facts only (instance/reason
// presence booleans, outcome kind, action enum).
// Kernel name, reason text and exception text never
// cross IPC and are refilled locally; registry probes
// and the action calls stay Python data-plane work.
// A core outage fails closed before the action call:
// no drive verdict is fabricated.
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
// Python registry/action probes stay Python; only
// their typed facts enter IPC. Quirks preserved:
// factory-only entries (absent with a reason) land in
// no_canonical_instance, absent lazy singletons in
// skipped_not_present, an Exception from the action
// is recorded in errors (never swallowed, never
// faked as done), and BaseException propagates in
// Python before any outcome verdict is requested.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine kernels have no Space owner,
// so calls travel under the global_legacy envelope;
// a payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KernelsDriveAllCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KernelsDriveAllCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KernelsDriveAllCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  params: Record<string, unknown>,
  field: string,
): boolean {
  const value = params[field];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `kernels fact ${field} is not boolean`);
  }
  return value;
}

const RESULT_KEYS: Record<string, string> = {
  initialize: "initialized",
  shutdown: "shutdown",
  pause: "paused",
  resume: "resumed",
};

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "drive") {
    return fail(
      "unknown_method",
      `unknown kernels drive-all method: ${method}`);
  }
  if (params.phase === "entry") {
    return boolFact(params, "instance_present")
      ? { outcome: "drive" }
      : { outcome: "probe_reason" };
  }
  if (params.phase === "absent") {
    return boolFact(params, "reason_present")
      ? { outcome: "no_canonical",
          bucket: "no_canonical_instance" }
      : { outcome: "skipped", bucket: "skipped_not_present" };
  }
  if (params.phase === "outcome") {
    if (params.kind === "success") {
      return { outcome: "done", bucket: "done" };
    }
    if (params.kind === "error") {
      return { outcome: "error", bucket: "errors" };
    }
    return fail(
      "bad_facts",
      "kernels fact kind is not success/error");
  }
  if (params.phase === "result_key") {
    const key = RESULT_KEYS[String(params.action)];
    if (!key) {
      return fail(
        "bad_facts",
        "kernels fact action is not a drive action");
    }
    return { outcome: "result_key", result_key: key };
  }
  return fail(
    "unknown_phase",
    `unknown kernels drive-all phase: ${String(params.phase)}`);
}

export interface KernelsDriveAllRequest {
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

export function dispatchKernelsDriveAll(
  request: KernelsDriveAllRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.kernels_drive_all_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KernelsDriveAllRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKernelsDriveAll(request),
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
