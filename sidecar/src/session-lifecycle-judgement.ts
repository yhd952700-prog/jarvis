// Session lifecycle judgement core: the deterministic
// verdicts behind
// src/integrations/hermes/session_lifecycle.py --
// env flag parsing, title-source validation,
// auto-title allowance, next-title lineage slot
// selection, activity-label / end-reason whitespace
// collapse + strip + cap (+ default), and safe
// filename component sanitise + strip + cap +
// hash-suffix selection. The former Python judgement
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// the env/iteration probes and the hashlib digest,
// passing typed facts only (per-codepoint classes,
// equality-probe booleans, candidate-number facts,
// symbol codes); titles, labels and session ids
// never cross, they are refilled locally from the
// segment / index verdicts returned here. A probe
// exception is re-raised locally from the source
// this core selects in the old evaluation order. A
// core outage fails closed and no lifecycle verdict
// is fabricated.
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
// judgement): the rules are JARVIS's own session
// lifecycle model (itself ported from Hermes
// runtime_session_lifecycle semantics), moved
// here verbatim. Quirks preserved: the env flag
// is default-on and only 0/false/no/off (after
// strip+lower) disable it; an automatic title may
// replace a user title only when that title is
// blank; lineage numbering starts at (2) and
// takes the first free slot; label/reason caps
// are 120 codepoints after collapse+strip and
// may end on the collapsed space; the safe
// component caps at 96, falls back to "session",
// and only an unchanged non-empty component
// skips the hash suffix. Narrowing registered:
// non-standard operands (evil truthiness / strip
// / lower / equality / iteration probes) keep
// their Python probes locally in the old order
// and this core selects the error source /
// verdict for the extracted facts; probe
// side-effect interleaving for such operands may
// differ because facts are probed before the
// verdict call; module-global monkeypatch
// surfaces (TITLE_SOURCES, AUTO_TITLE_SOURCES,
// ACTIVITY_LABEL_MAX, END_REASON_MAX) cross or
// refill as facts. A core outage inside an error
// handler masks the in-flight error and fails
// closed, never a fabricated verdict.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the lifecycle model is
// owner-global; Space binding lives in the
// gateway layer and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SessionLifecycleCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SessionLifecycleCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SessionLifecycleCoreError(reason, message, params);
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

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

const OFF_ALPHABET = "0falseno";
const OFF_VALUES = new Set(["0", "false", "no", "off"]);

function enabledOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const symbols = asArr(params.symbols);
  let text = "";
  for (const symbol of symbols) {
    const code = Number(symbol);
    if (!Number.isInteger(code) || code < 1 || code > OFF_ALPHABET.length) {
      return { action: "enabled", enabled: true };
    }
    text += OFF_ALPHABET[code - 1];
  }
  return { action: "enabled", enabled: !OFF_VALUES.has(text) };
}

function validateSourceOp(params: Record<string, unknown>): Verdict {
  for (const probe of asArr(params.probes)) {
    const entry = asObj(probe);
    if (entry.error) return raiseSource(entry.error);
    if (entry.eq === true) return { action: "valid" };
  }
  return { action: "invalid" };
}

function autoTitleAllowedOp(params: Record<string, unknown>): Verdict {
  if (params.eq_error) return raiseSource(params.eq_error);
  if (params.eq_user !== true) {
    return { action: "allowed", allowed: true };
  }
  if (params.title_error) return raiseSource(params.title_error);
  return { action: "allowed", allowed: params.title_truthy !== true };
}

function nextTitleOp(params: Record<string, unknown>): Verdict {
  if (params.base_error) return raiseSource(params.base_error);
  if (params.base_empty === true) return { action: "empty_base" };
  const taken = new Set<number>();
  for (const item of asArr(params.items)) {
    const entry = asObj(item);
    if (entry.error) return raiseSource(entry.error);
    const match = Number(entry.match ?? 0);
    if (Number.isInteger(match) && match >= 1) taken.add(match);
  }
  if (!taken.has(1)) return { action: "title", n: 0 };
  let n = 2;
  while (taken.has(n)) n += 1;
  return { action: "title", n };
}

