// Model registry judgement core: the
// deterministic verdicts behind the query /
// merge functions in
// src/model_gateway/model_registry.py
// (get_by_provider / get_by_status index-order
// presence selection behind list_active /
// list_deprecated / list_disabled / get_active,
// find_by_capability capability-name and
// context-bound filtering, _merge_disk_models
// disk/memory merge order, deleted exclusion
// and by_provider / by_status grouping). The
// former Python judgement for these functions
// is deleted; this core is the ONE authority.
// It stores nothing and reads nothing --
// Python probes only (index-set order,
// presence and equality, capability
// truthiness, numeric context facts, dict
// access and truthiness) and extracts typed
// facts. Model ids, provider, status and
// owner text never cross IPC; the Python
// adapter refills the exact old values locally
// per this verdict. Registration,
// unregistration, status mutation, persistence
// IO and clocks are NOT here: they stay Python
// state surfaces. A core outage fails closed:
// no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*;
// packages/shared package.json license=MIT,
// root LICENSE MIT; no enterprise/ee/AGPL/
// BSL/SSPL paths), upstream not checked out
// or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probe execution stays Python
// (index-set iteration order, equality and
// truthiness probes are not reimplemented
// here); only typed facts (booleans, numeric
// facts, opaque tokens) enter IPC. Narrowing
// registered: registered models carry plain
// ProviderCapabilities attributes and exact
// int/float/bool context values, capability
// is an exact string, merge payloads are
// JSON-shaped dicts (disk snapshot plus the
// to_dict memory payload); arbitrary evil
// objects beyond the probed hooks are not
// passed by any production caller. Quirks
// preserved: selection follows index-set
// order (not model order) and stale index ids
// are dropped, update_status does not move
// the status index, an unknown capability
// matches nothing, context bounds are
// inclusive, a merged overwrite keeps its
// first insertion position, deleted ids are
// excluded before the memory payload is
// applied (so a still-registered model wins
// over its own deleted marker), and falsy
// provider/status values are not grouped.
// Unknown methods and malformed facts are
// refused, never faked.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the model registry is not
// bound to a Space, so calls travel under
// the global_legacy envelope; a payload
// claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ModelRegistryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ModelRegistryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ModelRegistryCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts",
    `model registry fact ${fact} is not valid`);
}

