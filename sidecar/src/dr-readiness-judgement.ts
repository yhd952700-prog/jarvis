// DR-readiness judgement core: the deterministic
// verdict behind src/backup/dr_readiness.py --
// assess_dr_readiness (status must be a dict, no
// local backup is a high finding, a backup older
// than max_age_hours is stale/high, an unencrypted
// backup is high, local_ready only with no high
// finding and a verified restore drill, offsite
// unconfigured is medium with a Hughes-approval
// action, ready only when local_ready and offsite
// is configured; never uploaded, never fabricated
// ready). The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python keeps the
// probes as the data plane, staged in the legacy
// order (isinstance gate, then float(now) with the
// clock read locally, then status.get("latest")
// and its truthiness, then timestamp get /
// truthiness-or-zero / float conversion, then the
// age comparison and stale-detail formatting, then
// encrypted get and truthiness, then the offsite
// truthiness probes in legacy sequence) and
// extracting typed facts only: input kind, probe
// outcomes, exact IEEE-754 bit patterns for the
// converted floats, and the exact stored value of
// max_age_hours. The status payload itself never
// crosses IPC. A core outage fails closed: no
// readiness verdict is fabricated either way.
// Cold path only: the security overview DR
// section, never a render or request loop.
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
// judgement): the rule is JARVIS's own DR
// readiness assessment, moved here verbatim.
// Quirks preserved: a falsy latest (missing,
// None, empty) is "no local backup" and the
// timestamp/encrypted probes never run; a falsy
// timestamp counts as epoch 0; age is
// max(0.0, (now - timestamp) / 3600.0) in Python
// double arithmetic, so a NaN age collapses to
// 0.0 and a future backup is age 0, never stale;
// stale is a strict age > max_age_hours exact
// comparison (a NaN limit is never stale, a
// Decimal NaN limit raises InvalidOperation as
// the legacy float/Decimal comparison did, an
// incomparable limit type raises the legacy
// TypeError wording); restore_drill_ok counts
// only when it is exactly True (identity, 1 does
// not verify the drill); the offsite flag is
// probed in legacy sequence -- finding, ready
// (only when local_ready), configured, action --
// and each probe result is used where legacy used
// it, so an inconsistent truthiness probe yields
// the same inconsistent verdict; probe errors
// captured by the adapter raise only where legacy
// raised them, in legacy order, and the
// stale-detail format probe still runs before the
// encrypted probe. Narrowing registered: the
// adapter extracts the exact stored value of
// max_age_hours (unbound as_integer_ratio for
// Decimal/Fraction), so an overridden
// rich-comparison on a numeric subclass -- or a
// custom comparator object as the limit -- is not
// honoured where the legacy comparison would have
// called it; absent such overrides the legacy
// comparison read the same stored value. The
// stale detail string is rendered locally from
// the age bit pattern this core returns and the
// original limit, so the limit text never crosses
// IPC.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (backup readiness is
// owner-global and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DrReadinessCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DrReadinessCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DrReadinessCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts",
      "dr readiness error_source is not a string",
    );
  }
  return value;
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `dr readiness fact ${key} is not a boolean`,
    );
  }
  return value;
}

const UINT = /^(0|[1-9][0-9]*)$/;

// Exact double from its IEEE-754 bit pattern
// (decimal string of the unsigned 64-bit pattern).
function doubleFromBits(raw: unknown, key: string): number {
  if (typeof raw !== "string" || !UINT.test(raw)) {
    return fail(
      "bad_facts",
      `dr readiness fact ${key} is not a bit pattern`,
    );
  }
  const bits = BigInt(raw);
  if (bits > 0xffffffffffffffffn) {
    return fail(
      "bad_facts",
      `dr readiness fact ${key} is not a bit pattern`,
    );
  }
  const view = new DataView(new ArrayBuffer(8));
  view.setBigUint64(0, bits);
  return view.getFloat64(0);
}

function bitsOf(value: number): string {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  return view.getBigUint64(0).toString();
}

