// Kernels registry lookup judgement core: the
// deterministic verdicts behind the kernel
// registry lookups (get_entry / _read_private in
// src/kernels/_registry.py, admin cold paths via
// gateway pause/resume and the registry snapshot /
// drive-all accessors) -- found vs missing for a
// named entry, present vs absent for a private
// singleton probe. The former Python judgement in
// src/kernels/_registry.py is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes in the old order
// (dict lookup with its hash/eq probes, getattr
// with its descriptor probes) and extracts typed
// facts only (present boolean). The kernel name,
// entry and private value never cross IPC; they
// stay Python data-plane values, returned or
// withheld per this verdict. A core outage fails
// closed: no lookup verdict is fabricated.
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
// Python probe execution stays Python; only the
// present fact enters IPC. Quirks preserved: an
// unhashable name raises from the dict probe
// before any verdict, a missing attribute and a
// present-but-None private both read absent, and
// unknown methods / non-boolean facts are
// refused, never faked as found.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine kernels have no Space owner,
// so calls travel under the global_legacy envelope;
// a payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KernelsRegistryLookupCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KernelsRegistryLookupCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KernelsRegistryLookupCoreError(reason, message, params);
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
  if (method !== "get_entry" && method !== "read_private") {
    return fail(
      "unknown_method",
      `unknown kernels registry lookup method: ${method}`);
  }
  if (typeof params.present !== "boolean") {
    return fail(
      "bad_facts",
      "kernels registry lookup fact present is not a boolean");
  }
  if (method === "get_entry") {
    return { outcome: params.present ? "found" : "missing" };
  }
  return { outcome: params.present ? "present" : "absent" };
}

export interface KernelsRegistryLookupRequest {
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

export function dispatchKernelsRegistryLookup(
  request: KernelsRegistryLookupRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.kernels_registry_lookup_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KernelsRegistryLookupRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKernelsRegistryLookup(request),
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
