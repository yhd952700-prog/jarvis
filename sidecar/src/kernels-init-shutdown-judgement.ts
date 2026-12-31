// Kernels init/shutdown judgement core: the
// deterministic verdicts behind the kernel base
// initialize / shutdown transitions
// (Kernel.initialize / Kernel.shutdown in
// src/kernels/_base.py, inherited by all 14
// kernels, admin cold write via the registry bulk
// drivers initialize_all / shutdown_all) -- the
// target state per action (initialize -> ready,
// shutdown -> stopped), unconditional from any
// prior state. The former Python judgement in
// src/kernels/_base.py is deleted; this core is
// the ONE authority. It stores nothing and reads
// nothing -- Python probes nothing and extracts
// typed facts only (action enum). The lifecycle
// value is never read and never crosses IPC; the
// state assignment stays Python data-plane work.
// A core outage fails closed before any state
// change: no transition verdict is fabricated.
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
// Python lifecycle handling stays Python; only the
// action fact enters IPC. Quirks preserved:
// initialize / shutdown were unconditional
// assignments that never read the prior lifecycle
// (an evil lifecycle property stays untouched),
// and an unknown action is refused, never faked
// as done.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine kernels have no Space owner,
// so calls travel under the global_legacy envelope;
// a payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KernelsInitShutdownCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KernelsInitShutdownCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KernelsInitShutdownCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "transition") {
    return fail(
      "unknown_method",
      `unknown kernels init/shutdown method: ${method}`);
  }
  if (params.action === "initialize") {
    return { outcome: "allow", target_state: "ready" };
  }
  if (params.action === "shutdown") {
    return { outcome: "allow", target_state: "stopped" };
  }
  return fail(
    "bad_facts",
    "kernels fact action is not an init/shutdown action");
}

export interface KernelsInitShutdownRequest {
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

export function dispatchKernelsInitShutdown(
  request: KernelsInitShutdownRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.kernels_init_shutdown_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KernelsInitShutdownRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKernelsInitShutdown(request),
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