// A converted float fact: class plus exact bits.
function floatFact(
  params: Record<string, unknown>,
  key: string,
): number {
  const obj = asObj(params[key]);
  const cls = obj.cls;
  if (
    cls !== "finite" && cls !== "nan" &&
    cls !== "inf" && cls !== "-inf"
  ) {
    return fail(
      "bad_facts",
      `dr readiness fact ${key} has unknown class: ${String(cls)}`,
    );
  }
  const value = doubleFromBits(obj.bits, key);
  const actual = Number.isNaN(value)
    ? "nan"
    : value === Infinity
      ? "inf"
      : value === -Infinity
        ? "-inf"
        : "finite";
  if (actual !== cls) {
    return fail(
      "bad_facts",
      `dr readiness fact ${key} class disagrees with bits`,
    );
  }
  return value;
}

// Exact rational of a finite double, for the
// age > max_age_hours comparison Python did
// exactly across int/float/Decimal/Fraction.
function rationalOfDouble(
  value: number,
): { num: bigint; den: bigint } {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const exp = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  if (exp === 0) {
    return { num: sign * frac, den: 1n << 1074n };
  }
  const mantissa = (1n << 52n) | frac;
  const shift = exp - 1075;
  if (shift >= 0) {
    return { num: sign * mantissa * (1n << BigInt(shift)), den: 1n };
  }
  return { num: sign * mantissa, den: 1n << BigInt(-shift) };
}

type Limit =
  | { kind: "bool"; value: boolean }
  | { kind: "int"; value: bigint }
  | { kind: "float"; value: number }
  | { kind: "rational"; num: bigint; den: bigint }
  | { kind: "decimal"; sign: number; digits: string; exponent: number }
  | { kind: "decimal_nan" }
  | { kind: "decimal_inf"; sign: number }
  | { kind: "other"; typeName: string };

const HEX = /^-?[0-9a-f]+$/;

// Signed hex integer (the adapter hex-encodes so a
// huge int limit never hits Python's int-to-string
// digit cap, which the legacy comparison did not).
function hexInt(raw: unknown): bigint | null {
  if (typeof raw !== "string" || !HEX.test(raw)) return null;
  const negative = raw.startsWith("-");
  const value = BigInt("0x" + (negative ? raw.slice(1) : raw));
  return negative ? -value : value;
}

function limitFact(params: Record<string, unknown>): Limit {
  const obj = asObj(params.max_age);
  switch (obj.kind) {
    case "bool":
      if (typeof obj.value !== "boolean") break;
      return { kind: "bool", value: obj.value };
    case "int": {
      const value = hexInt(obj.hex);
      if (value === null) break;
      return { kind: "int", value };
    }
    case "float":
      return { kind: "float", value: floatFact(obj, "value") };
    case "rational": {
      const num = hexInt(obj.num_hex);
      const den = hexInt(obj.den_hex);
      if (num === null || den === null || den <= 0n) break;
      return { kind: "rational", num, den };
    }
    case "decimal":
      if (
        (obj.sign !== 0 && obj.sign !== 1) ||
        typeof obj.digits !== "string" ||
        !/^[0-9]+$/.test(obj.digits) ||
        typeof obj.exponent !== "number" ||
        !Number.isInteger(obj.exponent)
      ) {
        break;
      }
      return {
        kind: "decimal",
        sign: obj.sign,
        digits: obj.digits,
        exponent: obj.exponent,
      };
    case "decimal_nan":
      return { kind: "decimal_nan" };
    case "decimal_inf":
      if (obj.sign !== 1 && obj.sign !== -1) break;
      return { kind: "decimal_inf", sign: obj.sign };
    case "other":
      if (typeof obj.type_name !== "string" || !obj.type_name) break;
      return { kind: "other", typeName: obj.type_name };
    default:
      break;
  }
  return fail("bad_facts", "dr readiness max_age fact is malformed");
}

