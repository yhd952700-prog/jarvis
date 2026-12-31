// RSS subscription judgement core: the
// deterministic verdicts behind the
// subscription CRUD surface of
// src/ai/rss_monitor.py -- the Space-required
// gate, add name/interval/enabled gates with
// the 80-character name truncation, the
// per-Space 200-subscription cap, id
// collision, list per-Space selection, find
// first-match, update field gates with
// validator clearing on URL change, and
// delete cascade selection across
// subscriptions/entries/seen_keys. The
// former Python judgement is deleted; this
// core is the ONE authority. It stores
// nothing and reads nothing -- Python probes
// staged in the old order, extracting typed
// facts only: equality/truthiness booleans,
// text lengths and the clamped interval
// value. Space, name, URL and id text never
// cross IPC and are refilled locally; the
// SSRF literal-address check
// (validate_feed_url), feedparser parsing,
// the net_guard fetch guard, ledger IO,
// locks, clocks, uuid and audit stay Python
// executor work. A core outage fails
// closed: no verdict is fabricated.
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
// Python coercion/equality/truthiness probes
// stay Python; only their typed facts enter
// IPC. Narrowing registered: gateway bounded
// plain str/int/bool inputs and JSON-shaped
// ledger rows. Quirks preserved: the name
// gate precedes the URL gate and the URL
// gate precedes the interval gate in add;
// the cap counts only same-Space rows and
// is checked after the new row (uuid/clock)
// is built; update clears etag/last_modified
// only when a URL is supplied; delete drops
// entries/seen_keys only for the same Space
// and subscription, never a same-id twin in
// another Space; find with no Space matches
// any Space (fetch path).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: subscriptions are bound to a
// Space, so calls travel under that Space
// envelope (global_legacy only for the
// empty-Space refusal and the unbound
// interval/find probes); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RssSubscriptionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RssSubscriptionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RssSubscriptionCoreError(reason, message, params);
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
      "bad_facts", `rss subscription fact ${key} is not boolean`);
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
      "bad_facts", `rss subscription fact ${key} is not a count`);
  }
  return value;
}

function boolArr(value: unknown, key: string): boolean[] {
  return asArr(value).map((item) => {
    if (typeof item !== "boolean") {
      return fail(
        "bad_facts", `rss subscription fact ${key} is not boolean`);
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
      "bad_facts", "rss subscription error source is not a name");
  }
  return { action: "raise", source };
}

const MIN_INTERVAL = 300;
const MAX_INTERVAL = 7 * 24 * 3600;
const MAX_PER_SPACE = 200;

// Legacy _validate_interval: conversion failure
// (probe-captured) precedes the range gate; the
// clamped value fact decides the range.
function intervalVerdict(
  params: Record<string, unknown>,
): Verdict | null {
  if (boolFact(params, "interval_error")) {
    return { action: "raise", source: "interval_probe" };
  }
  const value = params.interval_value;
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", "rss subscription interval is not an integer");
  }
  if (value < MIN_INTERVAL || value > MAX_INTERVAL) {
    return { action: "refuse_interval_range" };
  }
  return null;
}

function judgeSpace(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return boolFact(params, "space_empty")
    ? { action: "refuse_space" }
    : { action: "ok" };
}

function judgeInterval(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const bad = intervalVerdict(params);
  if (bad) return bad;
  return { action: "ok", interval: params.interval_value };
}

function judgeAddGate(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (boolFact(params, "name_empty")) {
    return { action: "refuse_name" };
  }
  if (boolFact(params, "url_error")) {
    return { action: "raise", source: "url_probe" };
  }
  const bad = intervalVerdict(params);
  if (bad) return bad;
  return {
    action: "ok",
    name_keep: Math.min(intFact(params, "name_length"), 80),
    interval: params.interval_value,
    enabled: boolFact(params, "enabled"),
  };
}

function judgeAddCap(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const same = boolArr(params.space_eq, "space_eq")
    .filter(Boolean).length;
  // The cap value is a typed fact from the Python executor's
  // _MAX_SUBSCRIPTIONS_PER_SPACE (single source; monkeypatched in
  // tests). Absent fact keeps the legacy 200 default for parity
  // callers; a present-but-invalid fact fails closed via intFact.
  const cap = params.cap === undefined
    ? MAX_PER_SPACE
    : intFact(params, "cap");
  return same >= cap
    ? { action: "refuse_cap" }
    : { action: "ok" };
}

