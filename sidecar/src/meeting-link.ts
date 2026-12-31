// Meeting link platform judgement core: the
// meeting-link judgement of the meetings face
// (Meet over Teams over Zoom platform priority
// regardless of where each link appears in the
// event text; no link means empty platform;
// join-hint variant selection; batch
// total/with_link/without_link/by_platform
// counts) as a deterministic plan. This core
// stores nothing and reads nothing -- Python
// keeps the calendar store as single truth and
// passes typed facts only: one meet/teams/zoom
// regex-hit boolean triple per event. Location,
// description and meeting URLs never cross IPC;
// Python refills the meeting URL locally by the
// chosen platform.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/meetings.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// meeting-link platform selection has ONE
// authority; the Python copy is deleted. Event
// order is kept: entries ascend in input order.
// Sidecar unavailable fails closed in Python: no
// meeting link verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: meeting links are read under the account
// gate the gateway owns and travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MeetingLinkCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MeetingLinkCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MeetingLinkCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function resolvePlan(params: Obj): Record<string, unknown> {
  const facts = Array.isArray(params.event_facts)
    ? params.event_facts
    : [];
  const entries: Record<string, unknown>[] = [];
  const byPlatform = { meet: 0, teams: 0, zoom: 0, none: 0 };
  let withLink = 0;
  for (let index = 0; index < facts.length; index += 1) {
    const fact = asObj(facts[index]);
    const platform =
      fact.meet === true
        ? "meet"
        : fact.teams === true
          ? "teams"
          : fact.zoom === true
            ? "zoom"
            : "";
    const hasLink = platform !== "";
    if (hasLink) withLink += 1;
    if (platform === "meet") byPlatform.meet += 1;
    else if (platform === "teams") byPlatform.teams += 1;
    else if (platform === "zoom") byPlatform.zoom += 1;
    else byPlatform.none += 1;
    entries.push({
      platform,
      has_link: hasLink,
      join_hint: hasLink ? "open" : "missing",
    });
  }
  return {
    entries,
    total: facts.length,
    with_link: withLink,
    without_link: facts.length - withLink,
    by_platform: byPlatform,
  };
}

export interface MeetingLinkRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchMeetingLink(
  request: MeetingLinkRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.meeting_link_space_id);
  switch (request.method) {
    case "resolve":
      return resolvePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown meeting link method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MeetingLinkRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMeetingLink(request),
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
