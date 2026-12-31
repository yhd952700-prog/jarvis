// Chat navigation judgement core: the open-view
// judgement of the chat-nav face (an explicit
// open/show intent is required, then the first
// page in catalogue order whose trigger phrases
// hit wins; no intent, no text or no hit never
// navigates) as a deterministic plan. This core
// stores nothing and reads nothing -- Python
// keeps the phrase catalogue and titles as single
// truth and passes typed facts only: has_text and
// open_hint booleans plus one phrase-hit boolean
// per catalogue page. The user's chat text, the
// phrases and the titles never cross IPC; Python
// refills page_id/hash/title locally.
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
// in src/gateway/chat_nav.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// chat navigation has ONE authority; the Python
// copy is deleted. Catalogue order is judgement,
// not data layout: Operations precedes Overview
// so the enterprise-overview phrase is never
// swallowed by the plain overview, and workbench
// precedes the approval phrases' neighbours for
// the same first-hit reason. Sidecar unavailable
// fails closed in Python: no navigation verdict
// is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: chat navigation is owner-global (the
// gateway owns the owner gate) and travels under
// the global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ChatNavCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ChatNavCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ChatNavCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Catalogue order is the judgement: first hit in
// this order wins. Python's PAGES keys must stay
// in exactly this order (pinned by pytest).
const PAGE_ORDER = [
  "workbench",
  "ops",
  "TasksAudit",
  "Reminders",
  "Files",
  "Office",
  "CapabilityCenter",
  "Knowledge",
  "Operations",
  "Overview",
  "settings",
  "MyAccountSecurity",
  "Backup",
  "About",
  "SystemDiagnostics",
  "MembersPermissions",
  "connections",
  "governance",
] as const;

function resolvePlan(params: Obj): Record<string, unknown> {
  const noMatch = { matched: false, page_id: null, page_index: -1 };
  if (params.has_text !== true || params.open_hint !== true) {
    return noMatch;
  }
  const pageHits = Array.isArray(params.page_hits)
    ? params.page_hits
    : [];
  for (let index = 0; index < PAGE_ORDER.length; index += 1) {
    if (pageHits[index] === true) {
      return {
        matched: true,
        page_id: PAGE_ORDER[index],
        page_index: index,
      };
    }
  }
  return noMatch;
}

export interface ChatNavRequest {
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

export function dispatchChatNav(
  request: ChatNavRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.chat_nav_space_id);
  switch (request.method) {
    case "resolve":
      return resolvePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown chat nav method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ChatNavRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchChatNav(request),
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
