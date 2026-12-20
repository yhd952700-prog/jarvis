// Success-rate judgement core: given success/trial counts and a
// baseline rate, judge the Beta(1,1)-posterior mean, the 95%
// credible interval and P(true rate > baseline) on a fixed
// deterministic grid (no random sampling, same input same
// output), then classify improved / regressed / inconclusive /
// insufficient. Fewer than MIN_TRIALS trials is always
// insufficient -- small-sample noise is never dressed up as an
// improvement. Deterministic judgement only: this core reads no
// files and stores nothing -- Python keeps the count sources
// (evolution benchmarks, skill approval counts, team task
// projections, routing-quality ledger) as single truth and
// applies the verdict. Only the two counts and the baseline
// number cross IPC; no user content and no credential crosses
// IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/common/rate_judgement.py):
// - The validation rules, thresholds (MIN_TRIALS, single-sided
//   95% / 5% probability cuts), grid size and exact refusal
//   texts are JARVIS's own judgement, moved here verbatim so
//   success-rate judgement has ONE authority; the Python copy
//   (numpy grid integration) is deleted. The grid arithmetic
//   mirrors the deleted numpy computation operation for
//   operation (log-domain density, endpoint rule, exp of
//   max-shifted log density, sequential cumsum, searchsorted
//   quantiles, linear interpolation at the baseline) so results
//   agree to float rounding (differential parity vs the deleted
//   Python, verdicts exact).
// - Python value semantics are kept for JSON-crossing values:
//   fact extraction in Python sends typed facts (int / bigint
//   text / number / nonfinite / bool / other type name) so the
//   exact Python type names in refusal texts and the huge-int
//   float-overflow refusal survive the IPC boundary without
//   sending any content.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space
//   must match the params Space (enforced in server.ts), and a
//   payload claiming a Space must claim the envelope Space.
//   Rate callers are global judgements with no Space of their
//   own, so calls travel under the global_legacy bucket, which
//   grants nothing. Sidecar unavailable fails closed in Python:
//   the judgement call raises -- no verdict is fabricated
//   locally and no Python fallback decision path runs when the
//   core is down (the routing-quality light_allowed wrapper
//   keeps its pre-existing fail-open-to-allowed chat contract,
//   which never fabricates a verdict).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

// Fewer trials than this is always insufficient.
const MIN_TRIALS = 10;
// P(rate > baseline) at or above this judges improved.
const IMPROVED_PROB = 0.95;
// P(rate > baseline) at or below this judges regressed.
const REGRESSED_PROB = 0.05;
const GRID = 20001;

export class RateJudgementCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "RateJudgementCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new RateJudgementCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface CountFact {
  // Exact integer value for ordering checks.
  exact: bigint;
  // Float value the deleted Python computed with (float(count)).
  asFloat: number;
}

// One typed count fact -> exact + float value, with the deleted
// Python refusal texts. Type is judged before sign, successes
// before trials, as before.
function judgeCount(fact: Obj, name: string): CountFact {
  let exact: bigint;
  let asFloat: number;
  switch (fact.t) {
    case "int": {
      const value = fact.v;
      if (typeof value !== "number" || !Number.isInteger(value)) {
        return fail("rate_invalid", `${name} must be int, got float`);
      }
      exact = BigInt(value);
      asFloat = value;
      break;
    }
    case "bigint": {
      try {
        exact = BigInt(String(fact.text));
      } catch {
        return fail("rate_invalid", `${name} must be int, got int`);
      }
      asFloat = Number(fact.text);
      break;
    }
    case "bool":
      return fail("rate_invalid", `${name} must be int, got bool`);
    case "number":
    case "nonfinite":
      return fail("rate_invalid", `${name} must be int, got float`);
    default:
      return fail(
        "rate_invalid",
        `${name} must be int, got ${String(fact.type ?? "object")}`,
      );
  }
  if (exact < 0n) {
    return fail("rate_invalid", `${name} must be >= 0`);
  }
  return { exact, asFloat };
}

// Baseline fact -> float in [0, 1], deleted Python order: type,
// float conversion (huge int overflows), finite/range.
function judgeBaseline(fact: Obj): number {
  let base: number;
  switch (fact.t) {
    case "int": {
      const value = fact.v;
      if (typeof value !== "number" || !Number.isFinite(value)) {
        return fail("rate_invalid", "baseline must be a number");
      }
      base = value;
      break;
    }
    case "bigint": {
      base = Number(fact.text);
      if (!Number.isFinite(base)) {
        return fail("rate_overflow", "int too large to convert to float");
      }
      break;
    }
    case "number": {
      const value = fact.v;
      if (typeof value !== "number" || !Number.isFinite(value)) {
        return fail("rate_invalid", "baseline must be within [0, 1]");
      }
      base = value;
      break;
    }
    case "nonfinite":
      return fail("rate_invalid", "baseline must be within [0, 1]");
    default:
      return fail("rate_invalid", "baseline must be a number");
  }
  if (!(base >= 0 && base <= 1)) {
    return fail("rate_invalid", "baseline must be within [0, 1]");
  }
  return base;
}

