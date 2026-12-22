// GitHub digest judgement core: the deterministic
// verdicts behind the read-only GitHub digest
// surface (src/integrations/github_digest.py) --
// configured two-route selection with the PAT
// short-circuit, status source/missing selection,
// digest target selection (explicit list verbatim,
// empty list falls back to listed repositories with
// truthy full_name filter and cap 10), per-repo
// error entries with last-error overwrite and
// ok/partial/error status, open counts and the
// per-repo slice, Python int(number or 0)
// conversion, and the 300-char error cap. This
// core stores nothing and reads nothing -- Python
// keeps the PAT / connection-centre token, the
// GitHub adapter network probes, repo names,
// titles, urls and error text, passing typed
// facts only (probe outcomes, counts, lengths,
// per-char classes); originals never cross IPC
// and are refilled locally, and a probe exception
// is re-raised locally from the source this core
// selects in the old evaluation order. The shared
// centre-connected probe and status-dict skeleton
// (notion/slack shared) stay Python data plane.
// Cold path (user-triggered digest read); a core
// outage fails closed and no verdict is
// fabricated.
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
// (carried over from the deleted Python judgement
// in src/integrations/github_digest.py): the
// rules are JARVIS's own judgement, moved here
// verbatim so GitHub digest judgement has ONE
// authority; the Python copy is deleted. Quirks
// preserved: a configured PAT short-circuits the
// centre probe for is_github_configured but
// github_status probes both routes; explicit
// repos are used verbatim (no filter, no cap)
// while the listed fallback keeps truthy
// full_names capped at 10; a per-repo probe
// failure becomes an error entry and the
// top-level error is the LAST such failure,
// capped at 300 chars; counts are the full
// list lengths while entries slice by
// per_repo_issues with Python slice semantics
// (negative counts from the end); number is
// Python int(value or 0) including bool=1, float
// truncation toward zero, int-string grammar
// with single underscores between digits,
// Unicode decimal digits and the 4300-digit
// limit.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the digest surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class GithubDigestCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "GithubDigestCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new GithubDigestCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : 0;
}

// --- configured / status -------------------------------------------

function configuredOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.pat)) {
    return { need_center: false, configured: true };
  }
  if (params.center === null || params.center === undefined) {
    return { need_center: true, configured: null };
  }
  return { need_center: false, configured: asBool(params.center) };
}

function statusOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const pat = asBool(params.pat);
  const center = asBool(params.center);
  const configured = pat || center;
  return {
    configured,
    source: pat ? "pat" : center ? "connection_center" : "",
    missing_env: !configured,
  };
}

// --- digest plan / targets -----------------------------------------

function digestPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.fatal)) return { fatal: true };
  return { mode: asInt(params.explicit_count) > 0 ? "explicit" : "list" };
}

function digestTargetsOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.fatal)) return { fatal: true };
  if (asBool(params.list_error)) {
    return {
      status: "error",
      error_cap: Math.min(300, Math.max(0, asInt(params.error_len))),
    };
  }
  const selected: number[] = [];
  const present = asArr(params.present);
  for (let i = 0; i < present.length && selected.length < 10; i += 1) {
    if (asBool(present[i])) selected.push(i);
  }
  return { selected };
}

// --- digest slice ----------------------------------------------------

function sliceStop(
  perRepo: Record<string, unknown>,
  length: number,
): number | null {
  const kind = String(perRepo.kind || "");
  if (kind === "none") return length;
  let value: bigint;
  if (kind === "bool") {
    value = asBool(perRepo.value) ? 1n : 0n;
  } else if (kind === "int" || kind === "index") {
    try {
      value = BigInt(String(perRepo.value ?? "0"));
    } catch {
      return null;
    }
  } else {
    return null;
  }
  const len = BigInt(length);
  if (value >= 0n) return Number(value < len ? value : len);
  const stop = len + value;
  return Number(stop > 0n ? stop : 0n);
}

function digestSliceOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const perRepo = asObj(params.per_repo);
  const issuesStop = sliceStop(perRepo, asInt(params.issues_len));
  const prsStop = sliceStop(perRepo, asInt(params.prs_len));
  if (issuesStop === null || prsStop === null) return { valid: false };
  return { valid: true, issues_stop: issuesStop, prs_stop: prsStop };
}

// --- digest numbers: Python int(value or 0) -------------------------

type NumResult =
  | { ok: true; value: string }
  | { ok: false; kind: string };

