// Skill dependency judgement core: the deterministic
// verdicts behind declaring, checking and guarding
// skill-package dependencies -- declaration shape
// (string / dict / other), separator refusal, bare
// version convergence, constraint validity, missing
// name, casefold de-duplication after constraint
// validation, the 20-declaration cap after the whole
// list, dependency status (missing / satisfied /
// version_unmet) with its note kind, and the
// uninstall-guard dependent match, in the deleted
// Python evaluation order. This core stores nothing
// and reads nothing -- Python keeps skill names,
// constraint and version text and passes typed facts
// only (presence booleans, equality tokens for folded
// names and ids, the packaging SpecifierSet / Version
// probe outcome as a tri-state); original text never
// crosses IPC, and rows, notes and deny messages are
// refilled locally. Skill-package import, install
// preview, install, upgrade and uninstall are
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
// in src/gateway/skill_import.py
// normalize_dependencies and src/gateway/
// skill_packages.py check_dependencies /
// find_dependents): the rules are JARVIS's own
// judgement, moved here verbatim so skill dependency
// validation has ONE authority; the Python copy is
// deleted. Quirks preserved: a duplicate declaration
// still has its constraint validated before it is
// skipped, the cap counts de-duplicated declarations
// and is judged only after the whole list, the last
// registered record wins a folded-name clash, an
// uncomparable version counts as unmet, the
// dependents target is casefolded but NOT stripped,
// and conversion/probe errors captured by the Python
// adapter replay in the old evaluation order. The
// packaging library stays the version-constraint
// authority in Python as a probe; this core judges
// what its outcome means. Sidecar unavailable fails
// closed in Python: no dependency verdict is
// fabricated and nothing is installed or stored.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: skill dependency judgement is owner-global
// at this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillDependencyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillDependencyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillDependencyCoreError(reason, message, params);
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

const MAX_DEPENDENCIES = 20;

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

// Declaration normalization verdict (deleted
// normalize_dependencies order per item: conversion,
// separator / bare-version refusal, missing name,
// constraint validity, casefold, de-duplication;
// cap after the whole list).
function normalize(params: Obj): Obj {
  if (params.raw_kind === "none") return { outcome: "ok", keep: [] };
  if (params.raw_kind !== "list") {
    return { outcome: "invalid", code: "not_list" };
  }
  const seen = new Set<number>();
  const keep: number[] = [];
  const items = asList(params.items);
  for (let index = 0; index < items.length; index += 1) {
    const fact = items[index];
    const conv = replayOrNull(fact, "conv_ref");
    if (conv) return { ...conv, index };
    if (fact.kind === "other") {
      return { outcome: "invalid", code: "unparsable_other", index };
    }
    if (fact.kind === "str" && fact.sep_error === true) {
      return { outcome: "invalid", code: "unparsable_item", index };
    }
    if (fact.kind === "dict" && fact.version_error === true) {
      return { outcome: "invalid", code: "version_unparsable", index };
    }
    if (fact.name_present !== true) {
      return { outcome: "invalid", code: "missing_name", index };
    }
    const constraintReplay = replayOrNull(fact, "constraint_ref");
    if (constraintReplay) return { ...constraintReplay, index };
    if (fact.constraint_present === true
        && fact.constraint_ok !== true) {
      return { outcome: "invalid", code: "constraint_unparsable", index };
    }
    const fold = replayOrNull(fact, "casefold_ref");
    if (fold) return { ...fold, index };
    const nameToken = token(fact, "name_token");
    if (seen.has(nameToken)) continue;
    seen.add(nameToken);
    keep.push(index);
  }
  const iter = replayOrNull(params, "iter_ref");
  if (iter) return iter;
  if (keep.length > MAX_DEPENDENCIES) {
    return { outcome: "invalid", code: "too_many", count: keep.length };
  }
  return { outcome: "ok", keep };
}

