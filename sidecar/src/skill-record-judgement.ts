// Skill record judgement core: the deterministic
// verdicts behind storing a skill record -- name /
// description length gates, capability and string
// list de-duplication with the 50-capability cap,
// storage dependency convergence (drop shapeless,
// casefold de-duplication, first-20 slice), the
// allowed source set, same-name conflict scan,
// find-by-name match, and create / package-field
// shaping (author 80 / category 40 truncation,
// lower-cased risk and tier, format default,
// dict-or-empty fields, import-report dict filter
// with the 50-row cap), in the deleted Python
// evaluation order. This core stores nothing and
// reads nothing -- Python keeps skill names,
// descriptions and every other text and passes
// typed facts only (lengths, presence booleans,
// equality tokens for cleaned / folded text);
// original text never crosses IPC, and records and
// deny messages are refilled locally. Skill
// create, import, install, upgrade and edit are
// human-only cold paths.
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
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/skill_store.py normalize_name /
// normalize_description / normalize_capabilities /
// _normalize_str_list / normalize_dependencies and
// SkillStore.create / update /
// update_package_fields / find_by_name): the rules
// are JARVIS's own judgement, moved here verbatim
// so skill record storage has ONE authority; the
// Python copy is deleted. Quirks preserved: the
// capability cap counts de-duplicated entries and
// is judged only after the whole list, a shapeless
// string-list value converges to empty instead of
// refusing (capabilities refuse), storage
// dependencies silently drop shapeless entries and
// slice to 20 after de-duplication, the conflict
// scan stops at the first folded-name match, and
// conversion errors captured by the Python adapter
// replay in the old evaluation order. Sidecar
// unavailable fails closed in Python: no record
// verdict is fabricated and nothing is stored.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: skill record judgement is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillRecordCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillRecordCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillRecordCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

const NAME_LIMIT = 80;
const DESCRIPTION_LIMIT = 2000;
const CAPABILITY_LIMIT = 50;
const DEPENDENCY_LIMIT = 20;
const IMPORT_REPORT_LIMIT = 50;
const AUTHOR_LIMIT = 80;
const CATEGORY_LIMIT = 40;

function replayOrNull(fact: Obj, key: string): Obj | null {
  const ref = fact[key];
  return typeof ref === "number" && Number.isInteger(ref) && ref >= 0
    ? { outcome: "replay", ref }
    : null;
}

function token(fact: Obj, key: string): number {
  const value = fact[key];
  return typeof value === "number" && Number.isInteger(value) ? value : -1;
}

