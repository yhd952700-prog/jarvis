// Solution CLI judgement core: the deterministic
// verdicts behind the SolutionManager CLI surface
// (src/cli/solution_commands.py) -- template list
// category/search filtering, name.lower() ordering
// and offset/limit slice pagination, info/deploy/
// status/configure/metrics existence gates, deploy
// config truthiness selection, status uptime
// max(0.0, round(x, 2)) with Python semantics, and
// metrics key selection order. This core stores
// nothing and reads nothing -- Python keeps
// template names, descriptions, tags, config
// (including the api_key neighbour surface) and
// metrics values and passes typed facts only
// (truthiness / equality / containment / lookup
// probe outcomes, lowered-name lexicographic
// ranks, slice index probes, uptime numeric
// facts); original text and config never cross
// IPC and are refilled locally. Solution CLI is a
// cold path (one user-triggered
// `python -m src.cli solution ...` run over
// in-memory demo data, not the RBAC/approval/
// credential surface); a core outage fails closed
// and no solution verdict is fabricated.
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
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/cli/solution_commands.py SolutionManager):
// the rules are JARVIS's own judgement, moved here
// verbatim so solution CLI has ONE authority; the
// Python copy is deleted. Quirks preserved: a
// falsy-but-present template/deployment reads as
// not found, search short-circuits name then
// description then tags, sort keys are computed
// for every survivor before comparison, slice
// bounds follow Python clamping, deploy lands
// directly in deployed, metrics success/latency/
// cost stay null (key selection only).
// Narrowing registered: argparse registration /
// dispatch, demo seed data, SolutionTemplate /
// SolutionDeployment dataclasses and in-memory
// storage, uuid/timestamp generation, and the
// config.update data-plane mutation stay Python;
// only filter/sort/slice/gate/selection judgement
// moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: solution CLI judgement is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SolutionCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SolutionCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SolutionCliCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

// --- Python numeric semantics --------------------------------------
// Fact: {kind:"int"|"bool", value:"<decimal>"} |
// {kind:"float", value:"<python repr>"} | {kind:"bad"}.
type Num =
  | { kind: "int"; v: bigint }
  | { kind: "float"; v: number }
  | { kind: "bad"; v: 0 };

const BAD: Num = { kind: "bad", v: 0 };

function parseNum(fact: Obj): Num {
  const value = typeof fact.value === "string" ? fact.value : "";
  if (fact.kind === "int" || fact.kind === "bool") {
    try {
      return { kind: "int", v: BigInt(value) };
    } catch {
      return BAD;
    }
  }
  if (fact.kind === "float") {
    if (value === "inf") return { kind: "float", v: Infinity };
    if (value === "-inf") return { kind: "float", v: -Infinity };
    if (value === "nan") return { kind: "float", v: NaN };
    const parsed = Number(value);
    return Number.isNaN(parsed) && value !== "nan"
      ? BAD
      : { kind: "float", v: parsed };
  }
  return BAD;
}

// Python round(x, 2): round-half-even on the exact
// binary value; int unchanged; non-finite unchanged.
function pyRound2(num: Num): Num {
  if (num.kind !== "float") return num;
  const x = num.v;
  if (!Number.isFinite(x) || x === 0) return num;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const negative = (bits >> 63n) === 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exponent: number;
  if (expBits === 0) {
    mantissa = frac;
    exponent = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exponent = expBits - 1075;
  }
  const numerator = mantissa * 100n;
  let rounded: bigint;
  if (exponent >= 0) {
    rounded = numerator << BigInt(exponent);
  } else {
    const denominator = 1n << BigInt(-exponent);
    const quotient = numerator / denominator;
    const remainder = numerator % denominator;
    const twice = remainder * 2n;
    if (twice > denominator
        || (twice === denominator && quotient % 2n === 1n)) {
      rounded = quotient + 1n;
    } else {
      rounded = quotient;
    }
  }
  const digits = rounded.toString().padStart(3, "0");
  const text = `${negative ? "-" : ""}${digits.slice(0, -2)}.${digits.slice(-2)}`;
  return { kind: "float", v: Number(text) };
}

