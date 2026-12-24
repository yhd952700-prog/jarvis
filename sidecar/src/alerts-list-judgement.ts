// Alerts list judgement core: the deterministic
// verdicts behind gateway observability list_alerts /
// list_alert_rules (GET /v1/alerts, GET /v1/alerts/rules,
// admin-only cold reads) -- recent-50 selection by
// fired_at descending (stable for equal keys, falsy
// fired_at counts as zero), alert/firing counts,
// status label and user message, and per-rule enabled
// status label, severity label selection (unknown or
// empty severity falls back to the first label) and
// user-message suffix. The former Python judgement is
// deleted; this core is the ONE authority. It stores
// nothing and reads nothing -- Python probes the
// AlertStore in the old order, extracting typed facts
// only: per-alert fired_at kind/value and per-rule
// enabled booleans plus severity label key indices.
// Alert/rule content, names, descriptions and
// exception text never cross IPC and are refilled
// locally; the store queries, attribute probes,
// decorate_alert and label text stay Python
// probe/data-plane work. A core outage fails closed:
// no alerts verdict is fabricated.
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
// Python store/attribute probes and decorate_alert
// stay Python; only their typed facts enter IPC.
// Quirks preserved: falsy fired_at sorts as zero,
// equal fired_at keeps store order, only the most
// recent 50 alerts are decorated/returned, empty
// store reports a real zero with the no-alerts
// message, firing label follows the firing list
// being non-empty, and rule severity/enabled are
// re-probed per display field in the old order (the
// facts carry each probe separately). Narrowing:
// a non-numeric or NaN fired_at sort key with more
// than one alert is refused by the Python probe
// (the real Alert fired_at is a float timestamp);
// a single alert never needs a comparison.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: whole-machine alerts have no Space owner, so
// calls travel under the global_legacy envelope; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AlertsListCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AlertsListCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AlertsListCoreError(reason, message, params);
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

const RECENT_LIMIT = 50;

// Exact numeric key: sign of infinity, or a rational
// numerator/denominator (denominator a power of two
// for floats, 1 for ints) so int/float comparison
// matches Python exactly beyond the JS safe integer.
interface NumKey {
  inf: number; // -1, 0 finite, 1
  num: bigint;
  den: bigint;
}

function floatKey(value: number): NumKey {
  if (value === Number.POSITIVE_INFINITY) {
    return { inf: 1, num: 0n, den: 1n };
  }
  if (value === Number.NEGATIVE_INFINITY) {
    return { inf: -1, num: 0n, den: 1n };
  }
  const buf = new DataView(new ArrayBuffer(8));
  buf.setFloat64(0, value);
  const bits = buf.getBigUint64(0);
  const sign = (bits >> 63n) !== 0n ? -1n : 1n;
  const exp = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  if (exp === 0) {
    // Subnormal or zero: value = frac * 2^-1074.
    return { inf: 0, num: sign * frac, den: 1n << 1074n };
  }
  const mant = (1n << 52n) | frac;
  const shift = exp - 1075;
  if (shift >= 0) {
    return { inf: 0, num: sign * (mant << BigInt(shift)), den: 1n };
  }
  return { inf: 0, num: sign * mant, den: 1n << BigInt(-shift) };
}

function firedKey(
  fact: Record<string, unknown>,
  index: number,
): NumKey {
  const kind = fact.fired_kind;
  const value = fact.fired_value;
  if (kind === "zero") return { inf: 0, num: 0n, den: 1n };
  if (kind === "bool") return { inf: 0, num: 1n, den: 1n };
  if (kind === "int") {
    if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
      return fail(
        "bad_facts",
        `alerts fact rows[${index}].fired_value `
        + "is not a decimal string");
    }
    return { inf: 0, num: BigInt(value), den: 1n };
  }
  if (kind === "float") {
    if (typeof value !== "string" || value === ""
        || value === "nan") {
      return fail(
        "bad_facts",
        `alerts fact rows[${index}].fired_value `
        + "is not a float string");
    }
    const parsed = value === "inf"
      ? Number.POSITIVE_INFINITY
      : value === "-inf"
        ? Number.NEGATIVE_INFINITY
        : Number(value);
    if (Number.isNaN(parsed)) {
      return fail(
        "bad_facts",
        `alerts fact rows[${index}].fired_value `
        + "is not a float string");
    }
    return floatKey(parsed);
  }
  return fail(
    "bad_facts",
    `alerts fact rows[${index}].fired_kind is not known`);
}

function compareKeys(a: NumKey, b: NumKey): number {
  // Negative when a sorts before b (descending).
  if (a.inf !== b.inf) return a.inf > b.inf ? -1 : 1;
  if (a.inf !== 0) return 0;
  const left = a.num * b.den;
  const right = b.num * a.den;
  if (left === right) return 0;
  return left > right ? -1 : 1;
}

function judgeAlerts(
  params: Record<string, unknown>,
): Verdict {
  const firing = params.firing_count;
  if (typeof firing !== "string" || !/^\d+$/.test(firing)) {
    return fail(
      "bad_facts",
      "alerts fact firing_count is not a decimal string");
  }
  const facts = asArr(params.rows);
  const keys = facts.map((fact, index) =>
    firedKey(asObj(fact), index));
  const order = keys.map((_, index) => index);
  order.sort((a, b) => {
    const cmp = compareKeys(keys[a], keys[b]);
    return cmp !== 0 ? cmp : a - b;
  });
  const count = facts.length;
  const firingCount = BigInt(firing);
  return {
    count: String(count),
    firing_count: firing,
    recent_indices: order.slice(0, RECENT_LIMIT),
    status_label: firingCount > 0n ? "正在告警" : "正常",
    user_message: count > 0
      ? `当前有 ${count} 条告警记录，其中 ${firing} 条正在触发`
      : "当前没有告警",
  };
}

function labelCode(
  fact: Record<string, unknown>,
  field: string,
  index: number,
): number {
  const code = fact[field];
  if (typeof code !== "number" || !Number.isInteger(code)
      || code < -1 || code > 7) {
    return fail(
      "bad_facts",
      `alerts fact rows[${index}].${field} is not a label code`);
  }
  return code >= 0 ? code : 0;
}

function judgeRules(
  params: Record<string, unknown>,
): Verdict {
  const facts = asArr(params.rows);
  const rows = facts.map((raw, index) => {
    const fact = asObj(raw);
    if (typeof fact.enabled_status !== "boolean"
        || typeof fact.enabled_message !== "boolean") {
      return fail(
        "bad_facts",
        `alerts fact rows[${index}].enabled is not boolean`);
    }
    return {
      severity_label_code: labelCode(fact, "severity_code", index),
      severity_message_label_code: labelCode(
        fact, "severity_message_code", index),
      status_label: fact.enabled_status ? "已启用" : "未启用",
      user_message_suffix:
        fact.enabled_message ? "已启用" : "未启用",
    };
  });
  return { count: String(facts.length), rows };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "list") {
    return fail(
      "unknown_method",
      `unknown alerts list method: ${method}`);
  }
  if (params.phase === "alerts") return judgeAlerts(params);
  if (params.phase === "rules") return judgeRules(params);
  return fail(
    "unknown_phase",
    `unknown alerts list phase: ${String(params.phase)}`);
}

export interface AlertsListRequest {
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

export function dispatchAlertsList(
  request: AlertsListRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.alerts_list_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AlertsListRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAlertsList(request),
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
