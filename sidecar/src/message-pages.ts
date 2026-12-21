// Thread message-page judgement core: which rows form a page, where
// the older cursor sits, and what an around-window provably covers,
// judged over a row skeleton the Python layer supplies.
//
// Upstream provenance: ported from Rakazo (Apache-2.0, commit
// 1cf4ae3349e602973d8212eb30edb941a26698b3)
// apps/api/src/threads/thread-message-pages.ts (loadMessagePage:
// exclusive `before` seq cursor with a pageSize+1 probe so
// olderCursor is the first returned seq exactly when an older page
// exists; around half-window [target-half, target+half] with
// coveredThroughSeq; ThreadMessagePage/ThreadMessage camelCase
// shapes, createdAt via Date.toISOString()).
// Directory-level licence: apps/api/package.json declares
// "license": "Apache-2.0", covered by the repository root LICENSE
// and NOTICE; no enterprise/ee/AGPL/BSL/SSPL code exists in these
// paths. See sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in
// src/integrations/rakazo/message_pages.py):
// - Prisma/provider orchestration is not ported: Python owns the
//   transcript store, principal isolation and SQL pre-limiting
//   (page_size+1 probe / around half-window plus one older marker),
//   and passes a row skeleton {seq, id?, role?, created_at?} in.
//   Message content never crosses IPC (1MB body cap, no content
//   egress surface): Python fills the text block by seq from its
//   own rows, a mechanical join, not a judgement.
// - Role mapping assistant->bot, unknown->system, the seq-<seq> id
//   fallback, botId only on bot rows, and the 1..200 page-size bound
//   are the JARVIS rules moved from Python into this core.
// - Peer-run/receipt filtering has no JARVIS equivalent (no peer
//   runs in the transcript store) and is not faked, same as the
//   deleted Python core.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts) and a payload
//   claiming a Space must claim the envelope Space. The chat-history
//   caller is principal-isolated in SQL and carries no real
//   space_id, so an explicitly unbound call travels under the
//   global_legacy bucket (account-email precedent); the bucket
//   grants nothing -- row visibility was decided by the caller.
// - When this core is unavailable the Python adapter fails closed
//   and never fabricates an empty page.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const MAX_PAGE_SIZE = 200;
export const GLOBAL_SPACE = "global_legacy";

const ROLE_MAP: Record<string, string> = {
  assistant: "bot",
  user: "user",
  bot: "bot",
  system: "system",
};

export class MessagePagesError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "MessagePagesError";
    this.reason = reason;
  }
}

export interface MessageRowSkeleton {
  seq: number;
  id?: unknown;
  role?: unknown;
  created_at?: unknown;
}

export interface ThreadMessageSkeleton {
  id: string;
  threadId: string;
  seq: number;
  role: string;
  createdAt: string;
  botId?: string;
}

function isoFromEpoch(value: unknown): string {
  const ts = typeof value === "number" && Number.isFinite(value)
    ? value
    : 0;
  return new Date(ts * 1000).toISOString();
}

export function toThreadMessageSkeleton(
  row: MessageRowSkeleton,
  threadId: string,
  botId?: string | null,
): ThreadMessageSkeleton {
  const seq = row.seq;
  const role = ROLE_MAP[String(row.role ?? "")] ?? "system";
  const rawId = typeof row.id === "string" && row.id ? row.id : "";
  const msg: ThreadMessageSkeleton = {
    id: rawId || `seq-${seq}`,
    threadId,
    seq,
    role,
    createdAt: isoFromEpoch(row.created_at),
  };
  if (role === "bot" && botId) msg.botId = botId;
  return msg;
}

function checkPageSize(pageSize: unknown): number {
  if (
    typeof pageSize !== "number" || !Number.isInteger(pageSize) ||
    pageSize < 1 || pageSize > MAX_PAGE_SIZE
  ) {
    throw new MessagePagesError(
      "invalid_page_size",
      `page_size must be 1..${MAX_PAGE_SIZE}`,
    );
  }
  return pageSize;
}

