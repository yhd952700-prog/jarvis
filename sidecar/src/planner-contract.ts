// Planner contract judgement core: plan-time validation that
// every planned capability has a registered executor (layer 1)
// and that each task supplies at least one of the inputs its
// executor requires (layer 2). Deterministic judgement only:
// this core reads no files and stores nothing -- Python keeps
// decomposition, the capability registry introspection and the
// error surface as single truth. Only system facts cross IPC:
// capability ids, required-input key names and per-task input
// presence flags -- never a task name, a goal id, an input
// value, user content or a credential.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/ai/planner_contract.py):
// - The contract rules and the default input-requirements table
//   are JARVIS's own judgement, moved here verbatim so the plan
//   verdict has ONE authority; the Python copy is deleted.
//   Quirks preserved: no provider or an empty/unknown registry
//   refuses nothing (fail-open introspection -- a broken or
//   empty registry must not reject every goal; the real
//   executor still fails closed at execution time), a task with
//   no capability id counts as missing, missing capabilities are
//   deduplicated and sorted, layer 2 reports the FIRST doomed
//   task in plan order, and an empty requirements list for a
//   capability disables layer 2 for it.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-string
//   capability ids / key names and malformed task entries are
//   refused, never silently judged as a passing plan.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls have no single Space and travel
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: decompose
//   raises -- no passing verdict is fabricated locally and no
//   Python fallback decision path runs when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class PlannerContractCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "PlannerContractCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new PlannerContractCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function stringList(value: unknown, name: string): string[] {
  if (!Array.isArray(value)) {
    return fail("planner_invalid", `${name} must be a list`);
  }
  for (const item of value) {
    if (typeof item !== "string") {
      return fail("planner_invalid", `${name} must contain only strings`);
    }
  }
  return value as string[];
}

// Minimum inputs a capability's executor must receive for the
// task to have any chance of succeeding. A task whose inputs
// satisfy NONE of a capability's alternatives is doomed and is
// refused at plan time. Keyed by the capability namespace (the
// same namespace the router routes by).
const DEFAULT_INPUT_REQUIREMENTS: Record<string, string[]> = {
  // python_compute executes code / evaluates an expression; it
  // refuses to guess Python from prose, so a task carrying only
  // `goal` is doomed.
  python_compute: ["code", "expression"],
  // network_bus is backed by the model research executor: it
  // needs something to research.
  network_bus: ["query", "goal", "instruction"],
  // execution_pipeline synthesizes an answer; without an
  // instruction/goal it has nothing to organize.
  execution_pipeline: ["instruction", "goal", "query"],
};

function requirements(params: Obj): Record<string, string[]> {
  const raw = params.input_requirements;
  if (raw === null || raw === undefined) return DEFAULT_INPUT_REQUIREMENTS;
  const obj = asObj(raw);
  if (obj !== raw) {
    return fail("planner_invalid", "input_requirements must be an object");
  }
  const out: Record<string, string[]> = {};
  for (const [cap, keys] of Object.entries(obj)) {
    out[cap] = stringList(keys, `input_requirements.${cap}`);
  }
  return out;
}

function validate(params: Obj): Record<string, unknown> {
  const hasProvider = params.has_provider;
  if (typeof hasProvider !== "boolean") {
    return fail("planner_invalid", "has_provider must be a boolean");
  }
  const available = stringList(params.available_capabilities,
    "available_capabilities");
  if (!Array.isArray(params.tasks)) {
    return fail("planner_invalid", "tasks must be a list");
  }
  const tasks = params.tasks.map((entry, index) => {
    const task = asObj(entry);
    if (task !== entry) {
      return fail("planner_invalid", `tasks[${index}] must be an object`);
    }
    const cap = task.capability_id;
    if (cap !== null && typeof cap !== "string") {
      return fail("planner_invalid",
        `tasks[${index}].capability_id must be a string or null`);
    }
    return {
      capability_id: cap as string | null,
      present_keys: stringList(task.present_keys,
        `tasks[${index}].present_keys`),
    };
  });
  const reqs = requirements(params);
  // Fail-open introspection, verbatim: no provider, or nothing
  // to check against, refuses nothing.
  if (!hasProvider || available.length === 0) {
    return { status: "pass" };
  }
  const availableSet = new Set(available);
  const missing = [...new Set(
    tasks
      .map((t) => t.capability_id)
      .filter((cap) => cap === null || !availableSet.has(cap)),
  )].sort((a, b) => {
    // Python sorted() over the missing set; a null capability
    // sorts as its string form only for ordering stability --
    // the adapter renders it back. String order is code-point
    // order, matching Python for capability ids.
    const sa = a === null ? "" : a;
    const sb = b === null ? "" : b;
    return sa < sb ? -1 : sa > sb ? 1 : 0;
  });
  if (missing.length > 0) {
    return { status: "missing", missing };
  }
  for (let index = 0; index < tasks.length; index += 1) {
    const cap = tasks[index].capability_id as string;
    const required = reqs[cap];
    if (!required || required.length === 0) continue;
    const present = new Set(tasks[index].present_keys);
    if (!required.some((key) => present.has(key))) {
      return {
        status: "input",
        task_index: index,
        capability_id: cap,
        required: [...required],
      };
    }
  }
  return { status: "pass" };
}

export interface PlannerContractRequest {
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

export function dispatchPlannerContract(
  request: PlannerContractRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.planner_contract_space_id);
  switch (request.method) {
    case "validate":
      return validate(params);
    default:
      return fail(
        "unknown_method",
        `unknown planner contract method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PlannerContractRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPlannerContract(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