// age > Decimal limit, exact. The Decimal arrives
// as sign/digits/exponent so a huge exponent never
// materialises a giant integer; out-of-double-range
// magnitudes short-circuit by digit count.
function staleVsDecimal(
  age: number,
  limit: Extract<Limit, { kind: "decimal" }>,
): boolean {
  const digits = limit.digits.replace(/^0+/, "");
  if (digits === "") return age > 0;
  if (limit.sign === 1) return true; // age >= 0 > negative
  if (age === Infinity) return true;
  if (age === 0) return false;
  const magnitude = limit.exponent + digits.length;
  // Limit >= 10^(magnitude-1); finite age < 10^309.
  if (magnitude - 1 > 309) return false;
  // Limit < 10^magnitude; positive age >= 5e-324.
  if (magnitude <= -324) return true;
  const a = rationalOfDouble(age);
  const d = BigInt(digits);
  if (limit.exponent >= 0) {
    return a.num > d * 10n ** BigInt(limit.exponent) * a.den;
  }
  return a.num * 10n ** BigInt(-limit.exponent) > d * a.den;
}

// age > limit, Python semantics. Age is never NaN
// (the max(0.0, ...) collapse) and never negative.
function isStale(age: number, limit: Limit): Verdict {
  switch (limit.kind) {
    case "decimal_nan":
      // float > Decimal('NaN') raised InvalidOperation.
      return { action: "raise_decimal_nan" };
    case "other":
      return {
        action: "raise_type",
        message:
          `'>' not supported between instances of ` +
          `'float' and '${limit.typeName}'`,
      };
    case "float":
      // Double/double: NaN limit is never stale.
      return { action: "age", stale: age > limit.value };
    case "decimal_inf":
      return { action: "age", stale: limit.sign < 0 };
    case "decimal":
      return { action: "age", stale: staleVsDecimal(age, limit) };
    default: {
      if (age === Infinity) return { action: "age", stale: true };
      const a = rationalOfDouble(age);
      const b = limit.kind === "bool"
        ? { num: limit.value ? 1n : 0n, den: 1n }
        : limit.kind === "int"
          ? { num: limit.value, den: 1n }
          : { num: limit.num, den: limit.den };
      return {
        action: "age",
        stale: a.num * b.den > b.num * a.den,
      };
    }
  }
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function branchFacts(params: Record<string, unknown>): {
  branch: string;
  stale: boolean | null;
  encrypted: boolean | null;
  restoreIsTrue: boolean;
} {
  const branch = params.branch;
  if (branch !== "no_backup" && branch !== "has_latest") {
    fail(
      "bad_facts",
      `dr readiness branch is unknown: ${String(branch)}`,
    );
  }
  const restore = boolFact(params, "restore_is_true");
  if (restore === null) {
    fail("bad_facts", "dr readiness restore_is_true is missing");
  }
  return {
    branch: branch as string,
    stale: boolFact(params, "stale"),
    encrypted: boolFact(params, "encrypted_truthy"),
    restoreIsTrue: restore as boolean,
  };
}

function localReady(
  branch: string,
  stale: boolean | null,
  encrypted: boolean | null,
  restoreIsTrue: boolean,
): boolean {
  // Legacy: no backup, stale, or unencrypted each
  // put a high finding in the list (local_ready =
  // no high finding); an unverified drill then
  // forces local_ready false either way.
  let ready = branch === "has_latest" &&
    stale !== true && encrypted === true;
  if (!restoreIsTrue) ready = false;
  return ready;
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "gate": {
      const isDict = boolFact(params, "status_is_dict");
      if (isDict === null) {
        return fail(
          "bad_facts",
          "dr readiness status_is_dict is missing",
        );
      }
      return isDict
        ? { action: "proceed" }
        : { action: "refuse_status" };
    }
    case "now":
    case "latest":
    case "timestamp":
    case "encrypted": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (phase === "now") {
        floatFact(params, "now");
        return { action: "proceed" };
      }
      if (phase === "timestamp") {
        floatFact(params, "timestamp");
        return { action: "proceed" };
      }
      if (phase === "latest") {
        const truthy = boolFact(params, "latest_truthy");
        if (truthy === null) {
          return fail(
            "bad_facts",
            "dr readiness latest_truthy is missing",
          );
        }
        return {
          action: truthy ? "probe_timestamp" : "no_backup",
        };
      }
      const encrypted = boolFact(params, "encrypted_truthy");
      if (encrypted === null) {
        return fail(
          "bad_facts",
          "dr readiness encrypted_truthy is missing",
        );
      }
      return { action: "proceed" };
    }
    case "age": {
      const now = floatFact(params, "now");
      const timestamp = floatFact(params, "timestamp");
      const limit = limitFact(params);
      // Python: max(0.0, (now - ts) / 3600.0); the
      // max collapses NaN and negatives to 0.0.
      const raw = (now - timestamp) / 3600.0;
      const age = raw > 0 ? raw : 0.0;
      const verdict = isStale(age, limit);
      if (verdict.action === "age") {
        verdict.age_bits = bitsOf(age);
      }
      return verdict;
    }
    case "local": {
      const facts = branchFacts(params);
      return {
        action: "local",
        local_ready: localReady(
          facts.branch,
          facts.stale,
          facts.encrypted,
          facts.restoreIsTrue,
        ),
      };
    }
    case "final": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const facts = branchFacts(params);
      const p1 = boolFact(params, "offsite_p1");
      const p2 = boolFact(params, "offsite_p2");
      const p3 = boolFact(params, "offsite_p3");
      const p4 = boolFact(params, "offsite_p4");
      if (p1 === null || p3 === null || p4 === null) {
        return fail(
          "bad_facts",
          "dr readiness offsite probes are missing",
        );
      }
      const ready = localReady(
        facts.branch,
        facts.stale,
        facts.encrypted,
        facts.restoreIsTrue,
      );
      if (ready && p2 === null) {
        return fail(
          "bad_facts",
          "dr readiness offsite ready probe is missing",
        );
      }
      const findings: Record<string, unknown>[] = [];
      if (facts.branch === "no_backup") {
        findings.push({
          kind: "no_local_backup",
          severity: "high",
          detail: "从未完成自动备份，先跑一次本地备份",
        });
      } else {
        if (facts.stale === true) {
          // Detail rendered locally (age + limit
          // text never cross IPC); null is the slot.
          findings.push({
            kind: "stale_backup",
            severity: "high",
            detail: null,
          });
        }
        if (facts.encrypted !== true) {
          findings.push({
            kind: "unencrypted_backup",
            severity: "high",
            detail: "最近备份未加密，不可作灾备副本",
          });
        }
      }
      if (!facts.restoreIsTrue) {
        findings.push({
          kind: "restore_drill_unverified",
          severity: "medium",
          detail: "恢复演练未验证（run_temp_restore_drill）",
        });
      }
      if (!p1) {
        findings.push({
          kind: "offsite_not_configured",
          severity: "medium",
          detail:
            "异地副本未配置：涉及花费/数据出境，" +
            "须 Hughes 批准目标后再接 restic 异地仓",
        });
      }
      return {
        action: "verdict",
        local_ready: ready,
        // Legacy ready probe (p2) ran only when
        // local_ready; configured/action are the
        // later probes p3/p4, used as probed.
        ready: ready && p2 === true,
        findings,
        offsite: {
          configured: p3,
          uploaded: false,
          action: p4 ? "none" : "hughes_approval_required",
          trigger:
            "Hughes 批准异地目标（花费+数据出境）后，" +
            "restic 异地仓 + age 加密 + 恢复演练为验收门",
        },
      };
    }
    default:
      return fail(
        "bad_facts",
        `unknown dr readiness phase: ${String(phase)}`,
      );
  }
}

export interface DrReadinessRequest {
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

export function dispatchDrReadiness(
  request: DrReadinessRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.dr_readiness_space_id);
  switch (request.method) {
    case "dr_readiness_judgement":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown dr readiness method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DrReadinessRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDrReadiness(request),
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
