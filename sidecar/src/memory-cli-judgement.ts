// Memory CLI judgement core: the deterministic
// verdicts behind MemoryManager in
// src/cli/memory_commands.py -- add type-enum
// gate and tags/metadata truthiness fallback,
// get/delete existence gates, search type/
// category filtering with content/tag substring
// match, importance-descending stable order and
// limit slicing (total counted after slicing),
// list filtering with created_at-descending
// stable order, pagination slicing and the
// 80-character truncation gate, stats by-type/
// by-category counting order, access total and
// importance average, clear/export filter
// selection, and import existing-id skipping
// (including in-batch duplicates), type gate,
// importance conversion gate, field defaults
// and partial-import-then-raise ordering. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes staged in the
// old order, extracting typed facts only: enum
// probe outcome, equality/substring booleans,
// importance numbers, created_at sort ranks and
// opaque category/id codes. Content, tags,
// category and id text never cross IPC and are
// refilled locally; uuid, clock, argparse and
// file IO stay Python executor work. A core
// outage fails closed: no verdict is fabricated.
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
// Python enum/lower/substring/sort-rank probes
// stay Python; only their typed facts enter IPC.
// Narrowing registered: bounded plain entries
// with finite importance, string created_at and
// import data as a dict of dict rows (the export
// format). Quirks preserved: search total is
// counted after limit slicing; empty type/
// category filters disable filtering; list
// content is cut down only above 80 characters;
// import rows already stored (including earlier
// in the same batch) skip, and rows before a
// bad row stay imported when it raises.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: memory CLI records are not bound
// to a Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MemoryCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MemoryCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MemoryCliCoreError(reason, message, params);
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
      "bad_facts", `memory cli fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `memory cli fact ${key} is not an integer`);
  }
  return value;
}

function numFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail(
      "bad_facts", `memory cli fact ${key} is not finite`);
  }
  return value;
}

interface EntryFact {
  typeEq: boolean;
  categoryEq: boolean;
  contentMatch: boolean;
  tagMatch: boolean;
  importance: number;
  importanceInt: boolean;
  createdRank: number;
  contentLen: number;
  typeCode: number;
  categoryCode: number;
  accessCount: number;
}

function entryFacts(params: Record<string, unknown>): EntryFact[] {
  return asArr(params.entries).map((raw) => {
    const entry = asObj(raw);
    return {
      typeEq: boolFact(entry, "type_eq"),
      categoryEq: boolFact(entry, "category_eq"),
      contentMatch: boolFact(entry, "content_match"),
      tagMatch: boolFact(entry, "tag_match"),
      importance: numFact(entry, "importance"),
      importanceInt: boolFact(entry, "importance_int"),
      createdRank: intFact(entry, "created_rank"),
      contentLen: intFact(entry, "content_len"),
      typeCode: intFact(entry, "type_code"),
      categoryCode: intFact(entry, "category_code"),
      accessCount: intFact(entry, "access_count"),
    };
  });
}

function passesFilter(
  entry: EntryFact, hasType: boolean, hasCategory: boolean,
): boolean {
  if (hasType && !entry.typeEq) return false;
  if (hasCategory && !entry.categoryEq) return false;
  return true;
}

// Python slice indices for seq[start:stop] with
// either bound possibly negative / out of range.
function sliceIndices(
  length: number, start: number | null, stop: number | null,
): number[] {
  const clamp = (value: number): number => {
    const adjusted = value < 0 ? value + length : value;
    return Math.min(Math.max(adjusted, 0), length);
  };
  const from = start === null ? 0 : clamp(start);
  const to = stop === null ? length : clamp(stop);
  const out: number[] = [];
  for (let index = from; index < to; index += 1) out.push(index);
  return out;
}

function judgeAdd(params: Record<string, unknown>): Verdict {
  const typeValid = boolFact(params, "type_valid");
  const tagsTruthy = boolFact(params, "tags_truthy");
  const metadataTruthy = boolFact(params, "metadata_truthy");
  if (!typeValid) return { action: "raise_type" };
  return {
    action: "create",
    use_tags: tagsTruthy,
    use_metadata: metadataTruthy,
  };
}

function judgeExists(params: Record<string, unknown>): Verdict {
  return { found: boolFact(params, "exists") };
}

function judgeSearch(params: Record<string, unknown>): Verdict {
  const hasType = boolFact(params, "has_type_filter");
  const hasCategory = boolFact(params, "has_category_filter");
  const limitIsInt = boolFact(params, "limit_is_int");
  const limit = intFact(params, "limit");
  const entries = entryFacts(params);
  const matched = entries
    .map((entry, index) => ({ entry, index }))
    .filter(({ entry }) =>
      passesFilter(entry, hasType, hasCategory)
      && (entry.contentMatch || entry.tagMatch));
  // Importance descending, stable on ties (index order).
  matched.sort((a, b) =>
    (b.entry.importance - a.entry.importance)
    || (a.index - b.index));
  if (!limitIsInt) return { action: "raise_limit" };
  const order = sliceIndices(matched.length, null, limit)
    .map((position) => matched[position].index);
  return { action: "ok", order, total: order.length };
}

function judgeList(params: Record<string, unknown>): Verdict {
  const hasType = boolFact(params, "has_type_filter");
  const hasCategory = boolFact(params, "has_category_filter");
  const limitIsInt = boolFact(params, "limit_is_int");
  const offsetIsInt = boolFact(params, "offset_is_int");
  const limit = intFact(params, "limit");
  const offset = intFact(params, "offset");
  const entries = entryFacts(params);
  const matched = entries
    .map((entry, index) => ({ entry, index }))
    .filter(({ entry }) =>
      passesFilter(entry, hasType, hasCategory));
  // created_at descending via rank, stable on ties.
  matched.sort((a, b) =>
    (b.entry.createdRank - a.entry.createdRank)
    || (a.index - b.index));
  if (!limitIsInt || !offsetIsInt) {
    return { action: "raise_slice" };
  }
  const page = sliceIndices(
    matched.length, offset, offset + limit);
  return {
    action: "ok",
    total: matched.length,
    order: page.map((position) => matched[position].index),
    cut_down: page.map(
      (position) => matched[position].entry.contentLen > 80),
  };
}

function judgeStats(params: Record<string, unknown>): Verdict {
  const entries = entryFacts(params);
  const byType: { code: number; count: number }[] = [];
  const byCategory: { code: number; count: number }[] = [];
  let totalAccesses = 0;
  // CPython 3.12 sum() phases (cost-cli precedent):
  // int items accumulate exactly; the first float
  // plain-adds to that int state; later floats are
  // Neumaier-compensated; later ints plain-add with
  // compensation retained; final f + c only when c
  // is finite and nonzero. Mirrors the deleted
  // Python average bit for bit.
  let intSum = 0;
  let floatSum = 0;
  let compensation = 0;
  let floatSeen = false;
  for (const entry of entries) {
    const typeRow = byType.find((row) => row.code === entry.typeCode);
    if (typeRow) typeRow.count += 1;
    else byType.push({ code: entry.typeCode, count: 1 });
    const catRow = byCategory.find(
      (row) => row.code === entry.categoryCode);
    if (catRow) catRow.count += 1;
    else byCategory.push({ code: entry.categoryCode, count: 1 });
    totalAccesses += entry.accessCount;
    if (entry.importanceInt) {
      if (floatSeen) floatSum += entry.importance;
      else intSum += entry.importance;
    } else if (!floatSeen) {
      floatSum = intSum + entry.importance;
      compensation = 0;
      intSum = 0;
      floatSeen = true;
    } else {
      const next = floatSum + entry.importance;
      if (Math.abs(floatSum) >= Math.abs(entry.importance)) {
        compensation +=
          (floatSum - next) + entry.importance;
      } else {
        compensation +=
          (entry.importance - next) + floatSum;
      }
      floatSum = next;
    }
  }
  const importanceSum = floatSeen
    ? (compensation !== 0 && Number.isFinite(compensation)
      ? floatSum + compensation : floatSum)
    : intSum;
  return {
    total: entries.length,
    by_type: byType,
    by_category: byCategory,
    total_accesses: totalAccesses,
    avg_importance: entries.length
      ? importanceSum / entries.length : 0,
  };
}

function judgeSelect(params: Record<string, unknown>): Verdict {
  const hasType = boolFact(params, "has_type_filter");
  const hasCategory = boolFact(params, "has_category_filter");
  const entries = entryFacts(params);
  const order = entries
    .map((entry, index) => ({ entry, index }))
    .filter(({ entry }) =>
      passesFilter(entry, hasType, hasCategory))
    .map(({ index }) => index);
  return { order, count: order.length };
}

function judgeImport(params: Record<string, unknown>): Verdict {
  const existing = new Set(
    asArr(params.existing_id_codes).map((code) => {
      if (typeof code !== "number" || !Number.isInteger(code)) {
        return fail(
          "bad_facts", "memory cli existing id code is not int");
      }
      return code;
    }));
  const seen = new Set(existing);
  const plan: Verdict[] = [];
  let imported = 0;
  let skipped = 0;
  const items = asArr(params.items);
  for (let index = 0; index < items.length; index += 1) {
    const item = asObj(items[index]);
    const hasId = boolFact(item, "has_id");
    const idCode = intFact(item, "id_code");
    if (hasId && seen.has(idCode)) {
      plan.push({ action: "skip" });
      skipped += 1;
      continue;
    }
    if (!boolFact(item, "type_valid")) {
      plan.push({ action: "raise_type" });
      return { plan, imported, skipped, error_index: index };
    }
    if (!boolFact(item, "importance_ok")) {
      plan.push({ action: "raise_importance" });
      return { plan, imported, skipped, error_index: index };
    }
    plan.push({
      action: "import",
      use_id: hasId,
      has_content: boolFact(item, "has_content"),
      has_category: boolFact(item, "has_category"),
      has_tags: boolFact(item, "has_tags"),
      has_created_at: boolFact(item, "has_created_at"),
      has_access_count: boolFact(item, "has_access_count"),
      has_metadata: boolFact(item, "has_metadata"),
    });
    if (hasId) seen.add(idCode);
    imported += 1;
  }
  return { plan, imported, skipped, error_index: -1 };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "memory_cli") {
    return fail(
      "unknown_method", `unknown memory cli method: ${method}`);
  }
  switch (params.phase) {
    case "add": return judgeAdd(params);
    case "exists": return judgeExists(params);
    case "search": return judgeSearch(params);
    case "list": return judgeList(params);
    case "stats": return judgeStats(params);
    case "select": return judgeSelect(params);
    case "import": return judgeImport(params);
    default:
      return fail(
        "unknown_phase",
        `unknown memory cli phase: ${String(params.phase)}`);
  }
}

export interface MemoryCliRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchMemoryCli(
  request: MemoryCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.memory_cli_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MemoryCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMemoryCli(request),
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