function judgeIdCollision(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return {
    action: "ok",
    collision: boolArr(params.matches, "matches").some(Boolean),
  };
}

function judgeList(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const indices = boolArr(params.space_eq, "space_eq")
    .flatMap((eq, index) => (eq ? [index] : []));
  return { action: "ok", indices };
}

function firstMatch(
  idEq: boolean[], spaceEq: boolean[], spacePresent: boolean,
): number {
  return idEq.findIndex(
    (eq, index) => eq && (!spacePresent || spaceEq[index]));
}

function judgeFind(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const idEq = boolArr(params.id_eq, "id_eq");
  const spaceEq = boolArr(params.space_eq, "space_eq");
  if (idEq.length !== spaceEq.length) {
    return fail(
      "bad_facts", "rss subscription find facts incomplete");
  }
  const index = firstMatch(
    idEq, spaceEq, boolFact(params, "space_present"));
  return index >= 0
    ? { action: "found", index }
    : { action: "refuse_missing" };
}

function judgeUpdateGate(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const namePresent = boolFact(params, "name_present");
  if (namePresent && boolFact(params, "name_empty")) {
    return { action: "refuse_name" };
  }
  const urlPresent = boolFact(params, "url_present");
  if (urlPresent && boolFact(params, "url_error")) {
    return { action: "raise", source: "url_probe" };
  }
  const intervalPresent = boolFact(params, "interval_present");
  if (intervalPresent) {
    const bad = intervalVerdict(params);
    if (bad) return bad;
  }
  return {
    action: "ok",
    name_keep: namePresent
      ? Math.min(intFact(params, "name_length"), 80)
      : null,
    clear_validators: urlPresent,
    interval: intervalPresent ? params.interval_value : null,
    enabled: boolFact(params, "enabled_present")
      ? boolFact(params, "enabled")
      : null,
  };
}

function keepIndices(
  idEq: boolean[], spaceEq: boolean[], key: string,
): number[] {
  if (idEq.length !== spaceEq.length) {
    return fail(
      "bad_facts", `rss subscription ${key} facts incomplete`);
  }
  return idEq.flatMap(
    (eq, index) => (eq && spaceEq[index] ? [] : [index]));
}

function judgeDelete(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const subIdEq = boolArr(params.sub_id_eq, "sub_id_eq");
  const subSpaceEq = boolArr(params.sub_space_eq, "sub_space_eq");
  if (subIdEq.length !== subSpaceEq.length) {
    return fail(
      "bad_facts", "rss subscription delete facts incomplete");
  }
  const index = firstMatch(subIdEq, subSpaceEq, true);
  if (index < 0) return { action: "refuse_missing" };
  return {
    action: "ok",
    index,
    keep_subscriptions: keepIndices(subIdEq, subSpaceEq, "sub"),
    keep_entries: keepIndices(
      boolArr(params.entry_id_eq, "entry_id_eq"),
      boolArr(params.entry_space_eq, "entry_space_eq"),
      "entry"),
    keep_seen: keepIndices(
      boolArr(params.seen_id_eq, "seen_id_eq"),
      boolArr(params.seen_space_eq, "seen_space_eq"),
      "seen"),
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "rss_subscription") {
    return fail(
      "unknown_method",
      `unknown rss subscription method: ${method}`);
  }
  switch (params.phase) {
    case "space": return judgeSpace(params);
    case "interval": return judgeInterval(params);
    case "add_gate": return judgeAddGate(params);
    case "add_cap": return judgeAddCap(params);
    case "id_collision": return judgeIdCollision(params);
    case "list": return judgeList(params);
    case "find": return judgeFind(params);
    case "update_gate": return judgeUpdateGate(params);
    case "delete": return judgeDelete(params);
    default:
      return fail(
        "unknown_phase",
        `unknown rss subscription phase: ${String(params.phase)}`);
  }
}

export interface RssSubscriptionRequest {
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

export function dispatchRssSubscription(
  request: RssSubscriptionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.rss_subscription_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RssSubscriptionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRssSubscription(request),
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
