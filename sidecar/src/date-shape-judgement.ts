// Date-shape judgement core: the deterministic
// verdict behind the shape gate in
// parse_date_string in src/common/date_parse.py --
// only complete year-month-day strings pass, routed
// dayfirst for the legacy slash d/m/Y shape and
// yearfirst for ISO / Y/M/D / compact YYYYMMDD /
// month-name shapes, everything else refused before
// dateutil ever sees it (no partial dates completed
// with today, no two-digit years guessed). The
// former Python judgement (two shape regexes) is
// deleted; this core is the ONE authority. It stores
// nothing and reads nothing -- Python keeps the
// probes (isinstance kind first, the old strip()
// call, then a character-class skeleton of the
// stripped text) as the data plane, passing typed
// facts only (value kind, skeleton); the date text
// itself never crosses IPC. dateutil parsing and
// aware-to-UTC conversion stay local. A core outage
// fails closed: no verdict is fabricated and no
// date is parsed on a fabricated routing. Cold path
// only: agent-triggered DateTime tool calls, never
// a render loop.
//
// Skeleton alphabet (one code per character of the
// stripped text, same-code runs compressed by the
// adapter in ways the shape patterns cannot
// distinguish):
// "0" a Unicode decimal digit (the old regex \d),
// "A" any other ASCII letter, the literal letters
// T Z U C G M s t n d r h kept as themselves (time
// separator, zone names, ordinal suffixes), " "
// U+0020, "W" other Unicode whitespace (the old
// regex \s), "N" a newline, the punctuation
// - / : . , + as themselves, "X" anything else.
// Letter class below is every code standing for an
// ASCII letter; whitespace class is space/W/N.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rule is JARVIS's own date shape
// gate, moved here verbatim, dayfirst checked
// before yearfirst exactly as before. Quirks
// preserved: the legacy regexes were anchored with
// "$", which also matches before a single trailing
// newline, so a shape-valid string plus one
// trailing newline (reachable only through an evil
// strip() result, since the adapter strips first)
// still routes; two trailing newlines refuse;
// non-string values refuse, never coerced; Unicode
// decimal digits and Unicode whitespace count as
// \d / \s exactly as the Python regex read them.
// Narrowing registered: evil str-subclass strip()
// still runs (the old probe order), but the
// skeleton is read from the underlying storage of
// its result, exactly the buffer the legacy regex
// read; a strip() returning a non-string refuses
// through the adapter's captured probe error
// instead of the legacy regex TypeError site.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (a date string carries no
// Space data); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DateShapeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DateShapeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DateShapeCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

// Optional time tail, translated code-for-code from
// the deleted Python _TIME pattern.
const TIME =
  "(?:[T ]0{1,2}:0{2}(?::0{2}(?:\\.0{1,6})?)?" +
  "(?:[ WN]*(?:Z|UTC|GMT|[+-]0{2}:?0{2}))?)?";
const LETTER = "[ATZUCGMstndrh]";
const SPACE = "[ WN]";

const DAYFIRST = new RegExp(
  `^0{1,2}/0{1,2}/0{4}${TIME}$`,
);
const YEARFIRST = new RegExp(
  "^(?:" +
    `0{4}[-/]0{1,2}[-/]0{1,2}${TIME}` +
    "|0{8}" +
    `|${LETTER}{3,9}${SPACE}+0{1,2}(?:st|nd|rd|th)?,?${SPACE}+0{4}${TIME}` +
    `|0{1,2}(?:st|nd|rd|th)?[- ]${LETTER}{3,9}[- ,]+0{4}${TIME}` +
    ")$",
);

const SKELETON_CODES = /^[0ATZUCGMstndrh WN\-/:.,+X]*$/;

function matches(pattern: RegExp, skeleton: string): boolean {
  if (pattern.test(skeleton)) return true;
  // Legacy "$" anchor quirk: the pattern may also
  // end immediately before a single trailing
  // newline.
  return (
    skeleton.endsWith("N") && pattern.test(skeleton.slice(0, -1))
  );
}

function dateShape(params: Record<string, unknown>): Verdict {
  if (params.value_kind === "other") {
    return { action: "refuse" };
  }
  if (params.value_kind !== "str") {
    return fail(
      "bad_facts",
      `unknown date shape value kind: ${String(params.value_kind)}`,
    );
  }
  if (params.error_source !== undefined) {
    if (params.error_source === "strip_probe") {
      return { action: "raise", source: "strip_probe" };
    }
    return fail(
      "bad_facts",
      `unknown date shape error source: ${String(params.error_source)}`,
    );
  }
  const skeleton = params.skeleton;
  if (
    typeof skeleton !== "string" ||
    !SKELETON_CODES.test(skeleton)
  ) {
    return fail(
      "bad_facts",
      "date shape skeleton is not a code string",
    );
  }
  if (matches(DAYFIRST, skeleton)) return { action: "dayfirst" };
  if (matches(YEARFIRST, skeleton)) return { action: "yearfirst" };
  return { action: "refuse" };
}

export interface DateShapeRequest {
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

export function dispatchDateShape(
  request: DateShapeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.date_shape_space_id);
  switch (request.method) {
    case "date_shape_judgement":
      return dateShape(params);
    default:
      return fail(
        "unknown_method",
        `unknown date shape method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DateShapeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDateShape(request),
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
