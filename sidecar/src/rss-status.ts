// RSS status core: the RSS monitor view judgement
// (entries: Space filter, descending stable sort by
// (float(published_at or 0), float(fetched_at or 0)),
// then rows[:max(int(limit), 0)] if limit else [];
// status: Space-filtered subscription / enabled /
// failing counts, first-load entry count, latest entry
// pick with its title gate and published-or-fetched
// latest_at field choice) as deterministic verdicts.
// This core stores nothing and reads nothing -- Python
// keeps the subscription/entry ledger as single truth
// and passes typed facts only: identity-encoded Space
// and last_status codes, enabled / has-title /
// published-truthiness booleans, float-conversion
// outcome facts for the two timestamps, and the
// int(limit) conversion outcome. Entry titles, urls,
// guids, subscription names, Space ids and credentials
// never cross IPC; passthrough values stay Python-side
// by row index.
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
// src/ai/rss_monitor.py list_entries/status):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: the
//   sort (and its float-conversion errors, in kept-row
//   order, published before fetched) runs before the
//   limit is even looked at, a falsy limit returns no
//   rows, status reloads the ledger for the latest
//   pick while its counts come from the first load,
//   a latest entry without a title is a KeyError, and
//   latest_at falls back from a falsy published_at to
//   fetched_at. The descending sort reproduces Python
//   list.sort(reverse=True) (reverse, stable ascending,
//   reverse), including tuple ordering where an identical
//   NaN object compares equal and falls through to the
//   second element while distinct NaN objects are
//   incomparable (nan_code identity fact).
// - Fact encoding is Python-side shape conversion only:
//   string Space/status values identity-encode to
//   integer codes (non-strings can never equal the
//   string Space or a failure status, so they encode
//   as -1), timestamps become float(value or 0)
//   outcome facts, and the limit becomes its
//   truthiness plus int(limit) outcome. Non-dict
//   ledger rows raise in the adapter's data access
//   exactly as the old judgement's .get calls did;
//   custom objects with side-effecting
//   __bool__/__eq__/__float__ are outside the typed
//   surface.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the caller's real Space (the
//   RSS ledger is Space-isolated). Sidecar unavailable
//   fails closed in Python: the call raises, no RSS
//   view is fabricated. Ledger reads and row rendering
//   stay Python over this verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RssStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RssStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RssStatusCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function codeOf(raw: unknown): number | null {
  return typeof raw === "number" ? raw : null;
}

interface StampFact {
  kind: string;
  value: number | null;
  error: string | null;
  nanCode: number | null;
}

function asStamp(raw: unknown): StampFact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "finite",
    value: typeof obj.value === "number" ? obj.value : null,
    error: typeof obj.error === "string" ? obj.error : null,
    nanCode: typeof obj.nan_code === "number" ? obj.nan_code : null,
  };
}

function stampKey(stamp: StampFact): number {
  if (stamp.kind === "nan") return NaN;
  if (stamp.kind === "inf") return Infinity;
  if (stamp.kind === "-inf") return -Infinity;
  return stamp.value ?? 0;
}

// Python tuple ordering: first elements compare equal when
// their values are equal OR both are the identical NaN
// object (identity-implies-equality shortcut, encoded as
// nan_code); distinct NaN objects are incomparable, so
// neither tuple is less. Only an equal first element falls
// through to the second.
function stampEqual(a: StampFact, b: StampFact): boolean {
  if (a.kind === "nan" || b.kind === "nan") {
    return (
      a.kind === "nan" && b.kind === "nan" &&
      a.nanCode !== null && a.nanCode === b.nanCode
    );
  }
  return stampKey(a) === stampKey(b);
}

function tupleLess(
  a: [StampFact, StampFact],
  b: [StampFact, StampFact],
): boolean {
  if (!stampEqual(a[0], b[0])) return stampKey(a[0]) < stampKey(b[0]);
  return stampKey(a[1]) < stampKey(b[1]);
}

