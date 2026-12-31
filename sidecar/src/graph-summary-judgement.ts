// Graph/summary/memory judgement core: the
// deterministic verdicts behind
// src/intelligence/graph_summary_memory.py --
// space gates, cross-Space drop, triple field and
// validity-window classification, extractive
// sentence scoring and cap slice, duplicate
// grouping and expiry listing. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the probes staged in the old order
// and extracts typed facts only:
// truthiness/equality/comparison booleans, counts,
// cap decimal text, and opaque identity indices
// for words and normalized entry text. Subjects,
// predicates, objects, sentence text, source refs,
// entry ids/text, Space text and exception text
// never cross IPC and are refilled locally by
// index. A core outage fails closed: no verdict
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
// datetime parsing, word/number regex and text
// normalization stay Python probes; only their
// comparison/equality facts enter IPC. Quirks
// preserved: gate order space -> time/cap -> items,
// untagged items are kept (only an explicitly
// foreign-tagged item drops), validity window is
// start-inclusive/end-exclusive, bool cap refused,
// a negative cap reachable only via a lying int
// subclass __lt__ keeps Python slice count, the
// plan is dry-run only.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: calls are Space-scoped under the caller
// true Space envelope; an invalid Space claim
// travels under global_legacy for the legacy
// refusal; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class GraphSummaryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "GraphSummaryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new GraphSummaryCoreError(reason, message, params);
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
      "bad_facts", `graph summary fact ${key} is not boolean`);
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
      "bad_facts", `graph summary fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `graph summary fact ${key} is not an integer`);
  }
  return value;
}

function rowsFact(
  params: Record<string, unknown>, key: string,
): Record<string, unknown>[] {
  const value = params[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", `graph summary fact ${key} is not a list`);
  }
  return value.map((row) => asObj(row));
}

function spacePhase(params: Record<string, unknown>): Verdict {
  const isStr = boolFact(params, "space_is_str");
  const blank = boolFact(params, "space_blank");
  return {
    action: !isStr || blank ? "refuse_space" : "space_ok",
  };
}

// Shared item scan: dict gate + explicit foreign
// tag drop, in legacy order. Returns kept rows.
function scanItems(
  params: Record<string, unknown>,
): { kept: Record<string, unknown>[]; dropped: number }
  | Verdict {
  if (!boolFact(params, "items_is_list")) {
    return { action: "refuse_items_list" };
  }
  const kept: Record<string, unknown>[] = [];
  let dropped = 0;
  for (const row of rowsFact(params, "rows")) {
    if (!boolFact(row, "is_dict")) {
      return { action: "refuse_items_entry" };
    }
    if (boolFact(row, "tag_present")) {
      const tagEq = nullableBoolFact(row, "tag_eq_space");
      if (tagEq === null) {
        return fail(
          "bad_facts", "graph summary tag_eq_space fact missing");
      }
      if (!tagEq) {
        dropped += 1;
        continue;
      }
    }
    kept.push(row);
  }
  return { kept, dropped };
}

function graphGatePhase(params: Record<string, unknown>): Verdict {
  return {
    action: boolFact(params, "at_ok") ? "at_ok" : "refuse_at",
  };
}

function graphPhase(params: Record<string, unknown>): Verdict {
  const scan = scanItems(params);
  if (!("kept" in scan)) return scan;
  const active: number[] = [];
  const expired: number[] = [];
  for (const row of scan.kept) {
    const missing = intFact(row, "missing_field");
    if (missing >= 0) {
      return { action: "refuse_field", field_index: missing };
    }
    if (!boolFact(row, "from_ok")) return { action: "refuse_from" };
    const toPresent = boolFact(row, "to_present");
    if (toPresent && !boolFact(row, "to_ok")) {
      return { action: "refuse_to" };
    }
    if (toPresent && boolFact(row, "end_lt_start")) {
      return { action: "refuse_window" };
    }
    const startLe = boolFact(row, "start_le_moment");
    const momentLtEnd = nullableBoolFact(row, "moment_lt_end");
    const isActive = startLe
      && (!toPresent || momentLtEnd === true);
    (isActive ? active : expired).push(intFact(row, "entry_index"));
  }
  return {
    action: "graph",
    active,
    expired,
    dropped_cross_space: scan.dropped,
  };
}

function summaryGatePhase(
  params: Record<string, unknown>,
): Verdict {
  if (boolFact(params, "cap_is_bool")
      || !boolFact(params, "cap_is_int")) {
    return { action: "refuse_cap" };
  }
  const ltZero = nullableBoolFact(params, "cap_lt_zero");
  if (ltZero === null) {
    return fail(
      "bad_facts", "graph summary cap_lt_zero fact missing");
  }
  if (ltZero) return { action: "refuse_cap" };
  const eqZero = nullableBoolFact(params, "cap_eq_zero");
  if (eqZero === null) {
    return fail(
      "bad_facts", "graph summary cap_eq_zero fact missing");
  }
  return { action: eqZero ? "refuse_cap_positive" : "cap_ok" };
}

function summaryPhase(params: Record<string, unknown>): Verdict {
  const scan = scanItems(params);
  if (!("kept" in scan)) return scan;
  if (scan.kept.length === 0) {
    return { action: "refuse_sentences_required" };
  }
  for (const row of scan.kept) {
    if (!boolFact(row, "valid")) {
      return { action: "refuse_sentence" };
    }
  }
  const freq = new Map<number, number>();
  const perRow: { position: number; distinct: number[];
    wordCount: number }[] = [];
  scan.kept.forEach((row, position) => {
    const pairs = row.word_counts;
    if (!Array.isArray(pairs)) {
      fail("bad_facts", "graph summary word_counts is not a list");
    }
    const distinct: number[] = [];
    for (const pair of pairs as unknown[]) {
      if (!Array.isArray(pair) || pair.length !== 2
          || !Number.isInteger(pair[0])
          || !Number.isInteger(pair[1])) {
        fail("bad_facts", "graph summary word_counts pair malformed");
      }
      const [wordId, count] = pair as [number, number];
      freq.set(wordId, (freq.get(wordId) ?? 0) + count);
      distinct.push(wordId);
    }
    perRow.push({
      position,
      distinct,
      wordCount: intFact(row, "word_count"),
    });
  });
  const scored = perRow.map((row) => ({
    position: row.position,
    score: row.distinct.reduce(
      (sum, wordId) => sum + (freq.get(wordId) ?? 0), 0)
      / Math.max(row.wordCount, 1),
  }));
  // Python sorted(key=-score) is stable: ties keep
  // kept order.
  scored.sort((a, b) => (b.score - a.score)
    || (a.position - b.position));
  return {
    action: "summary",
    ranked: scored.map((row) => row.position),
    dropped_cross_space: scan.dropped,
  };
}

// Separate phase so the adapter probes
// cap.__index__() at its legacy point (the slice,
// after scoring).
function summarySlicePhase(
  params: Record<string, unknown>,
): Verdict {
  const capText = params.cap_index_text;
  if (typeof capText !== "string" || !/^-?\d+$/.test(capText)) {
    return fail(
      "bad_facts",
      "graph summary cap_index_text is not decimal text");
  }
  const cap = BigInt(capText);
  const ranked = params.ranked;
  if (!Array.isArray(ranked)
      || ranked.some((item) => !Number.isInteger(item))) {
    return fail(
      "bad_facts", "graph summary ranked is not an integer list");
  }
  const count = ranked.length;
  // Python slice semantics: a negative cap (only
  // reachable when an int subclass __lt__ lies at
  // the gate) keeps max(count + cap, 0).
  const kept = cap < 0n
    ? Math.max(count + Number(cap), 0)
    : cap >= BigInt(count) ? count : Number(cap);
  const chosen = (ranked as number[]).slice(0, kept)
    .sort((a, b) => a - b);
  return { action: "summary_slice", chosen };
}

function planGatePhase(params: Record<string, unknown>): Verdict {
  const present = boolFact(params, "now_present");
  if (!present) return { action: "now_ok" };
  const ok = nullableBoolFact(params, "now_ok");
  if (ok === null) {
    return fail("bad_facts", "graph summary now_ok fact missing");
  }
  return { action: ok ? "now_ok" : "refuse_now" };
}

function planPhase(params: Record<string, unknown>): Verdict {
  const scan = scanItems(params);
  if (!("kept" in scan)) return scan;
  const groups = new Map<number, number[]>();
  const expired: number[] = [];
  for (const row of scan.kept) {
    if (!boolFact(row, "valid")) return { action: "refuse_entry" };
    const expiresPresent = boolFact(row, "expires_present");
    if (expiresPresent && !boolFact(row, "expires_ok")) {
      return { action: "refuse_expires" };
    }
    const normId = intFact(row, "norm_id");
    const group = groups.get(normId) ?? [];
    group.push(intFact(row, "entry_index"));
    groups.set(normId, group);
    if (expiresPresent
        && nullableBoolFact(row, "expires_le_moment") === true) {
      expired.push(intFact(row, "entry_index"));
    }
  }
  return {
    action: "plan",
    duplicate_groups: [...groups.values()]
      .filter((group) => group.length > 1),
    expired,
    dropped_cross_space: scan.dropped,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "graph_summary") {
    return fail(
      "unknown_method",
      `unknown graph summary method: ${method}`);
  }
  switch (params.phase) {
    case "space":
      return spacePhase(params);
    case "graph_gate":
      return graphGatePhase(params);
    case "graph":
      return graphPhase(params);
    case "summary_gate":
      return summaryGatePhase(params);
    case "summary":
      return summaryPhase(params);
    case "summary_slice":
      return summarySlicePhase(params);
    case "plan_gate":
      return planGatePhase(params);
    case "plan":
      return planPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown graph summary phase: ${String(params.phase)}`,
      );
  }
}

export interface GraphSummaryRequest {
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

export function dispatchGraphSummary(
  request: GraphSummaryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.graph_summary_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as GraphSummaryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchGraphSummary(request),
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
