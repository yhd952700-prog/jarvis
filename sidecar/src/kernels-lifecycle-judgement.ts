// Kernels lifecycle judgement core: the deterministic
// verdicts behind gateway kernels pause/resume drive
// (POST /v1/kernels/{name}/pause and .../resume,
// admin-only cold writes) -- unknown kernel 404,
// factory-only (no canonical instance) 409, instance
// not present 409 with the per-action no-instance
// reason selection, illegal state transition 409,
// and success done-key (paused/resumed) selection.
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python probes the kernel registry in
// the old order, extracting typed facts only
// (entry/reason/instance presence booleans and the
// pause/resume action literal), in phases so the
// accessor is never called for an unknown or
// factory-only kernel and the action runs only
// after a proceed verdict. Kernel name, reason text,
// lifecycle value and exception text never cross
// IPC and are refilled locally; registry probes,
// the instance action call and HTTP shaping stay
// Python probe/data-plane work. A core outage fails
// closed before any action: no verdict is
// fabricated and success is never faked.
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
// Python registry/attribute probes and the action
// call stay Python; only their typed facts enter
// IPC. Quirks preserved: entry.reason is probed
// twice (truthiness, then the detail value) so an
// evil attribute keeps its old semantics, the
// no-instance reason differs per action, illegal
// transitions carry the kernel's own error text
// locally, and success reports the post-action
// lifecycle value probed locally. Narrowing: only
// the pause/resume actions the two endpoints pass
// are accepted; any other action literal is refused
// (the old helper would have getattr-called it, but
// no production caller passes one).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine kernels have no Space owner,
// so calls travel under the global_legacy envelope;
// a payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KernelsLifecycleCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KernelsLifecycleCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KernelsLifecycleCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function actionOf(params: Record<string, unknown>): string {
  const action = params.action;
  if (action !== "pause" && action !== "resume") {
    return fail(
      "bad_facts",
      "kernels fact action is not pause/resume");
  }
  return action;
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

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "drive") {
    return fail(
      "unknown_method",
      `unknown kernels lifecycle method: ${method}`);
  }
  const action = actionOf(params);
  if (params.phase === "entry") {
    return boolFact(params, "entry_present")
      ? { outcome: "probe_reason" }
      : { outcome: "unknown_kernel", status_code: 404,
          error: "unknown_kernel" };
  }
  if (params.phase === "reason") {
    return boolFact(params, "reason_present")
      ? { outcome: "factory_only", status_code: 409,
          error: "factory_only_no_canonical_instance" }
      : { outcome: "probe_instance" };
  }
  if (params.phase === "instance") {
    return boolFact(params, "instance_present")
      ? { outcome: "proceed", action }
      : { outcome: "no_instance", status_code: 409,
          error: "no_instance_present",
          reason_code: action === "pause" ? 0 : 1 };
  }
  if (params.phase === "outcome") {
    if (params.kind === "illegal") {
      return { outcome: "illegal_state_transition",
        status_code: 409,
        error: "illegal_state_transition" };
    }
    if (params.kind === "success") {
      return { outcome: "done",
        done_key: action === "pause" ? "paused" : "resumed" };
    }
    return fail(
      "bad_facts",
      "kernels fact kind is not illegal/success");
  }
  return fail(
    "unknown_phase",
    `unknown kernels lifecycle phase: ${String(params.phase)}`);
}

export interface KernelsLifecycleRequest {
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

export function dispatchKernelsLifecycle(
  request: KernelsLifecycleRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.kernels_lifecycle_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KernelsLifecycleRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKernelsLifecycle(request),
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
