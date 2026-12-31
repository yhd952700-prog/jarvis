// Kernels snapshot judgement core: the deterministic
// verdicts behind the kernel registry snapshot /
// uninitialized-gap read surface (GET /v1/kernels,
// admin cold read) -- per-kernel has_instance,
// lifecycle normalisation source (null / enum value /
// str), absent-instance reason selection (entry
// reason vs the not-yet-created default), and
// uninitialized-but-present gap inclusion. The former
// Python judgement in src/kernels/_registry.py
// (snapshot / uninitialized_but_present /
// _lifecycle_value) is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes registry entries in the old order,
// extracting typed facts only (instance/reason
// presence booleans, lifecycle kind, gap identity
// booleans), in phases so attribute probes keep
// their old sequence. Kernel name, target class
// name, reason text, lifecycle value and exception
// text never cross IPC and are refilled locally;
// registry probes stay Python data-plane work, and
// the execute-class initialize/shutdown/pause/resume
// drivers stay Python. A core outage fails closed:
// no snapshot verdict is fabricated.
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
// Python registry/attribute probes stay Python; only
// their typed facts enter IPC. Quirks preserved:
// factory-only entries report lifecycle null with
// their entry reason (never faked UNINITIALIZED /
// READY), a present instance with lifecycle None or
// UNINITIALIZED is reported in the gap list, and a
// non-enum lifecycle is stringified locally.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine kernels have no Space owner,
// so calls travel under the global_legacy envelope;
// a payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KernelsSnapshotCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KernelsSnapshotCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KernelsSnapshotCoreError(reason, message, params);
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
  if (method === "snapshot") {
    if (params.phase === "entry") {
      return boolFact(params, "instance_present")
        ? { outcome: "present", has_instance: true }
        : { outcome: "absent", has_instance: false };
    }
    if (params.phase === "reason") {
      return boolFact(params, "reason_present")
        ? { outcome: "reason_entry", reason_source: "entry" }
        : { outcome: "reason_default", reason_source: "default" };
    }
    if (params.phase === "lifecycle") {
      if (params.kind === "none") {
        return { outcome: "lifecycle_null",
          lifecycle_source: "null" };
      }
      if (params.kind === "enum") {
        return { outcome: "lifecycle_enum",
          lifecycle_source: "enum_value" };
      }
      if (params.kind === "other") {
        return { outcome: "lifecycle_str",
          lifecycle_source: "str" };
      }
      return fail(
        "bad_facts",
        "kernels fact kind is not none/enum/other");
    }
    return fail(
      "unknown_phase",
      `unknown kernels snapshot phase: ${String(params.phase)}`);
  }
  if (method === "gap") {
    if (params.phase === "entry") {
      return boolFact(params, "instance_present")
        ? { outcome: "probe_lifecycle" }
        : { outcome: "skip", include: false };
    }
    if (params.phase === "lifecycle") {
      const include = boolFact(params, "is_none")
        || boolFact(params, "is_uninitialized");
      return include
        ? { outcome: "include", include: true }
        : { outcome: "exclude", include: false };
    }
    return fail(
      "unknown_phase",
      `unknown kernels gap phase: ${String(params.phase)}`);
  }
  return fail(
    "unknown_method",
    `unknown kernels snapshot method: ${method}`);
}

export interface KernelsSnapshotRequest {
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

export function dispatchKernelsSnapshot(
  request: KernelsSnapshotRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.kernels_snapshot_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KernelsSnapshotRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKernelsSnapshot(request),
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
