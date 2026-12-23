// Market intel digest judgement core: the
// deterministic verdicts behind
// src/data_ops/market_intel.py build_digest --
// space/entries/topics/limit gates, foreign-Space
// drop, blank-title skip, normalized-title dedupe,
// topic matching, summary truncation limit, limit
// slice, and digest markdown line plan. The former
// Python judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the probes staged in the old order
// and extracts typed facts only:
// truthiness/equality/substring booleans, counts,
// limit decimal text, and opaque identity indices
// for normalized titles. Entry titles, urls,
// sources, summaries, topic names, keywords, Space
// text and exception text never cross IPC and are
// refilled locally by index. A core outage fails
// closed: no digest verdict is fabricated.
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
// JARVIS adaptations, registered not hidden: title
// normalization (regex) and keyword substring
// probing stay Python probes; only their equality/
// match facts enter IPC. Quirks preserved: gates
// run space -> entries -> topics -> limit, an entry
// with no owner Space is kept (only a non-empty
// foreign owner drops), blank titles skip without
// counting, duplicates drop on the normalized title
// identity, bool limit passes as int (True keeps 1),
// summary capped at 500, markdown tag/source/
// summary lines appear only when non-empty.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: the digest is Space-scoped under the caller
// true Space envelope; a blank Space claim travels
// under global_legacy for the legacy refusal; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MarketIntelCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MarketIntelCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MarketIntelCoreError(reason, message, params);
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
      "bad_facts", `market intel fact ${key} is not boolean`);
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
      "bad_facts", `market intel fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `market intel fact ${key} is not an integer`);
  }
  return value;
}

function rowsFact(
  params: Record<string, unknown>, key: string,
): Record<string, unknown>[] {
  const value = params[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", `market intel fact ${key} is not a list`);
  }
  return value.map((row) => asObj(row));
}

function boolListFact(
  fact: Record<string, unknown>, key: string,
): boolean[] {
  const value = fact[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", `market intel fact ${key} is not a list`);
  }
  return value.map((item, index) => {
    if (typeof item !== "boolean") {
      return fail(
        "bad_facts",
        `market intel fact ${key}[${index}] is not boolean`);
    }
    return item;
  });
}

const MAX_ENTRIES = 2000;
const MAX_TOPICS = 50;
const SUMMARY_LIMIT = 500;

function spacePhase(params: Record<string, unknown>): Verdict {
  const blank = boolFact(params, "space_blank");
  return { action: blank ? "refuse_space" : "space_ok" };
}

function entriesGatePhase(
  params: Record<string, unknown>,
): Verdict {
  const isList = boolFact(params, "entries_is_list");
  if (!isList) return { action: "refuse_entries" };
  const length = intFact(params, "entries_len");
  return {
    action: length > MAX_ENTRIES
      ? "refuse_entries" : "entries_ok",
  };
}

function topicsGatePhase(
  params: Record<string, unknown>,
): Verdict {
  const isDict = boolFact(params, "topics_is_dict");
  if (!isDict) return { action: "refuse_topics" };
  const length = intFact(params, "topics_len");
  return {
    action: length > MAX_TOPICS
      ? "refuse_topics" : "topics_ok",
  };
}

function limitGatePhase(params: Record<string, unknown>): Verdict {
  const isInt = boolFact(params, "limit_is_int");
  if (!isInt) return { action: "refuse_limit" };
  const belowOne = nullableBoolFact(params, "limit_below_one");
  if (belowOne === null) {
    return fail(
      "bad_facts", "market intel limit_below_one fact missing");
  }
  return { action: belowOne ? "refuse_limit" : "limit_ok" };
}

function digestPhase(params: Record<string, unknown>): Verdict {
  const seen = new Set<number>();
  const items: Verdict[] = [];
  let duplicates = 0;
  let foreign = 0;
  for (const row of rowsFact(params, "rows")) {
    if (!boolFact(row, "is_dict")) {
      return { action: "refuse_entry" };
    }
    const ownerNonempty = boolFact(row, "owner_nonempty");
    if (ownerNonempty) {
      const ownerEq = nullableBoolFact(row, "owner_eq_space");
      if (ownerEq === null) {
        return fail(
          "bad_facts", "market intel owner_eq_space fact missing");
      }
      if (!ownerEq) {
        foreign += 1;
        continue;
      }
    }
    if (!boolFact(row, "title_nonempty")) continue;
    const titleId = intFact(row, "title_id");
    if (seen.has(titleId)) {
      duplicates += 1;
      continue;
    }
    seen.add(titleId);
    const matched = boolListFact(row, "topic_matches")
      .flatMap((hit, index) => (hit ? [index] : []));
    items.push({
      entry_index: intFact(row, "entry_index"),
      topics: matched,
      has_tag: matched.length > 0,
      has_source: boolFact(row, "source_nonempty"),
      has_summary: boolFact(row, "summary_nonempty"),
    });
  }
  return {
    action: "digest",
    duplicates_dropped: duplicates,
    foreign_dropped: foreign,
    summary_limit: SUMMARY_LIMIT,
    items,
  };
}

// Slice and finish are separate phases so the
// adapter probes limit.__index__() and
// len(entries) at their legacy points (after the
// entry loop / after markdown assembly).
function slicePhase(params: Record<string, unknown>): Verdict {
  const limitText = params.limit_text;
  if (typeof limitText !== "string"
      || !/^-?\d+$/.test(limitText)) {
    return fail(
      "bad_facts", "market intel limit_text is not decimal text");
  }
  const limit = BigInt(limitText);
  const itemCount = intFact(params, "item_count");
  // Python slice semantics: a negative limit (only
  // reachable when an int subclass __lt__ lies at
  // the gate) keeps max(itemCount + limit, 0).
  const kept = limit < 0n
    ? Math.max(itemCount + Number(limit), 0)
    : limit >= BigInt(itemCount)
      ? itemCount
      : Number(limit);
  return { action: "slice", kept };
}

function finishPhase(params: Record<string, unknown>): Verdict {
  return { action: "finish", total_in: intFact(params, "total_in") };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "market_intel") {
    return fail(
      "unknown_method",
      `unknown market intel method: ${method}`);
  }
  switch (params.phase) {
    case "space":
      return spacePhase(params);
    case "entries_gate":
      return entriesGatePhase(params);
    case "topics_gate":
      return topicsGatePhase(params);
    case "limit_gate":
      return limitGatePhase(params);
    case "digest":
      return digestPhase(params);
    case "slice":
      return slicePhase(params);
    case "finish":
      return finishPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown market intel phase: ${String(params.phase)}`,
      );
  }
}

export interface MarketIntelRequest {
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

export function dispatchMarketIntel(
  request: MarketIntelRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.market_intel_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MarketIntelRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMarketIntel(request),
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
