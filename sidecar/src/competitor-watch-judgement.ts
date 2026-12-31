// Competitor watch judgement core: the
// deterministic verdicts behind
// src/data_ops/competitor_watch.py -- the Space
// gate, the watch-name gate with its silent
// 120-char take, the watch-URL gates in legacy
// order (public https, no credentials, no
// localhost/.local, no non-global IP, no
// e-commerce suffix), the per-Space watch cap,
// the cross-Space-neutral find, the snapshot size
// cap, the snapshot first/changed verdict with
// added/removed line selection capped at 50 and
// the stored-line take capped at 2000, and the
// own-Space list selection. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python probes staged in the old
// order, extracting typed facts only: emptiness
// and comparison booleans, lengths, per-row
// is-dict/equality booleans, per-line membership
// booleans and probe error stages. Space, name,
// URL, snapshot text, lines, hashes and exception
// text never cross IPC and are refilled locally;
// string coercion, urlparse, IP parsing, suffix
// and membership equality probes, hashing and
// JSON storage stay Python probe/data-plane
// work. A core outage fails closed: no verdict
// is fabricated.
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
// Python coercion/urlparse/IP/equality/hash
// probes and exception formatting stay Python;
// only their typed facts enter IPC. Quirks
// preserved: the name is stripped then silently
// taken to 120 chars (never refused for length),
// the URL text is returned stripped but otherwise
// verbatim, e-commerce refusal is by host suffix,
// the cap counts only own-Space dict rows, find
// is cross-Space-neutral (another Space's watch
// reads as absent), a first snapshot is always
// changed, an unchanged snapshot reports empty
// added/removed even when line membership
// differs, diff lists cap at 50 and stored lines
// at 2000, and the list keeps only own-Space
// dict rows in stored order.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: watch calls travel under the caller's
// real Space envelope (global_legacy only for an
// invalid Space claim or the Space-free URL
// gate); a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CompetitorWatchCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CompetitorWatchCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CompetitorWatchCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `competitor watch fact ${key} is not boolean`);
  }
  return value;
}

function numFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail(
      "bad_facts",
      `competitor watch fact ${key} is not a number`);
  }
  return value;
}

const MAX_WATCHES_PER_SPACE = 100;
const MAX_SNAPSHOT_CHARS = 200_000;
const MAX_DIFF_LINES = 50;
const MAX_STORED_LINES = 2000;
const MAX_NAME_CHARS = 120;

function judgeUrl(params: Record<string, unknown>): Verdict {
  if (!boolFact(params, "scheme_https")
      || !boolFact(params, "host_nonempty")) {
    return { action: "refuse_https" };
  }
  if (boolFact(params, "has_username")
      || boolFact(params, "has_password")) {
    return { action: "refuse_credentials" };
  }
  if (boolFact(params, "host_localhost")
      || boolFact(params, "host_dot_local")) {
    return { action: "refuse_local" };
  }
  if (boolFact(params, "ip_parsed")
      && !boolFact(params, "ip_global")) {
    return { action: "refuse_private" };
  }
  if (boolFact(params, "ecommerce")) {
    return { action: "refuse_ecommerce" };
  }
  return { action: "ok" };
}

function judgeCap(params: Record<string, unknown>): Verdict {
  let count = 0;
  for (const rawRow of asArr(params.rows)) {
    const row = asObj(rawRow);
    if (boolFact(row, "is_dict")
        && boolFact(row, "space_equal")) {
      count += 1;
    }
  }
  return count >= MAX_WATCHES_PER_SPACE
    ? { action: "refuse_cap" }
    : { action: "ok" };
}

function judgeFind(params: Record<string, unknown>): Verdict {
  const rows = asArr(params.rows);
  for (let index = 0; index < rows.length; index += 1) {
    const row = asObj(rows[index]);
    if (boolFact(row, "is_dict")
        && boolFact(row, "id_equal")
        && boolFact(row, "space_equal")) {
      return { action: "ok", index };
    }
  }
  return { action: "refuse_find" };
}

function judgeList(params: Record<string, unknown>): Verdict {
  const indices: number[] = [];
  const hasSnapshot: boolean[] = [];
  asArr(params.rows).forEach((rawRow, index) => {
    const row = asObj(rawRow);
    if (boolFact(row, "is_dict")
        && boolFact(row, "space_equal")) {
      indices.push(index);
      hasSnapshot.push(boolFact(row, "snapshot_present"));
    }
  });
  return { action: "ok", indices, has_snapshot: hasSnapshot };
}

function judgeDiff(params: Record<string, unknown>): Verdict {
  const first = boolFact(params, "first");
  const changed = first || boolFact(params, "hash_not_equal");
  const added: number[] = [];
  const removed: number[] = [];
  if (changed) {
    asArr(params.line_in_old).forEach((member, index) => {
      if (member !== true && member !== false) {
        fail("bad_facts",
          "competitor watch fact line_in_old is not boolean");
      }
      if (!member && added.length < MAX_DIFF_LINES) {
        added.push(index);
      }
    });
    asArr(params.old_in_new).forEach((member, index) => {
      if (member !== true && member !== false) {
        fail("bad_facts",
          "competitor watch fact old_in_new is not boolean");
      }
      if (!member && removed.length < MAX_DIFF_LINES) {
        removed.push(index);
      }
    });
  }
  return {
    action: "ok",
    changed,
    first,
    added_indices: added,
    removed_indices: removed,
    store_limit: MAX_STORED_LINES,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "competitor_watch") {
    return fail(
      "unknown_method",
      `unknown competitor watch method: ${method}`);
  }
  if (params.outcome === "error") {
    return { action: "raise", source: params.error_stage };
  }
  switch (params.phase) {
    case "space":
      return boolFact(params, "empty")
        ? { action: "refuse_space" }
        : { action: "ok" };
    case "name":
      return boolFact(params, "empty")
        ? { action: "refuse_name" }
        : { action: "ok", limit: MAX_NAME_CHARS };
    case "url":
      return judgeUrl(params);
    case "cap":
      return judgeCap(params);
    case "find":
      return judgeFind(params);
    case "list":
      return judgeList(params);
    case "snapshot_size":
      return numFact(params, "length") > MAX_SNAPSHOT_CHARS
        ? { action: "refuse_size" }
        : { action: "ok" };
    case "snapshot_diff":
      return judgeDiff(params);
    case "probe":
      return { action: "ok" };
    default:
      return fail(
        "unknown_phase",
        `unknown competitor watch phase: ${String(params.phase)}`);
  }
}

export interface CompetitorWatchRequest {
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

export function dispatchCompetitorWatch(
  request: CompetitorWatchRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.competitor_watch_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CompetitorWatchRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCompetitorWatch(request),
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
