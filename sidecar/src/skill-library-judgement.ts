// Skill library judgement core: the deterministic
// verdicts behind src/gateway/skill_library.py --
// display category slot selection (record category,
// else first capability, else general), library
// filter inclusion (source tier, then category,
// then keyword, short-circuiting in that order),
// category aggregation with the legacy double-probe
// get/key semantics and sorted output, strict
// version segment comparison, and catalog install
// state merge (casefold name match, last record
// wins, update status from the version comparison).
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes staged in the
// old order and extracts typed facts only:
// truthiness/equality booleans, opaque identity
// indices with sort ranks for category/name texts,
// and version release segment decimal texts.
// Skill names, descriptions, authors, categories,
// capabilities, paths, ids and exception text never
// cross IPC and are refilled locally by slot/index.
// A core outage fails closed: no library verdict is
// fabricated.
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
// resolved_tier (the source-tier derivation also
// used by the skill sandbox) and strict version
// parsing (packaging.Version authority) stay Python
// probes; only their equality/segment facts enter
// IPC. Quirks preserved: filter stages short-circuit
// tier -> category -> keyword, list_categories
// probes the display category twice per record
// (get key first, assignment key second), catalog
// name matching is casefold with the last record
// winning, a catalog version that is missing or
// unparseable reads unknown (never an update), and
// version comparison zero-pads release segments
// (1.2 == 1.2.0).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: the skill library surface is owner-global
// and travels under the global_legacy envelope; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillLibraryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillLibraryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillLibraryCoreError(reason, message, params);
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
      "bad_facts", `skill library fact ${key} is not boolean`);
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
      "bad_facts", `skill library fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `skill library fact ${key} is not an integer`);
  }
  return value;
}

function rowsFact(
  params: Record<string, unknown>, key: string,
): Record<string, unknown>[] {
  const value = params[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", `skill library fact ${key} is not a list`);
  }
  return value.map((row) => asObj(row));
}

function intListFact(
  params: Record<string, unknown>, key: string,
): number[] {
  const value = params[key];
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", `skill library fact ${key} is not a list`);
  }
  return value.map((item, index) => {
    if (typeof item !== "number" || !Number.isInteger(item)) {
      return fail(
        "bad_facts",
        `skill library fact ${key}[${index}] is not an integer`);
    }
    return item;
  });
}

// Display slot: record category first, else first
// capability, else general. caps_present is only
// probed when the category is empty.
function displaySlot(
  categoryNonempty: boolean,
  capsPresent: boolean | null,
): "category" | "capability" | "general" {
  if (categoryNonempty) return "category";
  if (capsPresent === null) {
    return fail(
      "bad_facts", "skill library caps_present fact missing");
  }
  return capsPresent ? "capability" : "general";
}

function displayCategoryPhase(
  params: Record<string, unknown>,
): Verdict {
  const slot = displaySlot(
    boolFact(params, "category_nonempty"),
    nullableBoolFact(params, "caps_present"),
  );
  return { action: "display_category", slot };
}

function filterPhase(params: Record<string, unknown>): Verdict {
  const wantTier = boolFact(params, "want_tier");
  const wantCat = boolFact(params, "want_cat");
  const needle = boolFact(params, "needle");
  const include: boolean[] = [];
  for (const row of rowsFact(params, "rows")) {
    let keep = true;
    if (wantTier) {
      const tierMatch = nullableBoolFact(row, "tier_match");
      if (tierMatch === null) {
        return fail(
          "bad_facts", "skill library tier_match fact missing");
      }
      keep = tierMatch;
    }
    if (keep && wantCat) {
      const categoryNonempty = nullableBoolFact(
        row, "category_nonempty");
      if (categoryNonempty === null) {
        return fail(
          "bad_facts",
          "skill library category_nonempty fact missing");
      }
      const slot = displaySlot(
        categoryNonempty,
        nullableBoolFact(row, "caps_present"),
      );
      const eq = slot === "category"
        ? nullableBoolFact(row, "category_eq")
        : slot === "capability"
          ? nullableBoolFact(row, "cap_eq")
          : nullableBoolFact(row, "general_eq");
      if (eq === null) {
        return fail(
          "bad_facts", "skill library category eq fact missing");
      }
      keep = eq;
    }
    if (keep && needle) {
      const needleMatch = nullableBoolFact(row, "needle_match");
      if (needleMatch === null) {
        return fail(
          "bad_facts", "skill library needle_match fact missing");
      }
      keep = needleMatch;
    }
    include.push(keep);
  }
  return { action: "filter", include };
}

function chosenCategoryId(
  fact: Record<string, unknown>,
): number {
  const slot = displaySlot(
    boolFact(fact, "category_nonempty"),
    nullableBoolFact(fact, "caps_present"),
  );
  const id = slot === "category"
    ? intFact(fact, "category_id")
    : slot === "capability"
      ? intFact(fact, "cap_id")
      : intFact(fact, "general_id");
  if (id < 0) {
    return fail(
      "bad_facts", "skill library category identity missing");
  }
  return id;
}

function categoriesPhase(params: Record<string, unknown>): Verdict {
  const ranks = intListFact(params, "ranks");
  const counts = new Map<number, number>();
  for (const row of rowsFact(params, "rows")) {
    // Legacy: counts[display(record)] =
    // counts.get(display(record), 0) + 1 -- the get
    // probe runs first, the assignment key second.
    const getId = chosenCategoryId(asObj(row.first));
    const keyId = chosenCategoryId(asObj(row.second));
    counts.set(keyId, (counts.get(getId) ?? 0) + 1);
  }
  const categories = [...counts.entries()]
    .map(([id, count]) => {
      const rank = ranks[id];
      if (rank === undefined) {
        return fail(
          "bad_facts", "skill library category rank missing");
      }
      return { id, count, rank };
    })
    .sort((a, b) => a.rank - b.rank)
    .map(({ id, count }) => ({ id, count }));
  return { action: "categories", categories };
}

function segmentFact(value: unknown): string[] | null {
  if (value === null || value === undefined) return null;
  if (!Array.isArray(value)) {
    return fail(
      "bad_facts", "skill library version segments not a list");
  }
  return value.map((item) => {
    if (typeof item !== "string" || !/^\d+$/.test(item)) {
      return fail(
        "bad_facts",
        "skill library version segment is not decimal text");
    }
    return item;
  });
}

function compareSegment(a: string, b: string): number {
  const left = a.replace(/^0+/, "");
  const right = b.replace(/^0+/, "");
  if (left.length !== right.length) {
    return left.length < right.length ? -1 : 1;
  }
  if (left === right) return 0;
  return left < right ? -1 : 1;
}

function compareSegments(
  left: string[] | null,
  right: string[] | null,
): number | null {
  if (left === null || right === null) return null;
  const length = Math.max(left.length, right.length);
  for (let i = 0; i < length; i += 1) {
    const cmp = compareSegment(left[i] ?? "0", right[i] ?? "0");
    if (cmp !== 0) return cmp;
  }
  return 0;
}

function compareVersionsPhase(
  params: Record<string, unknown>,
): Verdict {
  const cmp = compareSegments(
    segmentFact(params.left),
    segmentFact(params.right),
  );
  return { action: "compare_versions", cmp };
}

function catalogPhase(params: Record<string, unknown>): Verdict {
  const recordNameIds = intListFact(params, "record_name_ids");
  const byName = new Map<number, number>();
  recordNameIds.forEach((nameId, index) => {
    byName.set(nameId, index);
  });
  const rows: Verdict[] = [];
  for (const row of rowsFact(params, "rows")) {
    const nameId = intFact(row, "name_id");
    const recordIndex = byName.get(nameId);
    if (recordIndex === undefined) {
      rows.push({
        record_index: -1,
        update_status: "not_installed",
      });
      continue;
    }
    const cmp = compareSegments(
      segmentFact(row.left),
      segmentFact(row.right),
    );
    rows.push({
      record_index: recordIndex,
      update_status: cmp === null
        ? "unknown"
        : cmp < 0
          ? "update_available"
          : "current",
    });
  }
  return { action: "catalog", rows };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "skill_library") {
    return fail(
      "unknown_method",
      `unknown skill library method: ${method}`);
  }
  switch (params.phase) {
    case "display_category":
      return displayCategoryPhase(params);
    case "filter":
      return filterPhase(params);
    case "categories":
      return categoriesPhase(params);
    case "compare_versions":
      return compareVersionsPhase(params);
    case "catalog":
      return catalogPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown skill library phase: ${String(params.phase)}`,
      );
  }
}

export interface SkillLibraryRequest {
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

export function dispatchSkillLibrary(
  request: SkillLibraryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_library_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillLibraryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillLibrary(request),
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
