// Kernels transition judgement core: the deterministic
// verdicts behind the kernel base lifecycle
// transitions (Kernel.pause / Kernel.resume in
// src/kernels/_base.py, inherited by all 14 kernels,
// admin cold write via the kernels gateway and the
// registry bulk drivers) -- pause legal only from
// READY / UNINITIALIZED, resume legal only from
// PAUSED, and the target state per action. The
// former Python judgement in src/kernels/_base.py
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python probes
// lifecycle in the old order, extracting typed
// facts only (action enum, pause tuple-membership
// probe boolean, resume identity probe boolean).
// The lifecycle value and the error text never
// cross IPC and are refilled locally; the state
// assignment stays Python data-plane work. A core
// outage fails closed before any state change: no
// transition verdict is fabricated.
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
// Python lifecycle probes stay Python; only their
// typed facts enter IPC. Quirks preserved: pause
// legality is the old tuple-membership (equality)
// probe, resume legality is the old identity probe,
// an illegal transition is refused (never faked as
// done) and Python raises KernelStateError with the
// locally refilled lifecycle text.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine kernels have no Space owner,
// so calls travel under the global_legacy envelope;
// a payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KernelsTransitionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KernelsTransitionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KernelsTransitionCoreError(reason, message, params);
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

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "transition") {
    return fail(
      "unknown_method",
      `unknown kernels transition method: ${method}`);
  }
  if (params.action === "pause") {
    return boolFact(params, "in_legal_set")
      ? { outcome: "allow", target_state: "paused" }
      : { outcome: "refuse" };
  }
  if (params.action === "resume") {
    return boolFact(params, "is_paused")
      ? { outcome: "allow", target_state: "ready" }
      : { outcome: "refuse" };
  }
  return fail(
    "bad_facts",
    "kernels fact action is not a transition action");
}

export interface KernelsTransitionRequest {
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

export function dispatchKernelsTransition(
  request: KernelsTransitionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.kernels_transition_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KernelsTransitionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKernelsTransition(request),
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