function intFromStringChars(chars: unknown[]): NumResult {
  let start = 0;
  let end = chars.length;
  const kindAt = (i: number) => String(asObj(chars[i]).kind || "");
  while (start < end && kindAt(start) === "space") start += 1;
  while (end > start && kindAt(end - 1) === "space") end -= 1;
  let sign = 1n;
  if (start < end && kindAt(start) === "sign") {
    sign = asInt(asObj(chars[start]).value) < 0 ? -1n : 1n;
    start += 1;
  }
  let digits = "";
  let digitCount = 0;
  let prevDigit = false;
  let prevUnderscore = false;
  for (let i = start; i < end; i += 1) {
    const kind = kindAt(i);
    if (kind === "digit") {
      digits += String(asInt(asObj(chars[i]).value));
      digitCount += 1;
      prevDigit = true;
      prevUnderscore = false;
    } else if (kind === "underscore") {
      if (!prevDigit || prevUnderscore) {
        return { ok: false, kind: "value" };
      }
      prevDigit = false;
      prevUnderscore = true;
    } else {
      return { ok: false, kind: "value" };
    }
  }
  if (digitCount === 0 || prevUnderscore) {
    return { ok: false, kind: "value" };
  }
  if (digitCount > 4300) return { ok: false, kind: "limit" };
  return { ok: true, value: (sign * BigInt(digits)).toString() };
}

function convertNumber(fact: Record<string, unknown>): NumResult {
  const kind = String(fact.kind || "");
  if (kind === "int") {
    try {
      return { ok: true, value: BigInt(String(fact.value ?? "0")).toString() };
    } catch {
      return { ok: false, kind: "value" };
    }
  }
  if (kind === "bool") {
    return { ok: true, value: asBool(fact.value) ? "1" : "0" };
  }
  if (kind === "float") {
    const text = String(fact.value ?? "");
    if (text === "inf" || text === "-inf") {
      return { ok: false, kind: "overflow" };
    }
    if (text === "nan") return { ok: false, kind: "value_nan" };
    const num = Number(text);
    if (!Number.isFinite(num)) return { ok: false, kind: "overflow" };
    return { ok: true, value: BigInt(Math.trunc(num)).toString() };
  }
  if (kind === "str") return intFromStringChars(asArr(fact.chars));
  if (kind === "probe") {
    if (asBool(fact.probe_error)) return { ok: false, kind: "probe" };
    return { ok: true, value: String(fact.probe_value ?? "0") };
  }
  return { ok: false, kind: "probe" };
}

function digestNumbersOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const items = asArr(params.items);
  const extractionFatal = asInt(params.extraction_fatal_index);
  const extractionStage = asInt(params.extraction_fatal_stage);
  const numbers: string[] = [];
  // Old per-item order: number conversion, then
  // title, then url. An extraction failure at
  // stage 0 (number probe) precedes conversion of
  // its item; a title/url failure follows the
  // conversion of its item but precedes every
  // later item. Select the earliest failure.
  for (let i = 0; i < items.length; i += 1) {
    if (i === extractionFatal && extractionStage === 0) {
      const fact = asObj(items[i]);
      if (String(fact.kind || "") === "probe" && asBool(fact.probe_error)) {
        return { fatal: { index: i, kind: "probe" }, numbers };
      }
      return { fatal: { index: i, kind: "extraction" }, numbers };
    }
    const result = convertNumber(asObj(items[i]));
    if (!result.ok) {
      return { fatal: { index: i, kind: result.kind }, numbers };
    }
    numbers.push(result.value);
    if (i === extractionFatal && extractionStage > 0) {
      return { fatal: { index: i, kind: "extraction" }, numbers };
    }
  }
  if (extractionFatal >= items.length && extractionFatal >= 0) {
    return {
      fatal: { index: extractionFatal, kind: "extraction" },
      numbers,
    };
  }
  return { fatal: null, numbers };
}

// --- digest assemble -------------------------------------------------

function digestAssembleOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.fatal)) return { fatal: true };
  const repos = asArr(params.repos);
  const errorCaps: (number | null)[] = [];
  let errorIndex = -1;
  for (let i = 0; i < repos.length; i += 1) {
    const errorLen = asObj(repos[i]).error_len;
    if (typeof errorLen === "number") {
      errorCaps.push(Math.min(300, Math.max(0, Math.trunc(errorLen))));
      errorIndex = i;
    } else {
      errorCaps.push(null);
    }
  }
  return {
    status: errorIndex >= 0 ? "partial" : "ok",
    error_index: errorIndex,
    error_caps: errorCaps,
  };
}

// --- dispatch --------------------------------------------------------

export interface GithubDigestRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchGithubDigest(
  request: GithubDigestRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.github_digest_space_id);
  switch (request.method) {
    case "configured":
      return configuredOp(params);
    case "status":
      return statusOp(params);
    case "digest_plan":
      return digestPlanOp(params);
    case "digest_targets":
      return digestTargetsOp(params);
    case "digest_slice":
      return digestSliceOp(params);
    case "digest_numbers":
      return digestNumbersOp(params);
    case "digest_assemble":
      return digestAssembleOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown github-digest method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as GithubDigestRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchGithubDigest(request),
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
