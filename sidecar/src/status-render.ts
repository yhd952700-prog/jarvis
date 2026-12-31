// Status render core: the CLI status human-reading
// judgement (uptime decomposition into days/hours/
// minutes/secs with the day/hour/minute/second tier;
// per-section known/unknown mode with the gateway
// asymmetry -- gateway is known only when alive, every
// other section is unknown only when it says unknown;
// backup time source text-vs-epoch; encrypted label;
// unknown-fields presence) as deterministic verdicts.
// This core stores nothing and reads nothing -- Python
// keeps the status payload, all rendering text, paths,
// pids, backup ids, diagnosis text and time/byte
// formatting (datetime / rich authorities) as single
// truth and passes typed facts only: section status
// enum buckets, float() conversion outcomes for the
// two uptimes and presence booleans. Paths, ids, user
// text and credentials never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/cli/status_commands.py): the rules are JARVIS's
// own judgement, moved here verbatim so status-render
// classification has ONE authority; the Python copy is
// deleted. Quirks preserved: uptime rounds toward
// zero then Python floor-divmods (negative uptime
// renders -1 day 23 hours 59 minutes, not a clamped
// zero); a float() conversion failure is the unknown
// tier, but inf/nan converted fine and then raised in
// int() -- overflow/value error kinds are returned so
// Python re-raises exactly as before; the gateway
// uptime error only surfaces when the gateway section
// is known (alive), matching the old render order.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// status rendering is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no render verdict is
// fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class StatusRenderCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "StatusRenderCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new StatusRenderCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function pyDivmod(a: bigint, b: bigint): [bigint, bigint] {
  let q = a / b;
  let r = a % b;
  if (r !== 0n && (r < 0n) !== (b < 0n)) {
    q -= 1n;
    r += b;
  }
  return [q, r];
}

function uptimeVerdict(fact: unknown, surfaceError: boolean): Obj {
  const f = asObj(fact);
  if (f.state !== "value") {
    return {
      state: "unknown", tier: null, days: null, hours: null,
      minutes: null, secs: null, error_kind: null,
    };
  }
  if (f.special === "inf" || f.special === "-inf" || f.special === "nan") {
    return {
      state: "error", tier: null, days: null, hours: null,
      minutes: null, secs: null,
      error_kind: surfaceError
        ? (f.special === "nan" ? "value" : "overflow")
        : null,
    };
  }
  const value = typeof f.value === "number" ? f.value : 0;
  const total = BigInt(value < 0 ? Math.ceil(value) : Math.floor(value));
  const [days, remDay] = pyDivmod(total, 86400n);
  const [hours, remHour] = pyDivmod(remDay, 3600n);
  const [minutes, secs] = pyDivmod(remHour, 60n);
  const tier = days !== 0n
    ? "days"
    : hours !== 0n
      ? "hours"
      : minutes !== 0n
        ? "minutes"
        : "seconds";
  return {
    state: "ok",
    tier,
    days: days.toString(),
    hours: hours.toString(),
    minutes: minutes.toString(),
    secs: secs.toString(),
    error_kind: null,
  };
}

function renderVerdict(params: Obj): Obj {
  const gatewayKnown = params.gateway_status === "alive";
  const mode = (status: unknown): string =>
    status === "unknown" ? "unknown" : "known";
  return {
    gateway_mode: gatewayKnown ? "known" : "unknown",
    runners_mode: mode(params.runners_status),
    queue_mode: mode(params.queue_status),
    backup_mode: mode(params.backup_status),
    disk_mode: mode(params.disk_status),
    rate_mode: mode(params.rate_status),
    death_mode: mode(params.death_status),
    backup_time_source:
      params.backup_timestamp_text_present === true ? "text" : "epoch",
    encrypted_label: params.backup_encrypted === true,
    unknown_fields_present: params.unknown_fields_present === true,
    uptime: uptimeVerdict(params.uptime, true),
    gateway_uptime: uptimeVerdict(params.gateway_uptime, gatewayKnown),
  };
}

export interface StatusRenderRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchStatusRender(
  request: StatusRenderRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.status_render_space_id);
  switch (request.method) {
    case "render":
      return renderVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown status render method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as StatusRenderRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchStatusRender(request),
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