function num(fact: Obj, key: string): number {
  const value = fact[key];
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function source(params: Obj): Obj {
  const replay = replayOrNull(params, "conv_ref");
  if (replay) return replay;
  const eq = Array.isArray(params.eq) ? params.eq : [];
  return eq.some((value) => value === true)
    ? { outcome: "ok" }
    : { outcome: "invalid", code: "unknown_source" };
}

function name(params: Obj): Obj {
  const replay = replayOrNull(params, "conv_ref");
  if (replay) return replay;
  if (params.empty === true) return { outcome: "invalid", code: "empty" };
  if (num(params, "length") > NAME_LIMIT) {
    return { outcome: "invalid", code: "too_long" };
  }
  return { outcome: "ok" };
}

function description(params: Obj): Obj {
  const replay = replayOrNull(params, "conv_ref");
  if (replay) return replay;
  if (num(params, "length") > DESCRIPTION_LIMIT) {
    return { outcome: "invalid", code: "too_long" };
  }
  return { outcome: "ok" };
}

// Shared list scan: conversion replay per item in
// order, empty skip, first-occurrence de-duplication
// by equality token, iterator replay after the
// items, then the optional cap on the kept count.
function listScan(
  fact: Obj,
  cap: number | null,
): Obj {
  const kind = String(fact.kind || "other");
  if (kind === "none") return { outcome: "ok", keep: [] };
  if (kind !== "list" && kind !== "str") {
    return cap === null
      ? { outcome: "ok", keep: [] }
      : { outcome: "invalid", code: "not_list" };
  }
  const keep: number[] = [];
  const seen = new Set<number>();
  const items = asList(fact.items);
  for (let i = 0; i < items.length; i += 1) {
    const replay = replayOrNull(items[i], "conv_ref");
    if (replay) return replay;
    if (items[i].empty === true) continue;
    const tok = token(items[i], "token");
    if (seen.has(tok)) continue;
    seen.add(tok);
    keep.push(i);
  }
  const iterReplay = replayOrNull(fact, "iter_ref");
  if (iterReplay) return iterReplay;
  if (cap !== null && keep.length > cap) {
    return { outcome: "invalid", code: "too_many" };
  }
  return { outcome: "ok", keep };
}

function capabilities(params: Obj): Obj {
  return listScan(params, CAPABILITY_LIMIT);
}

function strList(params: Obj): Obj {
  return listScan(params, null);
}

function dependencies(params: Obj): Obj {
  const kind = String(params.kind || "other");
  if (kind !== "list") return { outcome: "ok", keep: [] };
  const keep: number[] = [];
  const seen = new Set<number>();
  const items = asList(params.items);
  for (let i = 0; i < items.length; i += 1) {
    if (items[i].is_dict !== true) continue;
    const replay = replayOrNull(items[i], "conv_ref");
    if (replay) return replay;
    if (items[i].empty === true) continue;
    const tok = token(items[i], "token");
    if (seen.has(tok)) continue;
    const versionReplay = replayOrNull(items[i], "version_ref");
    if (versionReplay) return versionReplay;
    seen.add(tok);
    keep.push(i);
  }
  const iterReplay = replayOrNull(params, "iter_ref");
  if (iterReplay) return iterReplay;
  return { outcome: "ok", keep: keep.slice(0, DEPENDENCY_LIMIT) };
}

function conflict(params: Obj): Obj {
  const target = token(params, "target_token");
  const existing = asList(params.existing);
  for (let i = 0; i < existing.length; i += 1) {
    if (existing[i].is_dict !== true) continue;
    if (existing[i].skip === true) continue;
    const replay = replayOrNull(existing[i], "conv_ref");
    if (replay) return replay;
    if (token(existing[i], "token") === target) {
      return { outcome: "conflict", index: i };
    }
  }
  return { outcome: "ok" };
}

function find(params: Obj): Obj {
  const target = token(params, "target_token");
  const records = asList(params.records);
  for (let i = 0; i < records.length; i += 1) {
    const replay = replayOrNull(records[i], "conv_ref");
    if (replay) return replay;
    if (token(records[i], "token") === target) {
      return { outcome: "ok", index: i };
    }
  }
  return { outcome: "ok", index: -1 };
}

// One shaping field in construction order: returns
// a replay verdict or null, recording the plan.
function shapeField(
  plan: Obj,
  key: string,
  fact: Obj,
): Obj | null {
  const replay = replayOrNull(fact, "conv_ref");
  if (replay) return replay;
  plan[key] = true;
  return null;
}

function shapeList(
  plan: Obj,
  key: string,
  fact: Obj,
  deps: boolean,
): Obj | null {
  const verdict = deps ? dependencies(fact) : strList(fact);
  if (verdict.outcome !== "ok") return verdict;
  plan[key] = verdict.keep;
  return null;
}

function createFields(params: Obj): Obj {
  const plan: Obj = {};
  // Deleted record-dict construction order.
  const order: Array<[string, string]> = [
    ["version", "field"], ["author", "author"],
    ["dependencies", "deps"],
    ["declared_permissions", "list"],
    ["permission_manifest", "manifest"],
    ["declared_risk", "field"], ["enabled", "field"],
    ["fmt", "fmt"], ["license", "field"],
    ["allowed_tools", "list"], ["metadata", "dict"],
    ["raw_frontmatter", "dict"], ["has_scripts", "field"],
    ["script_refs", "list"], ["files", "list"],
    ["name_source", "field"],
    ["import_report", "report"],
    ["source_tier", "field"], ["category", "category"],
  ];
  for (const [key, kind] of order) {
    const fact = asObj(params[key]);
    let verdict: Obj | null = null;
    if (kind === "list") verdict = shapeList(plan, key, fact, false);
    else if (kind === "deps") verdict = shapeList(plan, key, fact, true);
    else if (kind === "author" || kind === "category") {
      verdict = shapeField(plan, key, fact);
      if (!verdict) {
        const limit = kind === "author" ? AUTHOR_LIMIT : CATEGORY_LIMIT;
        plan[`${key}_keep`] = Math.min(num(fact, "length"), limit);
      }
    } else if (kind === "manifest") {
      verdict = shapeField(plan, key, fact);
      if (!verdict) {
        plan[key] = fact.is_dict === true ? "copy" : "empty";
      }
    } else if (kind === "dict") {
      plan[key] = fact.is_dict === true ? "passthrough" : "empty";
    } else if (kind === "fmt") {
      verdict = shapeField(plan, key, fact);
      if (!verdict) plan[key] = fact.present === true ? "use" : "default";
    } else if (kind === "report") {
      const rows = Array.isArray(fact.rows) ? fact.rows : [];
      const keep: number[] = [];
      if (fact.is_list === true) {
        for (let i = 0; i < Math.min(rows.length, IMPORT_REPORT_LIMIT);
          i += 1) {
          if (rows[i] === true) keep.push(i);
        }
      }
      plan[key] = keep;
    } else {
      verdict = shapeField(plan, key, fact);
    }
    if (verdict) return verdict;
  }
  return { outcome: "ok", plan };
}

function packageFields(params: Obj): Obj {
  const plan: Obj = {};
  // Deleted update_package_fields order; absent
  // fields (present !== true) are left untouched.
  const order: Array<[string, string]> = [
    ["version", "field"], ["author", "author"],
    ["dependencies", "deps"], ["description", "description"],
    ["source_tier", "field"], ["category", "category"],
    ["declared_permissions", "list"],
    ["permission_manifest", "manifest"],
  ];
  for (const [key, kind] of order) {
    const fact = asObj(params[key]);
    if (fact.present !== true) continue;
    let verdict: Obj | null = null;
    if (kind === "list") verdict = shapeList(plan, key, fact, false);
    else if (kind === "deps") verdict = shapeList(plan, key, fact, true);
    else if (kind === "description") {
      verdict = description(fact);
      if (verdict.outcome === "ok") {
        plan[key] = true;
        verdict = null;
      }
    } else if (kind === "author" || kind === "category") {
      verdict = shapeField(plan, key, fact);
      if (!verdict) {
        const limit = kind === "author" ? AUTHOR_LIMIT : CATEGORY_LIMIT;
        plan[`${key}_keep`] = Math.min(num(fact, "length"), limit);
      }
    } else if (kind === "manifest") {
      verdict = shapeField(plan, key, fact);
      if (!verdict) {
        plan[key] = fact.is_dict === true ? "copy" : "skip";
      }
    } else {
      verdict = shapeField(plan, key, fact);
    }
    if (verdict) return verdict;
  }
  return { outcome: "ok", plan };
}

export interface SkillRecordRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchSkillRecord(
  request: SkillRecordRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_record_space_id);
  switch (request.method) {
    case "source":
      return source(params);
    case "name":
      return name(params);
    case "description":
      return description(params);
    case "capabilities":
      return capabilities(params);
    case "str_list":
      return strList(params);
    case "dependencies":
      return dependencies(params);
    case "conflict":
      return conflict(params);
    case "find":
      return find(params);
    case "create_fields":
      return createFields(params);
    case "package_fields":
      return packageFields(params);
    default:
      return fail(
        "unknown_method",
        `unknown skill record method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillRecordRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillRecord(request),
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
