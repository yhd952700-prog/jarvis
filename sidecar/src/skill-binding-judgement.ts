// Skill binding judgement core: the
// deterministic verdicts behind the
// employee<->skill binding table of
// src/gateway/skill_bindings.py --
// list_all dict filtering with stable
// created_at ordering, employees_for_skill
// selection with name dedup/sort,
// skills_for_employee empty gate, row
// matching (id-exact priority, legacy
// no-id rows by name, no target id matches
// name or id) with skill dedup, binding
// first-match, bind idempotent hit with
// legacy-row id backfill decision and
// employee_id/actor truncation limits,
// unbind empty gate with all-match removal,
// remove_skill clearing count, and
// rename_employee gates with casefold
// hit selection. The former Python
// judgement is deleted; this core is the
// ONE authority. It stores nothing and
// reads nothing -- Python probes staged in
// the old order, extracting typed facts
// only: equality/truthiness booleans, sort
// ranks, distinct-value codes and text
// lengths. Employee, skill and actor text
// never cross IPC and are refilled
// locally; name cleaning (name.clean
// core), ledger IO, locks, uuid, clocks
// and the identity backfill/rollback stay
// Python executor work. A core outage
// fails closed: no verdict is fabricated.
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
// Python coercion/equality/casefold probes
// stay Python; only their typed facts enter
// IPC. Narrowing registered: gateway bounded
// plain str inputs and JSON-shaped ledger
// rows. Quirks preserved: bind cleans skill
// before employee; unbind removes every
// match and returns the last one and drops
// non-dict rows on write; remove_skill
// counts non-dict rows as removed; rename
// leaves non-dict rows untouched;
// employees_for_skill sorts names in Python
// codepoint order (rank facts); list_all
// ordering is stable on equal created_at.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: bindings are not bound to a
// Space, so calls travel under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillBindingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillBindingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillBindingCoreError(reason, message, params);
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
      "bad_facts", `skill binding fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `skill binding fact ${key} is not a count`);
  }
  return value;
}

function boolArr(value: unknown, key: string): boolean[] {
  return asArr(value).map((item) => {
    if (typeof item !== "boolean") {
      return fail(
        "bad_facts", `skill binding fact ${key} is not boolean`);
    }
    return item;
  });
}

function intArr(value: unknown, key: string): number[] {
  return asArr(value).map((item) => {
    if (typeof item !== "number" || !Number.isInteger(item)
        || item < 0) {
      return fail(
        "bad_facts", `skill binding fact ${key} is not a count`);
    }
    return item;
  });
}

function raiseIfError(
  params: Record<string, unknown>,
): Verdict | null {
  const source = params.error_source;
  if (source === null || source === undefined) return null;
  if (typeof source !== "string" || !source) {
    return fail(
      "bad_facts", "skill binding error source is not a name");
  }
  return { action: "raise", source };
}

function sameLength(arrays: unknown[][], key: string): void {
  const length = arrays[0]?.length ?? 0;
  if (arrays.some((arr) => arr.length !== length)) {
    fail("bad_facts", `skill binding ${key} facts incomplete`);
  }
}

// Legacy _row_matches_employee: target id + row id
// decides by id alone; else name hit, else the
// target name hitting the row id.
function rowMatches(
  params: Record<string, unknown>,
): boolean[] {
  const targetId = boolFact(params, "target_id_nonempty");
  const targetName = boolFact(params, "target_name_nonempty");
  const rowIdNonempty = boolArr(
    params.row_id_nonempty, "row_id_nonempty");
  const idEq = boolArr(params.id_eq, "id_eq");
  const nameEq = boolArr(params.name_eq, "name_eq");
  const rowIdEqName = boolArr(
    params.row_id_eq_name, "row_id_eq_name");
  sameLength(
    [rowIdNonempty, idEq, nameEq, rowIdEqName], "row match");
  return rowIdNonempty.map((hasId, index) => {
    if (targetId && hasId) return idEq[index];
    if (targetName && nameEq[index]) return true;
    return targetName && rowIdEqName[index];
  });
}

function judgeListAll(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const isDict = boolArr(params.is_dict, "is_dict");
  const ranks = intArr(params.created_rank, "created_rank");
  sameLength([isDict, ranks], "list_all");
  const indices = isDict
    .flatMap((ok, index) => (ok ? [index] : []))
    .sort((a, b) => ranks[a] - ranks[b] || a - b);
  return { action: "ok", indices };
}

function judgeEmployeesForSkill(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const skillEq = boolArr(params.skill_eq, "skill_eq");
  const nonempty = boolArr(params.name_nonempty, "name_nonempty");
  const codes = intArr(params.name_code, "name_code");
  const ranks = intArr(params.name_rank, "name_rank");
  sameLength([skillEq, nonempty, codes, ranks], "employees");
  const seen = new Set<number>();
  const picked: number[] = [];
  skillEq.forEach((eq, index) => {
    if (!eq || !nonempty[index] || seen.has(codes[index])) return;
    seen.add(codes[index]);
    picked.push(index);
  });
  picked.sort((a, b) => ranks[a] - ranks[b] || a - b);
  return { action: "ok", indices: picked };
}

function judgeSkillsForEmployee(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "target_name_nonempty")
      && !boolFact(params, "target_id_nonempty")) {
    return { action: "ok", indices: [] };
  }
  const matches = rowMatches(params);
  const nonempty = boolArr(params.skill_nonempty, "skill_nonempty");
  const codes = intArr(params.skill_code, "skill_code");
  sameLength([matches, nonempty, codes], "skills");
  const seen = new Set<number>();
  const indices: number[] = [];
  matches.forEach((hit, index) => {
    if (!hit || !nonempty[index] || seen.has(codes[index])) return;
    seen.add(codes[index]);
    indices.push(index);
  });
  return { action: "ok", indices };
}

function judgeBinding(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const skillEq = boolArr(params.skill_eq, "skill_eq");
  const matches = rowMatches(params);
  sameLength([skillEq, matches], "binding");
  const index = skillEq.findIndex(
    (eq, i) => eq && matches[i]);
  return { action: "ok", index };
}

function judgeBindGate(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return {
    action: "ok",
    employee_id_keep: Math.min(
      intFact(params, "employee_id_length"), 128),
    actor_keep: Math.min(intFact(params, "actor_length"), 120),
    actor_unknown: intFact(params, "actor_length") === 0,
  };
}

function judgeBindMatch(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const isDict = boolArr(params.is_dict, "is_dict");
  const skillEq = boolArr(params.skill_eq, "skill_eq");
  const matches = rowMatches(params);
  const rowIdEmpty = boolArr(params.row_id_empty, "row_id_empty");
  sameLength([isDict, skillEq, matches, rowIdEmpty], "bind");
  const index = isDict.findIndex(
    (ok, i) => ok && skillEq[i] && matches[i]);
  return {
    action: "ok",
    index,
    backfill_id: index >= 0
      && boolFact(params, "clean_id_nonempty")
      && rowIdEmpty[index],
  };
}

function judgeUnbind(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "target_name_nonempty")
      && !boolFact(params, "target_id_nonempty")) {
    return { action: "empty" };
  }
  const isDict = boolArr(params.is_dict, "is_dict");
  const skillEq = boolArr(params.skill_eq, "skill_eq");
  const matches = rowMatches(params);
  sameLength([isDict, skillEq, matches], "unbind");
  const keep: number[] = [];
  let removed = -1;
  isDict.forEach((ok, index) => {
    if (!ok) return;
    if (skillEq[index] && matches[index]) {
      removed = index;
      return;
    }
    keep.push(index);
  });
  return { action: "ok", keep, removed };
}

function judgeRemoveSkill(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const isDict = boolArr(params.is_dict, "is_dict");
  const skillEq = boolArr(params.skill_eq, "skill_eq");
  sameLength([isDict, skillEq], "remove_skill");
  const keep = isDict.flatMap(
    (ok, index) => (ok && !skillEq[index] ? [index] : []));
  return {
    action: "ok",
    keep,
    removed: isDict.length - keep.length,
  };
}

function judgeRename(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "old_nonempty")
      || !boolFact(params, "new_nonempty")
      || boolFact(params, "old_eq_new")) {
    return { action: "ok", indices: [] };
  }
  const isDict = boolArr(params.is_dict, "is_dict");
  const nameEq = boolArr(params.name_eq, "name_eq");
  sameLength([isDict, nameEq], "rename");
  const indices = isDict.flatMap(
    (ok, index) => (ok && nameEq[index] ? [index] : []));
  return { action: "ok", indices };
}

function judgeTargetGate(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return {
    action: "ok",
    empty: !boolFact(params, "target_name_nonempty")
      && !boolFact(params, "target_id_nonempty"),
  };
}

function judgeRenameGate(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return {
    action: "ok",
    proceed: boolFact(params, "old_nonempty")
      && boolFact(params, "new_nonempty")
      && !boolFact(params, "old_eq_new"),
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "skill_binding") {
    return fail(
      "unknown_method",
      `unknown skill binding method: ${method}`);
  }
  switch (params.phase) {
    case "target_gate": return judgeTargetGate(params);
    case "rename_gate": return judgeRenameGate(params);
    case "list_all": return judgeListAll(params);
    case "employees_for_skill":
      return judgeEmployeesForSkill(params);
    case "skills_for_employee":
      return judgeSkillsForEmployee(params);
    case "binding": return judgeBinding(params);
    case "bind_gate": return judgeBindGate(params);
    case "bind_match": return judgeBindMatch(params);
    case "unbind": return judgeUnbind(params);
    case "remove_skill": return judgeRemoveSkill(params);
    case "rename": return judgeRename(params);
    default:
      return fail(
        "unknown_phase",
        `unknown skill binding phase: ${String(params.phase)}`);
  }
}

export interface SkillBindingRequest {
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

export function dispatchSkillBinding(
  request: SkillBindingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_binding_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillBindingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillBinding(request),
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