function encodeNum(num: Num): Record<string, unknown> {
  if (num.kind === "int") return { kind: "int", value: num.v.toString() };
  if (num.kind === "float") {
    let text: string;
    if (Number.isNaN(num.v)) text = "nan";
    else if (num.v === Infinity) text = "inf";
    else if (num.v === -Infinity) text = "-inf";
    else if (Object.is(num.v, -0)) text = "-0.0";
    else {
      text = String(num.v);
      if (!/[.e]/.test(text)) text += ".0";
    }
    return { kind: "float", value: text };
  }
  return { kind: "bad", value: "" };
}

// --- lowered-name ordering -----------------------------------------
// Fact: {name_kind:"str", name_rank} |
// {name_kind:"num", name_num:<num fact>} |
// {name_kind:"none"|"other"}. Python sorted() compares
// str with str and numbers with numbers; anything else
// raises TypeError when compared.
function compareNames(a: Obj, b: Obj): number | null {
  const ka = a.name_kind;
  const kb = b.name_kind;
  if (ka === "str" && kb === "str") {
    return intOr(a.name_rank, 0) - intOr(b.name_rank, 0);
  }
  if (ka === "num" && kb === "num") {
    const na = parseNum(asObj(a.name_num));
    const nb = parseNum(asObj(b.name_num));
    if (na.kind === "bad" || nb.kind === "bad") return null;
    if (na.kind === "int" && nb.kind === "int") {
      return na.v < nb.v ? -1 : na.v > nb.v ? 1 : 0;
    }
    const fa = na.kind === "float" ? na.v : Number(na.v);
    const fb = nb.kind === "float" ? nb.v : Number(nb.v);
    if (Number.isNaN(fa) || Number.isNaN(fb)) return 0;
    return fa < fb ? -1 : fa > fb ? 1 : 0;
  }
  return null;
}

// --- ops -------------------------------------------------------------

function listOp(params: Obj): Record<string, unknown> {
  const items = asList(params.items);
  let indices = items.map((_, i) => i);
  const categoryError = errOr(params.category_truthy_error);
  if (categoryError) return { error: categoryError };
  if (params.category_truthy === true) {
    const kept: number[] = [];
    for (const i of indices) {
      const probeError = errOr(items[i].category_error);
      if (probeError) return { error: probeError };
      if (items[i].category_eq === true) kept.push(i);
    }
    indices = kept;
  }
  const searchError = errOr(params.search_truthy_error);
  if (searchError) return { error: searchError };
  if (params.search_truthy === true) {
    const lowerError = errOr(params.search_lower_error);
    if (lowerError) return { error: lowerError };
    const kept: number[] = [];
    for (const i of indices) {
      // Python `or` chain: name, then description,
      // then any(tags); an error surfaces only when
      // every earlier probe was falsy.
      const probes = [
        ["name_contains_error", "name_contains"],
        ["desc_contains_error", "desc_contains"],
        ["tags_contains_error", "tags_contains"],
      ] as const;
      let matched = false;
      for (const [errorKey, valueKey] of probes) {
        const probeError = errOr(items[i][errorKey]);
        if (probeError) return { error: probeError };
        if (items[i][valueKey] === true) {
          matched = true;
          break;
        }
      }
      if (matched) kept.push(i);
    }
    indices = kept;
  }
  // sort(key=name.lower()): keys computed for every
  // survivor in order before any comparison.
  for (const i of indices) {
    const sortError = errOr(items[i].sort_error);
    if (sortError) return { error: sortError };
  }
  const sorted = [...indices];
  let compareError: string | null = null;
  sorted.sort((x, y) => {
    if (compareError) return 0;
    const cmp = compareNames(items[x], items[y]);
    if (cmp === null) {
      compareError = "TypeError";
      return 0;
    }
    return cmp;
  });
  if (compareError) return { error: compareError };
  const total = sorted.length;
  // solutions[offset: offset + limit]
  const addError = errOr(params.add_error);
  if (addError) return { error: addError };
  const offsetError = errOr(params.offset_index_error);
  if (offsetError) return { error: offsetError };
  const sumError = errOr(params.sum_index_error);
  if (sumError) return { error: sumError };
  let start: bigint;
  let stop: bigint;
  try {
    start = BigInt(String(params.offset_index));
    stop = BigInt(String(params.sum_index));
  } catch {
    return { error: "TypeError" };
  }
  const length = BigInt(total);
  const clamp = (value: bigint): number => {
    const adjusted = value < 0n ? value + length : value;
    if (adjusted < 0n) return 0;
    if (adjusted > length) return total;
    return Number(adjusted);
  };
  const from = clamp(start);
  const to = clamp(stop);
  return {
    error: null,
    total,
    indices: to > from ? sorted.slice(from, to) : [],
  };
}

