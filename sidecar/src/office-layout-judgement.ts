// Office layout judgement core: the deterministic
// verdicts behind company office layout saving --
// design-field whitelist, nested business-key
// refusal in traversal order, unknown top-level
// keys, theme_color shape, scale conversion and
// 0.7-1.4 bounds, serialized size cap, and office
// template name validation.
// This core stores nothing and reads nothing --
// Python keeps the layout keys and values and
// passes typed facts only: nested-key forbidden
// probes in traversal order, top-key known probes
// with unknown sort order, theme regex probe,
// scale numeric value, serialized length, template
// probe, and conversion error outcomes. Layout
// key names and values never cross IPC.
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
// in src/company_space/store.py
// validate_office_layout plus the template checks
// in update_office_layout): the
// rules are JARVIS's own judgement, moved here
// verbatim so office layout validation has ONE
// authority; the Python copy is deleted. Quirks
// preserved: the nested walk refuses the first
// forbidden key in depth-first insertion order
// before any top-level check; a sorted() failure
// on mixed-type unknown keys replays instead of
// the unknown-keys error; theme is judged before
// scale conversion, scale before serialized size;
// a NaN scale fails the range check; conversion
// errors replay as the original Python exception.
// Sidecar unavailable fails closed in Python: no
// layout verdict is fabricated and nothing saves.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: office layout validation is owner-global
// at this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OfficeLayoutCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OfficeLayoutCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OfficeLayoutCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : -1;
}

// Numeric fact: finite value, NaN, or signed
// infinity, so Python float semantics survive
// JSON transport exactly.
function asNumber(value: unknown): number {
  const fact = asObj(value);
  if (fact.kind === "nan") return Number.NaN;
  if (fact.kind === "inf") return fact.sign === -1 ? -Infinity : Infinity;
  return typeof fact.value === "number" ? fact.value : Number.NaN;
}

function errorVerdict(fact: string, index = -1): Obj {
  return { outcome: "error", fact, index };
}

function layoutPlan(params: Obj): Obj {
  if (asBool(params.is_none)) return { outcome: "none" };
  if (!asBool(params.is_dict)) return { outcome: "not_object" };
  // Nested walk first, in the deleted Python
  // depth-first order: the first forbidden key
  // or traversal error decides.
  for (const raw of asList(params.walk_nodes)) {
    const node = asObj(raw);
    if (asBool(node.forbidden)) {
      return { outcome: "forbidden", index: asInt(node.index) };
    }
    if (asBool(node.error)) {
      return errorVerdict("walk", asInt(node.index));
    }
  }
  if (asBool(params.unknown_error)) return errorVerdict("unknown");
  const unknown = asList(params.top_keys)
    .map(asObj)
    .filter((key) => !asBool(key.known));
  if (unknown.length > 0) {
    if (asBool(params.unknown_sort_error)) {
      return errorVerdict("unknown_sort");
    }
    return {
      outcome: "unknown_keys",
      order: asList(params.unknown_order).map(asInt),
    };
  }
  if (asBool(params.copy_error)) return errorVerdict("copy");
  if (asBool(params.theme_present)) {
    if (asBool(params.theme_error)) return errorVerdict("theme");
    if (!asBool(params.theme_match)) return { outcome: "bad_theme" };
  }
  if (asBool(params.scale_present)) {
    if (asBool(params.scale_error)) return errorVerdict("scale");
    const scale = asNumber(params.scale_value);
    if (!(scale >= 0.7 && scale <= 1.4)) {
      return { outcome: "bad_scale_range" };
    }
  }
  if (asBool(params.size_error)) return errorVerdict("size");
  if (asInt(params.size_length) > 16384) return { outcome: "too_large" };
  return { outcome: "ok" };
}

function templateUpdatePlan(params: Obj): Obj {
  if (asBool(params.is_none)) return { outcome: "none" };
  if (asBool(params.error)) return errorVerdict("template");
  const probe = asInt(params.probe);
  if (probe < 0 || probe > 2) return { outcome: "unknown_template" };
  return { outcome: "ok", probe };
}

export interface OfficeLayoutRequest {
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

export function dispatchOfficeLayout(
  request: OfficeLayoutRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.office_layout_space_id);
  switch (request.method) {
    case "layout":
      return layoutPlan(params);
    case "template_update":
      return templateUpdatePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown office layout method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OfficeLayoutRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOfficeLayout(request),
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
