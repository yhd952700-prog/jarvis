// Owner entries visibility judgement core: the
// owner-view judgement of the owner-entries face
// (internal entries and merged double doors are
// hidden from the owner view in registry order;
// include_internal returns every entry; filtered
// counts report internal entries and non-internal
// merged entries) as a deterministic plan. This
// core stores nothing and reads nothing -- Python
// keeps the entry registry as single truth and
// passes typed facts only: the include_internal
// boolean plus one internal/merged boolean pair
// per registry entry. Entry ids, labels, targets
// and chat hints never cross IPC; Python refills
// entry dicts locally by index.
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
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/owner_entries.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// owner-entry visibility has ONE authority; the
// Python copy is deleted. Registry order is kept:
// visible indices ascend in registry order, the
// panel order. Sidecar unavailable fails closed
// in Python: no visibility verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: owner entries are owner-global (the
// gateway owns the owner gate) and travel under
// the global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OwnerEntriesCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OwnerEntriesCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OwnerEntriesCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function resolvePlan(params: Obj): Record<string, unknown> {
  const facts = Array.isArray(params.entry_facts)
    ? params.entry_facts
    : [];
  const includeInternal = params.include_internal === true;
  const visibleIndices: number[] = [];
  let internalFiltered = 0;
  let mergedFiltered = 0;
  for (let index = 0; index < facts.length; index += 1) {
    const fact = asObj(facts[index]);
    const internal = fact.internal === true;
    const merged = fact.merged === true;
    if (internal) {
      internalFiltered += 1;
    } else if (merged) {
      mergedFiltered += 1;
    }
    if (includeInternal || (!internal && !merged)) {
      visibleIndices.push(index);
    }
  }
  return {
    visible_indices: visibleIndices,
    count: visibleIndices.length,
    total_registered: facts.length,
    internal_filtered: internalFiltered,
    merged_filtered: mergedFiltered,
  };
}

export interface OwnerEntriesRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchOwnerEntries(
  request: OwnerEntriesRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.owner_entries_space_id);
  switch (request.method) {
    case "resolve":
      return resolvePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown owner entries method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OwnerEntriesRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOwnerEntries(request),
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