function lookupGate(
  params: Obj,
  notFound: string,
): string | null {
  const lookupError = errOr(params.lookup_error);
  if (lookupError) return lookupError;
  const truthyError = errOr(params.truthy_error);
  if (truthyError) return truthyError;
  if (params.present !== true || params.truthy !== true) {
    return notFound;
  }
  return null;
}

function infoOp(params: Obj): Record<string, unknown> {
  const error = lookupGate(params, "solution_not_found");
  return { error };
}

function deployOp(params: Obj): Record<string, unknown> {
  const containsError = errOr(params.contains_error);
  if (containsError) return { error: containsError };
  if (params.contains !== true) {
    return { error: "solution_not_found" };
  }
  const configError = errOr(params.config_truthy_error);
  if (configError) return { error: configError };
  return {
    error: null,
    use_config: params.config_truthy === true,
    status: "deployed",
  };
}

function statusOp(params: Obj): Record<string, unknown> {
  const error = lookupGate(params, "deployment_not_found");
  if (error) return { error };
  // Return-dict field access order precedes uptime.
  for (const field of asList(params.field_errors)) {
    const fieldError = errOr(field.error);
    if (fieldError) return { error: fieldError };
  }
  const uptimeError = errOr(params.uptime_error);
  if (uptimeError) return { error: uptimeError };
  if (params.uptime_kind !== "delta") {
    return { error: null, uptime_seconds: null };
  }
  const delta = parseNum(asObj(params.uptime_delta));
  if (delta.kind === "bad") return { error: "TypeError" };
  // max(0.0, round(delta, 2)): Python max keeps the
  // first argument unless the second is greater; a
  // NaN delta therefore yields 0.0.
  const rounded = pyRound2(delta);
  const value = rounded.kind === "float"
    ? rounded.v
    : Number((rounded as { v: bigint }).v);
  const uptime = value > 0 ? value : 0;
  return {
    error: null,
    uptime_seconds: encodeNum({ kind: "float", v: uptime }),
  };
}

function configureOp(params: Obj): Record<string, unknown> {
  const error = lookupGate(params, "deployment_not_found");
  if (error) return { error };
  return { error: null, status: "updating" };
}

function metricsOp(params: Obj): Record<string, unknown> {
  const error = lookupGate(params, "deployment_not_found");
  if (error) return { error };
  const solutionError = errOr(params.solution_id_error);
  if (solutionError) return { error: solutionError };
  const tasksError = errOr(params.tasks_error);
  if (tasksError) return { error: tasksError };
  const satisfactionError = errOr(params.satisfaction_error);
  if (satisfactionError) return { error: satisfactionError };
  return { error: null };
}

// --- dispatch -------------------------------------------------------

export interface SolutionCliRequest {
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

export function dispatchSolutionCli(
  request: SolutionCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.solution_cli_space_id);
  switch (request.method) {
    case "list":
      return listOp(params);
    case "info":
      return infoOp(params);
    case "deploy":
      return deployOp(params);
    case "status":
      return statusOp(params);
    case "configure":
      return configureOp(params);
    case "metrics":
      return metricsOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown solution cli method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SolutionCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSolutionCli(request),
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