function checkRows(rows: unknown): MessageRowSkeleton[] {
  if (!Array.isArray(rows)) {
    throw new MessagePagesError("invalid_params", "rows must be an array");
  }
  for (const row of rows) {
    if (
      typeof row !== "object" || row === null ||
      typeof (row as MessageRowSkeleton).seq !== "number" ||
      !Number.isInteger((row as MessageRowSkeleton).seq)
    ) {
      throw new MessagePagesError(
        "invalid_params",
        "every row must carry an integer seq",
      );
    }
  }
  return rows as MessageRowSkeleton[];
}

function optionalInt(
  value: unknown,
  key: string,
): number | null {
  if (value === undefined || value === null) return null;
  if (typeof value !== "number" || !Number.isInteger(value)) {
    throw new MessagePagesError(
      "invalid_params",
      `${key} must be an integer or null`,
    );
  }
  return value;
}

export function loadMessagePage(params: {
  rows: MessageRowSkeleton[];
  thread_id: string;
  page_size?: number;
  before?: number | null;
  around_seq?: number | null;
  bot_id?: string | null;
}): Record<string, unknown> {
  const size = checkPageSize(params.page_size ?? 50);
  const ordered = [...params.rows].sort((a, b) => a.seq - b.seq);
  const aroundSeq = params.around_seq ?? null;
  if (aroundSeq !== null) {
    const half = Math.floor(size / 2);
    const minSeq = Math.max(0, aroundSeq - half);
    const maxSeq = aroundSeq + half;
    const window = ordered
      .filter((r) => r.seq >= minSeq && r.seq <= maxSeq)
      .slice(0, size);
    const windowFull = window.length >= size;
    const covered = windowFull && window.length
      ? window[window.length - 1].seq
      : maxSeq;
    const first = window[0];
    const hasOlder = !!first && ordered.some((r) => r.seq < first.seq);
    return {
      threadId: params.thread_id,
      messages: window.map((r) =>
        toThreadMessageSkeleton(r, params.thread_id, params.bot_id)
      ),
      olderCursor: hasOlder && first ? first.seq : null,
      coveredThroughSeq: covered,
    };
  }
  const before = params.before ?? null;
  const eligible = ordered.filter(
    (r) => before === null || r.seq < before,
  );
  // page_size+1 probe (upstream): one extra row proves an older page.
  const probe = eligible.slice(-(size + 1));
  const hasOlder = probe.length > size;
  const pageRows = hasOlder ? probe.slice(-size) : probe;
  return {
    threadId: params.thread_id,
    messages: pageRows.map((r) =>
      toThreadMessageSkeleton(r, params.thread_id, params.bot_id)
    ),
    olderCursor: hasOlder && pageRows.length ? pageRows[0].seq : null,
  };
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface MessagePagesRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    throw new MessagePagesError(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

function stringParam(
  params: Record<string, unknown>,
  key: string,
): string {
  const value = params[key];
  if (typeof value !== "string") {
    throw new MessagePagesError(
      "invalid_params",
      `${key} must be a string`,
    );
  }
  return value;
}

function optionalStringParam(
  params: Record<string, unknown>,
  key: string,
): string | null {
  const value = params[key];
  if (value === undefined || value === null) return null;
  if (typeof value !== "string") {
    throw new MessagePagesError(
      "invalid_params",
      `${key} must be a string or null`,
    );
  }
  return value;
}

export function dispatchMessagePages(
  request: MessagePagesRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) {
    throw new MessagePagesError("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  switch (request.method) {
    case "load_message_page":
      return loadMessagePage({
        rows: checkRows(params.rows),
        thread_id: stringParam(params, "thread_id"),
        page_size: params.page_size === undefined
          ? undefined
          : checkPageSize(params.page_size),
        before: optionalInt(params.before, "before"),
        around_seq: optionalInt(params.around_seq, "around_seq"),
        bot_id: optionalStringParam(params, "bot_id"),
      });
    case "to_thread_message": {
      const rows = checkRows([params.row]);
      return {
        ...toThreadMessageSkeleton(
          rows[0],
          stringParam(params, "thread_id"),
          optionalStringParam(params, "bot_id"),
        ),
      };
    }
    default:
      throw new MessagePagesError(
        "unknown_method",
        `unknown message pages method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports dispatchMessagePages
// instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MessagePagesRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchMessagePages(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
