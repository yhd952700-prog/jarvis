// Compatibility matrix judgement core: all eight surfaces
// (plugin / connector / provider / db / api / config /
// credential / signing) present, and every row carrying a
// non-empty note and evidence pointer, as a deterministic
// verdict. This core stores nothing and reads nothing --
// Python keeps the MATRIX table (component, status, min
// version, note and evidence texts) and the markdown rendering
// as single truth, and passes typed facts only: each row's
// surface enum value and its note/evidence empty booleans
// (Python strip semantics computed locally). Component, note
// and evidence texts, file paths and any credential never
// cross IPC; user-facing messages are refilled locally in
// Python from the verdict kind and its parameters.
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
// the deleted Python judgement in src/upgrade/compat_matrix.py):
// - The matrix rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python copy
//   is deleted. Quirks preserved: missing surfaces are judged
//   before any row's note/evidence, the missing set is reported
//   sorted by surface value, duplicate surfaces collapse, and
//   the first row (in table order) lacking note or evidence is
//   the one reported.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (the matrix is global).
//   Sidecar unavailable fails closed in Python: the call raises
//   and no matrix is fabricated valid.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class CompatMatrixCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CompatMatrixCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CompatMatrixCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const SURFACES = [
  "plugin",
  "connector",
  "provider",
  "db",
  "api",
  "config",
  "credential",
  "signing",
];

function validate(params: Obj): Record<string, unknown> {
  const rows = (Array.isArray(params.rows) ? params.rows : []).map(asObj);
  const present = new Set(rows.map((row) => String(row.surface ?? "")));
  const missing = SURFACES.filter((surface) => !present.has(surface)).sort();
  if (missing.length > 0) {
    return { valid: false, kind: "missing", missing };
  }
  for (let index = 0; index < rows.length; index += 1) {
    if (rows[index].note_empty === true ||
        rows[index].evidence_empty === true) {
      return { valid: false, kind: "lacks", index };
    }
  }
  return { valid: true };
}

export interface CompatMatrixRequest {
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

export function dispatchCompatMatrix(
  request: CompatMatrixRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.compat_matrix_space_id);
  switch (request.method) {
    case "validate":
      return validate(params);
    default:
      return fail(
        "unknown_method",
        `unknown compat matrix method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CompatMatrixRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCompatMatrix(request),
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