const LABEL_MAX = 120;

function cleanSegments(classes: unknown[], cap: number): [number, number][] {
  // Tokens: non-whitespace runs and single collapsed
  // spaces; strip end spaces; cap LABEL_MAX.
  const tokens: [number, number][] = [];
  let i = 0;
  while (i < classes.length) {
    if (Number(classes[i]) === 1) {
      tokens.push([-1, -1]);
      while (i < classes.length && Number(classes[i]) === 1) i += 1;
    } else {
      const start = i;
      while (i < classes.length && Number(classes[i]) !== 1) i += 1;
      tokens.push([start, i]);
    }
  }
  while (tokens.length && tokens[0][0] === -1) tokens.shift();
  while (tokens.length && tokens[tokens.length - 1][0] === -1) {
    tokens.pop();
  }
  const total = tokens.reduce(
    (sum, [start, end]) => sum + (start === -1 ? 1 : end - start),
    0,
  );
  const segments: [number, number][] = [];
  let budget = cap < 0 ? Math.max(0, total + cap) : cap;
  for (const [start, end] of tokens) {
    if (budget <= 0) break;
    if (start === -1) {
      segments.push([-1, -1]);
      budget -= 1;
    } else {
      const take = Math.min(end - start, budget);
      segments.push([start, start + take]);
      budget -= take;
    }
  }
  return segments;
}

function cleanOp(
  params: Record<string, unknown>,
  withDefault: boolean,
): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const cap = Number(params.cap);
  const classes = asArr(params.classes);
  const collapsedEmpty = classes.every((c) => Number(c) === 1);
  const segments = cleanSegments(
    classes,
    Number.isInteger(cap) ? cap : LABEL_MAX,
  );
  if (withDefault && collapsedEmpty) {
    // Old: (text or "ended")[:cap] -- cap applies to
    // the default word too.
    const capValue = Number(params.cap);
    const capInt = Number.isInteger(capValue) ? capValue : LABEL_MAX;
    const take =
      capInt < 0 ? Math.max(0, 5 + capInt) : Math.min(5, capInt);
    return { action: "default", take };
  }
  return { action: "clean", segments };
}

const COMPONENT_MAX = 96;

function safeComponentOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const classes = asArr(params.classes).map((c) => Number(c));
  let start = 0;
  let end = classes.length;
  // Strip leading/trailing '.' / '_' after replacement:
  // class 0 (replaced by '_'), 2 (dot), 3 (underscore).
  while (start < end && classes[start] !== 1) start += 1;
  while (end > start && classes[end - 1] !== 1) end -= 1;
  const strippedLength = end - start;
  const cappedEnd = start + Math.min(strippedLength, COMPONENT_MAX);
  const useSession = strippedLength === 0;
  const unchanged =
    classes.length > 0 &&
    start === 0 &&
    cappedEnd === classes.length &&
    classes.every((c) => c !== 0 && c !== 2);
  return {
    action: "component",
    start,
    end: cappedEnd,
    use_session: useSession,
    needs_digest: !unchanged,
  };
}

export interface SessionLifecycleRequest {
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

export function dispatchSessionLifecycle(
  request: SessionLifecycleRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.session_lifecycle_space_id);
  switch (request.method) {
    case "session_lifecycle":
      switch (params.phase) {
        case "enabled":
          return enabledOp(params);
        case "validate_source":
          return validateSourceOp(params);
        case "auto_title_allowed":
          return autoTitleAllowedOp(params);
        case "next_title":
          return nextTitleOp(params);
        case "clean_label":
          return cleanOp(params, false);
        case "clean_reason":
          return cleanOp(params, true);
        case "safe_component":
          return safeComponentOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown session_lifecycle phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown session_lifecycle method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SessionLifecycleRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchSessionLifecycle(request) }),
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
