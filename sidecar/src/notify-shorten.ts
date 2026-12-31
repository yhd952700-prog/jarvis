// Notify shorten core: the notification text shortening
// judgement (Python-whitespace split collapse to single
// spaces, whole-value return at or under the limit,
// limit-1 truncation with trailing-space strip and
// ellipsis, zero/negative limit slice quirks, float/other
// limit TypeError order) as a deterministic unit plan.
// This core stores nothing and reads nothing -- Python
// keeps the notification text itself and push delivery as
// single truth and passes typed facts only: per-codepoint
// whitespace class and the limit kind/value. The text
// never crosses IPC; kept indices map back locally
// (-1 = inserted space).
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/tasks/notify_text.py): the rules are JARVIS's own
// judgement, moved here verbatim so notification text
// shortening has ONE authority; the Python copy is
// deleted. Quirks preserved: whitespace runs collapse
// before the length check (the limit counts collapsed
// codepoints), truncation slices value[:limit-1] with
// Python slice semantics (zero/negative limits keep
// value[:negative] behaviour), the trailing strip only
// removes the inserted space, a float limit compares
// fine but raises the slice TypeError when truncating,
// and a non-numeric limit raises the comparison
// TypeError first. Sidecar unavailable fails closed in
// Python: notification refuses instead of fabricating
// text.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// shortening judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class NotifyShortenCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "NotifyShortenCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new NotifyShortenCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function numArray(value: unknown): number[] {
  return Array.isArray(value)
    ? value.map((v) => (typeof v === "number" ? v : 0))
    : [];
}

// Per-codepoint classes from the Python fact extractor.
const CLS_TEXT = 0;
const CLS_SPACE = 1;

function shortenVerdict(p: Obj): Record<string, unknown> {
  const classes = numArray(p.classes);
  const limitKind = typeof p.limit_kind === "string" ? p.limit_kind : "other";
  const limitText = typeof p.limit_text === "string" ? p.limit_text : "";

  // 1. Collapse: " ".join(text.split()) -- whitespace runs
  //    become one inserted space (-1), ends strip.
  const units: number[] = [];
  let pendingSpace = false;
  for (let i = 0; i < classes.length; i++) {
    if (classes[i] === CLS_SPACE) {
      if (units.length > 0) pendingSpace = true;
    } else if (classes[i] === CLS_TEXT) {
      if (pendingSpace) units.push(-1);
      pendingSpace = false;
      units.push(i);
    }
  }

  // 2. len(value) <= limit, with the old TypeError order:
  //    non-numeric limit fails the comparison itself.
  if (limitKind === "other") {
    return { units: [], ellipsis: false, error: "limit_compare" };
  }
  if (limitKind === "float") {
    const limit =
      limitText === "inf"
        ? Infinity
        : limitText === "-inf"
          ? -Infinity
          : Number(limitText);
    if (units.length <= limit) return { units, ellipsis: false };
    // Truncating slices value[:limit-1]: float slice raises.
    return { units: [], ellipsis: false, error: "slice_type" };
  }

  // 3. Integer limit (bool arrives as 0/1): whole value at
  //    or under the limit, else Python slice value[:limit-1]
  //    (negative end counts from the tail), rstrip the
  //    inserted space, ellipsis.
  let limit: bigint;
  try {
    limit = BigInt(limitText);
  } catch {
    return { units: [], ellipsis: false, error: "limit_compare" };
  }
  if (BigInt(units.length) <= limit) return { units, ellipsis: false };
  let end = limit - 1n;
  if (end < 0n) end += BigInt(units.length);
  if (end < 0n) end = 0n;
  if (end > BigInt(units.length)) end = BigInt(units.length);
  const cut = units.slice(0, Number(end));
  while (cut.length > 0 && cut[cut.length - 1] === -1) cut.pop();
  return { units: cut, ellipsis: true };
}

export interface NotifyShortenRequest {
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

export function dispatchNotifyShorten(
  request: NotifyShortenRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.notify_shorten_space_id);
  switch (request.method) {
    case "shorten":
      return shortenVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown notify shorten method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as NotifyShortenRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchNotifyShorten(request),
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
