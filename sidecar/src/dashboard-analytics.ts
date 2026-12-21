// Dashboard analytics core: the cockpit chart aggregation
// judgement (analytics window clamp 1..90 days, per-day
// audit-event buckets total/allowed/denied with
// state_change counted only as noise, sampled<actual
// truncation flag; event breakdown partition of
// "type:outcome" keys, noise exclusion, int(count or 0)
// conversion quirks, stable count-descending order,
// total_events int(or 0)), as deterministic verdicts.
// This core stores nothing and reads nothing -- Python
// keeps audit rows, dates and principals as single truth
// and passes typed facts only: bucket index per event,
// system event_type/outcome strings, breakdown key
// strings and numeric value facts. Audit payloads,
// principal ids and credentials never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/gateway/dashboard.py event_timeseries /
// event_breakdown): the rules are JARVIS's own judgement,
// moved here verbatim so the verdict has ONE authority;
// the Python copy is deleted. Quirks preserved: the
// window clamps after int() conversion (bool/float/string
// days convert first, conversion errors keep their Python
// error class); events outside the axis are skipped
// before the noise check; noise events never enter total;
// only allow/allowed and deny/denied outcomes count, any
// other outcome still enters total; breakdown counts use
// int(count or 0) (falsy counts become 0 without
// conversion, float counts cut toward zero, string
// counts parse as Python int, conversion errors keep
// their Python error class and abort before total_events
// is converted); breakdown order is stable for equal
// counts. Counts return as decimal strings so exact
// integers survive.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the global_legacy bucket (dashboard analytics
//   has no bound Space), which grants nothing. Sidecar
//   unavailable fails closed in Python: the call raises,
//   no chart aggregation is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class DashboardAnalyticsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DashboardAnalyticsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DashboardAnalyticsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface Fact {
  kind: string;
  value: unknown;
  truthy: boolean;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
    truthy: obj.truthy === true,
  };
}

type IntResult = { ok: true; value: bigint } | { ok: false; error: string; message: string };

const PY_SPACE = /^[\s\u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\s\u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/g;

function parsePyIntText(text: string): IntResult {
  const trimmed = text.replace(PY_SPACE, "");
  const match = /^([+-]?)([0-9](?:_?[0-9])*)$/.exec(trimmed);
  if (!match) {
    return { ok: false, error: "ValueError", message: `invalid literal for int(): ${text}` };
  }
  const digits = match[2].replace(/_/g, "");
  return { ok: true, value: BigInt((match[1] === "-" ? "-" : "") + digits) };
}

// Python int(fact) with error class preserved.
function pyInt(fact: Fact): IntResult {
  switch (fact.kind) {
    case "bool":
      return { ok: true, value: fact.value === true ? 1n : 0n };
    case "int":
      return parsePyIntText(String(fact.value));
    case "float": {
      if (fact.value === "nan") {
        return { ok: false, error: "ValueError", message: "cannot convert float NaN to integer" };
      }
      if (fact.value === "inf" || fact.value === "-inf") {
        return { ok: false, error: "OverflowError", message: "cannot convert float infinity to integer" };
      }
      const num = typeof fact.value === "number" ? fact.value : Number(fact.value);
      return { ok: true, value: BigInt(Math.trunc(num)) };
    }
    case "string":
    case "bytes":
      return parsePyIntText(String(fact.value ?? ""));
    default:
      return { ok: false, error: "TypeError", message: "int() argument must be a string, a bytes-like object or a real number" };
  }
}

// Python int(fact or 0): falsy facts become 0 unconverted.
function pyIntOrZero(fact: Fact): IntResult {
  if (!fact.truthy) return { ok: true, value: 0n };
  return pyInt(fact);
}

function err(error: string, message: string): Record<string, unknown> {
  return { error, message };
}

function clampDays(params: Obj): Record<string, unknown> {
  const converted = pyInt(asFact(params.days));
  if (!converted.ok) return err(converted.error, converted.message);
  const clamped = converted.value < 1n ? 1n : converted.value > 90n ? 90n : converted.value;
  return { error: null, message: null, days: Number(clamped) };
}

function timeseries(params: Obj): Record<string, unknown> {
  const bucketCount = typeof params.bucket_count === "number" ? params.bucket_count : 0;
  const buckets = Array.from({ length: Math.max(0, bucketCount) }, () => ({
    total: 0,
    allowed: 0,
    denied: 0,
    noise: 0,
  }));
  const events = Array.isArray(params.events) ? params.events : [];
  for (const raw of events) {
    const event = asObj(raw);
    const index = typeof event.bucket === "number" ? event.bucket : -1;
    if (index < 0 || index >= buckets.length) continue;
    const bucket = buckets[index];
    if (event.event_type === "state_change") {
      bucket.noise += 1;
      continue;
    }
    bucket.total += 1;
    if (event.outcome === "allow" || event.outcome === "allowed") {
      bucket.allowed += 1;
    } else if (event.outcome === "deny" || event.outcome === "denied") {
      bucket.denied += 1;
    }
  }
  const sampled = typeof params.sampled === "number" ? params.sampled : 0;
  const actual = typeof params.actual === "number" ? params.actual : 0;
  return {
    error: null,
    message: null,
    buckets,
    sampled_events: sampled,
    actual_events: actual,
    sampled_lt_actual: sampled < actual,
  };
}

function breakdown(params: Obj): Record<string, unknown> {
  const rows = Array.isArray(params.rows) ? params.rows : [];
  const items: Array<{ type: string; outcome: string; count: bigint; order: number }> = [];
  let excluded = 0n;
  for (let i = 0; i < rows.length; i += 1) {
    const row = asObj(rows[i]);
    const key = typeof row.key === "string" ? row.key : "";
    const colon = key.indexOf(":");
    const type = colon >= 0 ? key.slice(0, colon) : key;
    const outcome = colon >= 0 ? key.slice(colon + 1) : "";
    const converted = pyIntOrZero(asFact(row.count));
    if (!converted.ok) return err(converted.error, converted.message);
    if (type === "state_change") {
      excluded += converted.value;
      continue;
    }
    items.push({ type, outcome, count: converted.value, order: i });
  }
  items.sort((a, b) => (a.count === b.count ? a.order - b.order : a.count > b.count ? -1 : 1));
  const total = pyIntOrZero(asFact(params.total_events));
  if (!total.ok) return err(total.error, total.message);
  return {
    error: null,
    message: null,
    items: items.map((item) => ({
      type: item.type,
      outcome: item.outcome,
      count: item.count.toString(),
    })),
    excluded_noise_events: excluded.toString(),
    total_events: total.value.toString(),
  };
}

export interface DashboardAnalyticsRequest {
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

export function dispatchDashboardAnalytics(
  request: DashboardAnalyticsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.dashboard_analytics_space_id);
  switch (request.method) {
    case "clamp_days":
      return clampDays(params);
    case "timeseries":
      return timeseries(params);
    case "breakdown":
      return breakdown(params);
    default:
      return fail(
        "unknown_method",
        `unknown dashboard analytics method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DashboardAnalyticsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDashboardAnalytics(request),
      }),
    );
  } catch (error) {
    const errObj = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: errObj.name,
          message: errObj.message,
          reason: errObj.reason,
          params: errObj.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