function boolFact(
  params: Record<string, unknown>,
  name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function boolArray(
  value: unknown,
  name: string,
  length?: number,
): boolean[] {
  if (!Array.isArray(value)) return badFacts(name);
  if (length !== undefined && value.length !== length) {
    return badFacts(name);
  }
  for (const item of value) {
    if (typeof item !== "boolean") return badFacts(name);
  }
  return value as boolean[];
}

function intValue(
  value: unknown,
  name: string,
  min: number,
  max: number,
): number {
  if (
    typeof value !== "number" || !Number.isInteger(value)
    || value < min || value > max
  ) {
    return badFacts(name);
  }
  return value;
}

function tokenValue(value: unknown, name: string): number {
  return intValue(value, name, 0, 1000000000);
}

type NumFact =
  | { kind: "finite"; value: number }
  | { kind: "nan" }
  | { kind: "inf"; sign: number }
  | { kind: "other" };

function numFact(value: unknown, name: string): NumFact {
  const obj = asObj(value);
  if (obj.kind === "finite") {
    if (typeof obj.value !== "number"
      || !Number.isFinite(obj.value)) {
      return badFacts(name);
    }
    return { kind: "finite", value: obj.value };
  }
  if (obj.kind === "nan") return { kind: "nan" };
  if (obj.kind === "inf") {
    if (obj.sign !== 1 && obj.sign !== -1) {
      return badFacts(name);
    }
    return { kind: "inf", sign: obj.sign };
  }
  if (obj.kind === "other") return { kind: "other" };
  return badFacts(name);
}

function numValue(fact: NumFact): number {
  if (fact.kind === "finite") return fact.value;
  if (fact.kind === "nan") return Number.NaN;
  if (fact.kind === "inf") {
    return fact.sign > 0
      ? Number.POSITIVE_INFINITY
      : Number.NEGATIVE_INFINITY;
  }
  return Number.NaN;
}

function selectIndex(
  params: Record<string, unknown>,
): Verdict {
  const present = boolArray(params.present, "present");
  const selected: number[] = [];
  for (let i = 0; i < present.length; i += 1) {
    if (present[i]) selected.push(i);
  }
  return { selected };
}

function findCapability(
  params: Record<string, unknown>,
): Verdict {
  const matches = boolArray(params.matches, "matches", 5);
  if (!Array.isArray(params.entries)) {
    return badFacts("entries");
  }
  const min = params.min === null || params.min === undefined
    ? null : numFact(params.min, "min");
  const max = params.max === null || params.max === undefined
    ? null : numFact(params.max, "max");
  const selected: number[] = [];
  for (let i = 0; i < params.entries.length; i += 1) {
    const entry = asObj(params.entries[i]);
    const supports = boolArray(
      entry.supports, "supports", 5);
    let capabilityOk = false;
    for (let c = 0; c < 5; c += 1) {
      if (matches[c] && supports[c]) {
        capabilityOk = true;
        break;
      }
    }
    if (!capabilityOk) continue;
    const context = numFact(entry.context, "context");
    if (min !== null) {
      if (context.kind === "other"
        || min.kind === "other") {
        const cmp = asObj(entry.min_cmp);
        if (cmp.error === true) {
          return { compare_error_index: i, selected: [] };
        }
        if (cmp.lt === true) continue;
        if (cmp.lt !== false) return badFacts("min_cmp");
      } else if (numValue(context) < numValue(min)) {
        continue;
      }
    }
    if (max !== null) {
      if (context.kind === "other"
        || max.kind === "other") {
        const cmp = asObj(entry.max_cmp);
        if (cmp.error === true) {
          return { compare_error_index: i, selected: [] };
        }
        if (cmp.gt === true) continue;
        if (cmp.gt !== false) return badFacts("max_cmp");
      } else if (numValue(context) > numValue(max)) {
        continue;
      }
    }
    selected.push(i);
  }
  return { compare_error_index: -1, selected };
}

type MergeEntry = {
  idToken: number;
  itemIndex: number;
  included: boolean;
};

function mergeEntries(
  value: unknown,
  name: string,
): MergeEntry[] {
  if (!Array.isArray(value)) return badFacts(name);
  const out: MergeEntry[] = [];
  for (const raw of value) {
    const entry = asObj(raw);
    out.push({
      idToken: tokenValue(entry.id_token, "id_token"),
      itemIndex: tokenValue(
        entry.item_index, "item_index"),
      included: boolFact(entry, "included"),
    });
  }
  return out;
}

function merge(params: Record<string, unknown>): Verdict {
  const diskMode = params.disk_mode;
  if (diskMode !== "none" && diskMode !== "dict"
    && diskMode !== "list") {
    return badFacts("disk_mode");
  }
  const disk = mergeEntries(params.disk, "disk");
  if (!Array.isArray(params.deleted)) {
    return badFacts("deleted");
  }
  const deleted = params.deleted.map(
    (value) => tokenValue(value, "deleted"));
  const memory = mergeEntries(params.memory, "memory");
  if (!Array.isArray(params.items)) {
    return badFacts("items");
  }
  const items = params.items.map((raw) => {
    const item = asObj(raw);
    return {
      providerToken: item.provider_token === null
        ? null : tokenValue(
          item.provider_token, "provider_token"),
      providerTruthy: boolFact(item, "provider_truthy"),
      statusToken: item.status_token === null
        ? null : tokenValue(
          item.status_token, "status_token"),
      statusTruthy: boolFact(item, "status_truthy"),
      itemError: boolFact(item, "item_error"),
    };
  });
  for (const entry of [...disk, ...memory]) {
    if (entry.itemIndex >= items.length) {
      return badFacts("item_index");
    }
  }
  // Disk list entries were pre-filtered by the
  // adapter probes into `disk`; dict entries all
  // enter. Overwrite keeps first position.
  const order: number[] = [];
  const byId = new Map<number, number>();
  const apply = (entry: MergeEntry) => {
    if (!byId.has(entry.idToken)) {
      order.push(entry.idToken);
    }
    byId.set(entry.idToken, entry.itemIndex);
  };
  for (const entry of disk) {
    if (entry.included) apply(entry);
  }
  for (const token of deleted) {
    if (byId.delete(token)) {
      order.splice(order.indexOf(token), 1);
    }
  }
  for (const entry of memory) {
    if (entry.included) apply(entry);
  }
  const merged = order.map((idToken) => ({
    id_token: idToken,
    item_index: byId.get(idToken) as number,
  }));
  const byProvider: { token: number; ids: number[] }[] = [];
  const byStatus: { token: number; ids: number[] }[] = [];
  const group = (
    groups: { token: number; ids: number[] }[],
    token: number,
    idToken: number,
  ) => {
    let found = groups.find((g) => g.token === token);
    if (!found) {
      found = { token, ids: [] };
      groups.push(found);
    }
    found.ids.push(idToken);
  };
  for (const entry of merged) {
    const item = items[entry.item_index];
    if (item.itemError) {
      return {
        merged,
        by_provider: [],
        by_status: [],
        group_error_item: entry.item_index,
      };
    }
    if (item.providerTruthy
      && item.providerToken !== null) {
      group(byProvider, item.providerToken, entry.id_token);
    }
    if (item.statusTruthy && item.statusToken !== null) {
      group(byStatus, item.statusToken, entry.id_token);
    }
  }
  return {
    merged,
    by_provider: byProvider,
    by_status: byStatus,
    group_error_item: -1,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "select_index") return selectIndex(params);
  if (method === "find_capability") {
    return findCapability(params);
  }
  if (method === "merge") return merge(params);
  return fail(
    "unknown_method",
    `unknown model registry method: ${method}`);
}

export interface ModelRegistryRequest {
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

export function dispatchModelRegistry(
  request: ModelRegistryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.model_registry_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ModelRegistryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchModelRegistry(request),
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
