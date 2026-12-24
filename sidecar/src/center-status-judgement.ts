// Center-status judgement core: the deterministic
// verdicts behind src/integrations/center_status.py
// -- the connected gate (a missing center collapses
// to False without probing, a probe error collapses
// to False, otherwise the probe result passes
// through uncoerced) and the connection status dict
// skeleton (configured / not_configured selection
// by truthiness, fixed route and risk, field order).
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes (center None
// identity, the account_connected call, configured
// truthiness, in the old order) as the data plane,
// passing typed facts only (booleans); the center
// object, service id, space id value, probe result,
// route label, source, missing/setup lists and
// exception text never cross IPC and are refilled
// locally by identity. A core outage fails closed
// and no center-status verdict is fabricated (not
// even the center-None False). Cold path only:
// settings / connections status reads.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// connection-center status contract, moved here
// verbatim. Quirks preserved: center None returns
// False and never probes; every probe Exception
// (import failure included) collapses to False
// while BaseException still propagates locally; a
// successful probe result returns as-is, never
// coerced to bool; the status dict keeps the
// configured value and the missing/setup lists by
// identity, selecting only the status string by
// truthiness. Narrowing registered: evil
// truthiness of configured and the probe call
// itself keep their Python probes locally in the
// old order; this core selects the verdict form
// for the extracted facts; account_connected
// stays the Python-side probe (credential face
// never crosses IPC).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: a connected judgement with an
// explicit space_id travels under that real Space
// envelope, otherwise (and for the status dict)
// under the global_legacy envelope; a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CenterStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CenterStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CenterStatusCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function connectedGate(params: Record<string, unknown>): Verdict {
  if (params.center_is_none === true) {
    return { action: "false" };
  }
  if (params.probe_error === true) {
    return { action: "false" };
  }
  return { action: "probe_result" };
}

function statusDictGate(params: Record<string, unknown>): Verdict {
  return {
    action: "status_dict",
    status:
      params.configured_truthy === true
        ? "configured"
        : "not_configured",
    route: "official_api",
    risk: "low",
    keys: [
      "configured",
      "status",
      "route",
      "route_label",
      "risk",
      "source",
      "missing",
      "setup_steps",
    ],
  };
}

export interface CenterStatusRequest {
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

export function dispatchCenterStatus(
  request: CenterStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.center_status_space_id);
  switch (request.method) {
    case "center_status_judgement":
      switch (params.phase) {
        case "connected":
          return connectedGate(params);
        case "status_dict":
          return statusDictGate(params);
        default:
          return fail(
            "bad_phase",
            `unknown center status phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown center status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CenterStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCenterStatus(request),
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