function judgeRate(params: Obj): Record<string, unknown> {
  const successes = judgeCount(asObj(params.successes), "successes");
  const trials = judgeCount(asObj(params.trials), "trials");
  if (successes.exact > trials.exact) {
    return fail("rate_invalid", "successes must be <= trials");
  }
  const base = judgeBaseline(asObj(params.baseline));

  // Beta(1+s, 1+n-s) posterior density, grid integration in the
  // log domain. The deleted Python formed a = 1.0 + s and
  // b = 1.0 + (n - s) as floats; a huge count overflowed there.
  const sFloat = successes.asFloat;
  const failuresFloat = Number(trials.exact - successes.exact);
  if (!Number.isFinite(sFloat) || !Number.isFinite(failuresFloat)) {
    return fail("rate_overflow", "int too large to convert to float");
  }
  const a = 1.0 + sFloat;
  const b = 1.0 + failuresFloat;

  const step = 1.0 / (GRID - 1);
  const x = new Float64Array(GRID);
  const logPdf = new Float64Array(GRID);
  let maxLogPdf = -Infinity;
  for (let i = 0; i < GRID; i++) {
    const xi = i === GRID - 1 ? 1.0 : i * step;
    x[i] = xi;
    // Endpoints are patched below, as in the deleted Python
    // (log(0) terms there were suppressed and overwritten).
    let value: number;
    if (i === 0 || i === GRID - 1) {
      value = 0;
    } else {
      value = (a - 1.0) * Math.log(xi) + (b - 1.0) * Math.log1p(-xi);
    }
    logPdf[i] = value;
    if (i > 0 && i < GRID - 1 && value > maxLogPdf) {
      maxLogPdf = value;
    }
  }
  logPdf[0] = a > 1.0 ? logPdf[1] : 0.0;
  logPdf[GRID - 1] = b > 1.0 ? logPdf[GRID - 2] : 0.0;
  if (logPdf[0] > maxLogPdf) maxLogPdf = logPdf[0];
  if (logPdf[GRID - 1] > maxLogPdf) maxLogPdf = logPdf[GRID - 1];

  const cdf = new Float64Array(GRID);
  let running = 0;
  for (let i = 0; i < GRID; i++) {
    running += Math.exp(logPdf[i] - maxLogPdf);
    cdf[i] = running;
  }
  const total = cdf[GRID - 1];
  for (let i = 0; i < GRID; i++) {
    cdf[i] /= total;
  }

  const quantile = (q: number): number => {
    // searchsorted(cdf, q, side="left"): first index cdf >= q.
    let lo = 0;
    let hi = GRID;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (cdf[mid] < q) {
        lo = mid + 1;
      } else {
        hi = mid;
      }
    }
    return x[Math.min(lo, GRID - 1)];
  };

  // np.interp(base, x, cdf): clamped linear interpolation.
  let cdfAtBase: number;
  if (base <= x[0]) {
    cdfAtBase = cdf[0];
  } else if (base >= x[GRID - 1]) {
    cdfAtBase = cdf[GRID - 1];
  } else {
    let lo = 0;
    let hi = GRID - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (x[mid] <= base) {
        lo = mid;
      } else {
        hi = mid;
      }
    }
    const span = x[hi] - x[lo];
    const weight = span === 0 ? 0 : (base - x[lo]) / span;
    cdfAtBase = cdf[lo] + weight * (cdf[hi] - cdf[lo]);
  }
  const probAbove = 1.0 - cdfAtBase;

  let verdict: string;
  if (trials.exact < BigInt(MIN_TRIALS)) {
    verdict = "insufficient";
  } else if (probAbove >= IMPROVED_PROB) {
    verdict = "improved";
  } else if (probAbove <= REGRESSED_PROB) {
    verdict = "regressed";
  } else {
    verdict = "inconclusive";
  }

  return {
    successes: sFloat,
    trials: trials.asFloat,
    baseline: base,
    rate: trials.exact === 0n ? null : sFloat / trials.asFloat,
    posterior_mean: a / (a + b),
    ci_low: quantile(0.025),
    ci_high: quantile(0.975),
    prob_above_baseline: probAbove,
    verdict,
  };
}

export interface RateJudgementRequest {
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

export function dispatchRateJudgement(
  request: RateJudgementRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.rate_space_id);
  switch (request.method) {
    case "judge":
      return judgeRate(params);
    default:
      return fail(
        "unknown_method",
        `unknown rate judgement method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RateJudgementRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRateJudgement(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