// Kept-row indices in Space, or the first float-conversion
// error in kept-row order (published before fetched).
function keptEntries(
  params: Obj,
): { kept: number[]; error: string | null } {
  const spaceCode = codeOf(params.space_code);
  const rawEntries = Array.isArray(params.entries) ? params.entries : [];
  const kept: number[] = [];
  for (let index = 0; index < rawEntries.length; index += 1) {
    if (codeOf(asObj(rawEntries[index]).space_code) === spaceCode) {
      kept.push(index);
    }
  }
  for (const index of kept) {
    const entry = asObj(rawEntries[index]);
    const published = asStamp(entry.published);
    if (published.error !== null) return { kept: [], error: published.error };
    const fetched = asStamp(entry.fetched);
    if (fetched.error !== null) return { kept: [], error: fetched.error };
  }
  // Descending tuple sort exactly as the old Python
  // list.sort(reverse=True): reverse, stable ascending
  // sort, reverse again. NaN keys compare equal to
  // everything in the ascending pass, which reproduces
  // the old timsort order for incomparable keys.
  const keys = new Map<number, [StampFact, StampFact]>();
  for (const index of kept) {
    const entry = asObj(rawEntries[index]);
    keys.set(index, [asStamp(entry.published), asStamp(entry.fetched)]);
  }
  kept.reverse();
  kept.sort((a, b) => {
    const ka = keys.get(a) as [StampFact, StampFact];
    const kb = keys.get(b) as [StampFact, StampFact];
    return tupleLess(ka, kb) ? -1 : tupleLess(kb, ka) ? 1 : 0;
  });
  kept.reverse();
  return { kept, error: null };
}

function entries(params: Obj): Record<string, unknown> {
  const { kept, error } = keptEntries(params);
  if (error !== null) return { kept: [], error };
  const limit = asObj(params.limit);
  if (limit.truthy !== true) return { kept: [], error: null };
  if (typeof limit.error === "string") return { kept: [], error: limit.error };
  let count = 0;
  try {
    const parsed = BigInt(String(limit.value));
    count =
      parsed <= 0n ? 0 : parsed > BigInt(kept.length) ? kept.length : Number(parsed);
  } catch {
    return { kept: [], error: "ValueError" };
  }
  return { kept: kept.slice(0, count), error: null };
}

function status(params: Obj): Record<string, unknown> {
  const spaceCode = codeOf(params.space_code);
  const failureCodes = new Set(
    (Array.isArray(params.failure_codes) ? params.failure_codes : [])
      .map(codeOf)
      .filter((code) => code !== null),
  );
  const rawSubs = Array.isArray(params.subs) ? params.subs : [];
  const keptSubs = rawSubs
    .map(asObj)
    .filter((sub) => codeOf(sub.space_code) === spaceCode);
  const { kept, error } = keptEntries(params);
  if (error !== null) return { error };
  const rawEntries = Array.isArray(params.entries) ? params.entries : [];
  const latestIndex = kept.length > 0 ? kept[0] : null;
  const latest = latestIndex === null ? null : asObj(rawEntries[latestIndex]);
  if (latest !== null && latest.has_title !== true) {
    return { error: "KeyError" };
  }
  const firstCodes = Array.isArray(params.first_entry_space_codes)
    ? params.first_entry_space_codes
    : [];
  return {
    subscriptions: keptSubs.length,
    enabled: keptSubs.filter((sub) => sub.enabled === true).length,
    entries: firstCodes.filter((code) => codeOf(code) === spaceCode).length,
    failing: keptSubs.filter((sub) => {
      const code = codeOf(sub.status_code);
      return code !== null && failureCodes.has(code);
    }).length,
    latest_index: latestIndex,
    latest_at_from:
      latest === null
        ? null
        : latest.published_truthy === true
          ? "published_at"
          : "fetched_at",
    error: null,
  };
}

export interface RssStatusRequest {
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

export function dispatchRssStatus(
  request: RssStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.rss_status_space_id);
  switch (request.method) {
    case "entries":
      return entries(params);
    case "status":
      return status(params);
    default:
      return fail(
        "unknown_method",
        `unknown rss status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RssStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRssStatus(request),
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
