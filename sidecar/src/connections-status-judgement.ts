// Connections status judgement core: the
// deterministic verdicts behind
// src/integrations/connections.py -- the seven
// platform entries in fixed order with their
// source mapping (gmail/calendar share the one
// google probe, github, whatsapp, slack, meet,
// jiefuai), the spread override order (platform
// / display_name first, source items next,
// capabilities / not_connected_note last), the
// meet derivation from the google probe
// (configured pass-through, status from the
// second configured probe, missing from the
// third: empty when configured, else first
// missing entry, else the default token name,
// setup_steps pass-through), the jiefuai preset
// shape, and single-platform lookup (first
// entry whose platform equals the normalized
// key, else no match). The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes staged in
// the old order (google, spread extraction,
// github, whatsapp, slack, meet google
// re-probe with three configured probes, local
// refill by index, lookup equality probes) and
// extracts typed facts only: source item
// counts, meet truthiness booleans and lookup
// equality booleans. Status values, key names,
// platform text and any credential-adjacent
// content never cross IPC and are refilled
// locally by index; the constant labels /
// capabilities / notes are local refill data
// selected by the entry plan this core returns.
// A core outage fails closed: no connection
// verdict is fabricated. Cold path only: the
// GET /v1/connections status surface.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no enterprise/
// ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// connection-route contract, moved here
// verbatim. Quirks preserved: gmail and
// calendar spread the same single google probe
// while meet re-probes google, a source item
// named platform/display_name overrides the
// fixed pair but capabilities /
// not_connected_note always win, meet probes
// configured three times (value, status,
// missing) so an exotic mapping can disagree
// with itself, missing falls back to the
// default token name only when the missing
// list is falsy, lookup compares the final
// (possibly overridden) platform value and
// the first match wins. Equality / truthiness
// of exotic objects is probed locally exactly
// as legacy; only the resulting booleans cross.
// Registered narrowing: lookup equality is
// probed for all seven entries before the
// verdict, so an exotic platform __eq__ side
// effect beyond the first match is not
// reproduced (legacy stopped at the match).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the status surface is
// owner-global and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ConnectionsStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ConnectionsStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ConnectionsStatusCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `connections status fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `connections status fact ${key} is not boolean`);
  }
  return value;
}

function countFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `connections status fact ${key} is not a count`);
  }
  return value;
}

// Meet derivation: status from the second
// configured probe, missing from the third.
// missing_truthy is probed only when the third
// configured probe is falsy (null otherwise).
function meetVerdict(params: Record<string, unknown>): Verdict {
  const statusConfigured = boolFact(params, "status_configured");
  const missingConfigured = boolFact(params, "missing_configured");
  const missingTruthy = nullableBoolFact(params, "missing_truthy");
  if (missingConfigured && missingTruthy !== null) {
    return fail("bad_facts", "missing probed while configured");
  }
  if (!missingConfigured && missingTruthy === null) {
    return fail("bad_facts", "missing not probed while unconfigured");
  }
  return {
    slots: [
      "configured", "status", "route", "route_label", "risk",
      "missing", "bot_joins_meeting", "bot_joins_note",
      "setup_steps",
    ],
    status: statusConfigured ? "configured" : "not_configured",
    missing_kind: missingConfigured
      ? "empty"
      : missingTruthy ? "first" : "default",
  };
}

function jiefuaiVerdict(): Verdict {
  return {
    slots: [
      "configured", "status", "route", "route_label", "risk",
      "missing", "verified", "verification_note", "setup_steps",
    ],
  };
}

// Seven entries, fixed order, source mapping
// and constant-set index per entry. The slot
// template is the spread override order.
const ENTRY_PLAN = [
  { source: "google_gmail", const_set: 0 },
  { source: "google_calendar", const_set: 1 },
  { source: "github", const_set: 2 },
  { source: "whatsapp", const_set: 3 },
  { source: "slack", const_set: 4 },
  { source: "meet", const_set: 5 },
  { source: "jiefuai", const_set: 6 },
];

function statusesPhase(params: Record<string, unknown>): Verdict {
  const counts = asObj(params.counts);
  for (const source of ["google_gmail", "google_calendar", "github", "whatsapp", "slack"]) {
    countFact(counts, source);
  }
  return {
    action: "statuses",
    meet: meetVerdict(asObj(params.meet)),
    jiefuai: jiefuaiVerdict(),
    slot_order: [
      "platform", "display_name", "source",
      "capabilities", "not_connected_note",
    ],
    entries: ENTRY_PLAN.map((entry) => ({ ...entry })),
  };
}

function lookupPhase(params: Record<string, unknown>): Verdict {
  const raw = params.matches;
  if (!Array.isArray(raw) || raw.length !== ENTRY_PLAN.length) {
    return fail("bad_facts", "lookup matches must cover seven entries");
  }
  const matches = raw.map((value, index) => {
    if (typeof value !== "boolean") {
      return fail(
        "bad_facts", `lookup match ${index} is not boolean`);
    }
    return value;
  });
  const index = matches.indexOf(true);
  return { action: "lookup", index: index < 0 ? null : index };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "connections_status") {
    return fail(
      "unknown_method",
      `unknown connections status method: ${method}`);
  }
  switch (params.phase) {
    case "meet":
      return { action: "meet", ...meetVerdict(params) };
    case "jiefuai":
      return { action: "jiefuai", ...jiefuaiVerdict() };
    case "statuses":
      return statusesPhase(params);
    case "lookup":
      return lookupPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown connections status phase: ${String(params.phase)}`,
      );
  }
}

export interface ConnectionsStatusRequest {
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

export function dispatchConnectionsStatus(
  request: ConnectionsStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.connections_status_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ConnectionsStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchConnectionsStatus(request),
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
