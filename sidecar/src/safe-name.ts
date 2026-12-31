// Safe name core: the export file-name sanitization
// judgement (leading/trailing Python-whitespace strip,
// runs of non-allowed characters collapsed to one dash,
// leading/trailing dot/dash strip, 120-codepoint
// truncation, empty-name fallback, Windows reserved
// first-segment guard with underscore prefix) as a
// deterministic unit plan. This core stores nothing and
// reads nothing -- Python keeps the file name itself,
// the fallback text and export packaging as single
// truth and passes typed facts only: per-codepoint
// class (other / allowed / dot / dash / Python-space),
// a reserved-symbol code limited to the alphabet the
// reserved names use, and the guard flag. The name and
// fallback never cross IPC; kept indices map back
// locally (-1 = inserted dash).
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/common/safe_name.py): the rules are JARVIS's own
// judgement, moved here verbatim so export file-name
// sanitization has ONE authority; the Python copy is
// deleted. Quirks preserved: whitespace strip happens
// before run collapsing (interior whitespace is just
// another replaced run), dot/dash strip happens after
// collapsing, truncation to 120 happens before the
// fallback and reserved checks (a capped trailing
// dot/dash stays), the reserved check reads the first
// dot-segment of the capped name case-insensitively
// and only when the caller binds the guard, and the
// fallback itself is never sanitized. Sidecar
// unavailable fails closed in Python: export refuses
// instead of fabricating a file name.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// file-name judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SafeNameCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SafeNameCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SafeNameCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function numArray(value: unknown): number[] {
  return Array.isArray(value)
    ? value.map((v) => (typeof v === "number" ? v : 0))
    : [];
}

// Per-codepoint classes from the Python fact extractor.
const CLS_OTHER = 0;
const CLS_ALLOWED = 1;
const CLS_DOT = 2;
const CLS_DASH = 3;
const CLS_SPACE = 4;

// Reserved-symbol alphabet: symbol code is the 1-based
// index into this string, 0 = not a reserved symbol.
const RESERVED_ALPHABET = "CONPRAUXLMT123456789";
const WINDOWS_RESERVED = new Set([
  "CON", "PRN", "AUX", "NUL",
  ...Array.from({ length: 9 }, (_, i) => `COM${i + 1}`),
  ...Array.from({ length: 9 }, (_, i) => `LPT${i + 1}`),
]);

const MAX_UNITS = 120;

function sanitizeVerdict(p: Obj): Record<string, unknown> {
  const classes = numArray(p.classes);
  const symbols = numArray(p.symbols);
  const guard = p.guard_windows_reserved === true;

  // 1. Strip leading/trailing Python whitespace.
  let lo = 0;
  let hi = classes.length;
  while (lo < hi && classes[lo] === CLS_SPACE) lo++;
  while (hi > lo && classes[hi - 1] === CLS_SPACE) hi--;

  // 2. Collapse runs of other/space to one inserted dash
  //    (-1); allowed/dot/dash keep their source index.
  const units: number[] = [];
  let inRun = false;
  for (let i = lo; i < hi; i++) {
    const cls = classes[i];
    if (cls === CLS_OTHER || cls === CLS_SPACE) {
      if (!inRun) units.push(-1);
      inRun = true;
    } else {
      units.push(i);
      inRun = false;
    }
  }

  // 3. Strip leading/trailing dot/dash units (kept dots
  //    and dashes, and inserted dashes alike).
  const isDotOrDash = (unit: number): boolean =>
    unit === -1 || classes[unit] === CLS_DOT || classes[unit] === CLS_DASH;
  let start = 0;
  let end = units.length;
  while (start < end && isDotOrDash(units[start])) start++;
  while (end > start && isDotOrDash(units[end - 1])) end--;
  const stripped = units.slice(start, end);

  // 4. Truncate, then empty means fallback.
  const capped = stripped.slice(0, MAX_UNITS);
  if (capped.length === 0) {
    return { units: [], use_fallback: true, prefix_underscore: false };
  }

  // 5. Windows reserved first segment of the capped
  //    name, only under the caller-bound guard. A unit
  //    with no reserved symbol (or an inserted dash)
  //    can never spell a reserved name.
  let prefix = false;
  if (guard) {
    let segment = "";
    for (const unit of capped) {
      if (unit !== -1 && classes[unit] === CLS_DOT) break;
      const sym = unit === -1 ? 0 : (symbols[unit] ?? 0);
      segment +=
        sym >= 1 && sym <= RESERVED_ALPHABET.length
          ? RESERVED_ALPHABET[sym - 1]
          : "\0";
    }
    prefix = WINDOWS_RESERVED.has(segment);
  }
  return {
    units: capped,
    use_fallback: false,
    prefix_underscore: prefix,
  };
}

export interface SafeNameRequest {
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

export function dispatchSafeName(
  request: SafeNameRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.safe_name_space_id);
  switch (request.method) {
    case "sanitize":
      return sanitizeVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown safe name method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SafeNameRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSafeName(request),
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