// Dependency status verdict (deleted
// check_dependencies order: registered records
// first with last folded-name wins and the excluded
// record skipped, then each declaration).
function check(params: Obj): Obj {
  const excludePresent = params.exclude_present === true;
  const excludeToken = token(params, "exclude_token");
  const records = asList(params.records);
  const byName = new Map<number, number>();
  for (let index = 0; index < records.length; index += 1) {
    const fact = records[index];
    const idReplay = replayOrNull(fact, "id_ref");
    if (idReplay) return { ...idReplay, index };
    if (excludePresent && token(fact, "id_token") === excludeToken) {
      continue;
    }
    const nameReplay = replayOrNull(fact, "name_ref");
    if (nameReplay) return { ...nameReplay, index };
    byName.set(token(fact, "name_token"), index);
  }
  const recordsIter = replayOrNull(params, "records_iter_ref");
  if (recordsIter) return recordsIter;
  const depsBool = replayOrNull(params, "deps_bool_ref");
  if (depsBool) return depsBool;
  const rows: Obj[] = [];
  const deps = asList(params.deps);
  for (let index = 0; index < deps.length; index += 1) {
    const fact = deps[index];
    const conv = replayOrNull(fact, "conv_ref");
    if (conv) return { ...conv, index };
    const fold = replayOrNull(fact, "casefold_ref");
    if (fold) return { ...fold, index };
    const found = byName.get(token(fact, "name_token"));
    if (found === undefined) {
      rows.push({
        status: "missing", note_kind: "missing",
        problem: true, found_index: -1,
      });
      continue;
    }
    const versionReplay = replayOrNull(fact, "version_ref");
    if (versionReplay) return { ...versionReplay, index };
    if (fact.constraint_present !== true) {
      rows.push({
        status: "satisfied", note_kind: "satisfied_no_constraint",
        problem: false, found_index: found,
      });
    } else if (fact.version_ok === true) {
      rows.push({
        status: "satisfied", note_kind: "satisfied",
        problem: false, found_index: found,
      });
    } else if (fact.version_ok === false) {
      rows.push({
        status: "version_unmet", note_kind: "unmet",
        problem: true, found_index: found,
      });
    } else {
      rows.push({
        status: "version_unmet", note_kind: "uncomparable",
        problem: true, found_index: found,
      });
    }
  }
  const depsIter = replayOrNull(params, "deps_iter_ref");
  if (depsIter) return depsIter;
  return { outcome: "ok", rows };
}

// Uninstall-guard dependents verdict (deleted
// find_dependents order: target conversion, then
// records; the first matching declaration selects
// the record and later declarations are not judged).
function dependents(params: Obj): Obj {
  const target = replayOrNull(params, "target_ref");
  if (target) return target;
  const targetToken = token(params, "target_token");
  const excludePresent = params.exclude_present === true;
  const excludeToken = token(params, "exclude_token");
  const indices: number[] = [];
  const records = asList(params.records);
  for (let index = 0; index < records.length; index += 1) {
    const fact = records[index];
    const idReplay = replayOrNull(fact, "id_ref");
    if (idReplay) return { ...idReplay, index };
    if (excludePresent && token(fact, "id_token") === excludeToken) {
      continue;
    }
    const depsReplay = replayOrNull(fact, "deps_ref");
    if (depsReplay) return { ...depsReplay, index };
    let matched = false;
    const deps = asList(fact.deps);
    for (let depIndex = 0; depIndex < deps.length; depIndex += 1) {
      const dep = deps[depIndex];
      const conv = replayOrNull(dep, "conv_ref");
      if (conv) return { ...conv, index, dep_index: depIndex };
      if (token(dep, "name_token") === targetToken) {
        matched = true;
        break;
      }
    }
    if (matched) {
      const refill = replayOrNull(fact, "refill_ref");
      if (refill) return { ...refill, index };
      indices.push(index);
      continue;
    }
    const depsIter = replayOrNull(fact, "deps_iter_ref");
    if (depsIter) return { ...depsIter, index };
  }
  const recordsIter = replayOrNull(params, "records_iter_ref");
  if (recordsIter) return recordsIter;
  return { outcome: "ok", indices };
}

export interface SkillDependencyRequest {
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

export function dispatchSkillDependency(
  request: SkillDependencyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_dependency_space_id);
  switch (request.method) {
    case "normalize":
      return normalize(params);
    case "check":
      return check(params);
    case "dependents":
      return dependents(params);
    default:
      return fail(
        "unknown_method",
        `unknown skill dependency method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillDependencyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillDependency(request),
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
