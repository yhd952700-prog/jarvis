// Inter-annotator agreement judgement core: Cohen's kappa,
// Fleiss' kappa, Krippendorff's alpha (interval form) and
// majority-vote consensus. Deterministic judgement only: this
// core reads no files and stores nothing -- Python keeps the
// annotation data as single truth and applies the scores.
// Annotation labels never cross IPC: Python identity-encodes
// them to integer codes first (first-appearance order, so the
// majority-vote tie contract -- earliest label wins -- is the
// smallest code), so only codes and numeric ratings cross IPC;
// no label text, no user content and no credential crosses IPC.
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
// the deleted Python judgement in src/evaluation/human_eval.py):
// - The formulas and zero contracts are JARVIS's own judgement,
//   moved here verbatim so agreement metrics have ONE authority;
//   the Python copies are deleted. Branch order is preserved
//   exactly, including the quirks: Cohen length mismatch or
//   empty input scores 0, chance agreement 1 scores 1, Fleiss
//   rows of at most one rating score P_i 1 and the expected-
//   agreement denominator uses items x first-row width even for
//   ragged rows, Krippendorff ignores the level_of_measurement
//   name (interval squared-difference form for every level, as
//   before), needs at least two items with two ratings, and
//   zero expected disagreement scores 1; majority vote on empty
//   input is code -1 with confidence 0 (Python maps it back to
//   None). Category sums run in encoded-code order where the
//   deleted Python summed in set / str-sorted order (float-order
//   difference only, differential parity within 1e-12).
// - Inputs outside the judged domain fail closed here instead
//   of raising incidental Python TypeErrors: non-integer codes
//   and non-finite or non-numeric Krippendorff ratings are
//   refused (the deleted Python propagated NaN / raised on
//   subtraction). Unhashable labels are refused by Python fact
//   extraction with the same TypeError the deleted Counter
//   operations raised.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space
//   must match the params Space (enforced in server.ts), and a
//   payload claiming a Space must claim the envelope Space.
//   Agreement callers are global judgements with no Space of
//   their own, so calls travel under the global_legacy bucket,
//   which grants nothing. Sidecar unavailable fails closed in
//   Python: the agreement call raises -- no score is fabricated
//   locally and no Python fallback decision path runs when the
//   core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class AgreementMetricsCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "AgreementMetricsCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new AgreementMetricsCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function codeList(value: unknown, name: string): number[] {
  if (!Array.isArray(value)) {
    return fail("agreement_invalid", `${name} must be a list of codes`);
  }
  for (const item of value) {
    if (
      typeof item !== "number" ||
      !Number.isInteger(item) ||
      item < 0 ||
      item > Number.MAX_SAFE_INTEGER
    ) {
      return fail("agreement_invalid", `${name} must be a list of codes`);
    }
  }
  return value as number[];
}

function codeMatrix(params: Obj, name: string): number[][] {
  const value = params[name];
  if (!Array.isArray(value)) {
    return fail("agreement_invalid", `${name} must be a matrix of codes`);
  }
  return value.map((row) => codeList(row, name));
}

function ratingMatrix(params: Obj, name: string): (number | null)[][] {
  const value = params[name];
  if (!Array.isArray(value)) {
    return fail("agreement_invalid", `${name} must be a matrix of ratings`);
  }
  return value.map((row) => {
    if (!Array.isArray(row)) {
      return fail("agreement_invalid", `${name} must be a matrix of ratings`);
    }
    for (const item of row) {
      if (
        item !== null &&
        (typeof item !== "number" || !Number.isFinite(item))
      ) {
        return fail(
          "agreement_invalid",
          `${name} ratings must be finite numbers or null`,
        );
      }
    }
    return row as (number | null)[];
  });
}

function countsOf(codes: number[]): Map<number, number> {
  const counts = new Map<number, number>();
  for (const code of codes) {
    counts.set(code, (counts.get(code) ?? 0) + 1);
  }
  return counts;
}

function cohensKappa(params: Obj): Record<string, unknown> {
  const a = codeList(params.annotations_a, "annotations_a");
  const b = codeList(params.annotations_b, "annotations_b");
  if (a.length !== b.length || a.length === 0) {
    return { value: 0 };
  }
  const n = a.length;
  let agreements = 0;
  for (let i = 0; i < n; i += 1) {
    if (a[i] === b[i]) agreements += 1;
  }
  const po = agreements / n;
  const categoriesA = countsOf(a);
  const categoriesB = countsOf(b);
  const allCategories = [
    ...new Set([...categoriesA.keys(), ...categoriesB.keys()]),
  ].sort((x, y) => x - y);
  let pe = 0;
  for (const cat of allCategories) {
    const pa = (categoriesA.get(cat) ?? 0) / n;
    const pb = (categoriesB.get(cat) ?? 0) / n;
    pe += pa * pb;
  }
  if (pe === 1) {
    return { value: 1 };
  }
  return { value: 1 - pe !== 0 ? (po - pe) / (1 - pe) : 0 };
}

function fleissKappa(params: Obj): Record<string, unknown> {
  const matrix = codeMatrix(params, "annotations_matrix");
  if (matrix.length === 0 || matrix[0].length === 0) {
    return { value: 0 };
  }
  const nItems = matrix.length;
  const nAnnotators = matrix[0].length;
  const allCategories = [
    ...new Set(matrix.flatMap((row) => row)),
  ].sort((x, y) => x - y);
  const counts = matrix.map((row) => {
    const rowCounts = countsOf(row);
    return allCategories.map((cat) => rowCounts.get(cat) ?? 0);
  });
  const pIList: number[] = [];
  for (const itemCounts of counts) {
    const total = itemCounts.reduce((sum, c) => sum + c, 0);
    if (total <= 1) {
      pIList.push(1);
      continue;
    }
    const sumSq = itemCounts.reduce((sum, c) => sum + c * c, 0);
    pIList.push((sumSq - total) / (total * (total - 1)));
  }
  const pBar = pIList.reduce((sum, p) => sum + p, 0) / nItems;
  const nTotal = nItems * nAnnotators;
  let pE = 0;
  for (let j = 0; j < allCategories.length; j += 1) {
    let colSum = 0;
    for (let i = 0; i < nItems; i += 1) {
      colSum += counts[i][j];
    }
    const pJ = colSum / nTotal;
    pE += pJ * pJ;
  }
  if (pE === 1) {
    return { value: 1 };
  }
  return { value: 1 - pE !== 0 ? (pBar - pE) / (1 - pE) : 0 };
}

function krippendorffsAlpha(params: Obj): Record<string, unknown> {
  const data = ratingMatrix(params, "data");
  if (data.length === 0 || data[0].length === 0) {
    return { value: 0 };
  }
  const validItems = data
    .map((row) => row.filter((v): v is number => v !== null))
    .filter((row) => row.length >= 2);
  if (validItems.length < 2) {
    return { value: 0 };
  }
  // agreement-check-a: alpha is scale-invariant; scale by the
  // largest magnitude first so finite huge ratings (1e308)
  // judge true instead of overflowing to NaN/null.
  const scale = Math.max(
    ...validItems.flatMap((row) => row.map((v) => Math.abs(v))),
  );
  const scaled =
    scale > 0
      ? validItems.map((row) => row.map((v) => v / scale))
      : validItems;
  let dO = 0;
  let totalPairs = 0;
  for (const itemValues of scaled) {
    const k = itemValues.length;
    for (let i = 0; i < k; i += 1) {
      for (let j = i + 1; j < k; j += 1) {
        const diff = itemValues[i] - itemValues[j];
        dO += diff * diff;
        totalPairs += 1;
      }
    }
  }
  if (totalPairs === 0) {
    return { value: 0 };
  }
  dO /= totalPairs;
  const allValues = scaled.flatMap((item) => item);
  if (allValues.length < 2) {
    return { value: 0 };
  }
  const meanVal =
    allValues.reduce((sum, v) => sum + v, 0) / allValues.length;
  const dE =
    allValues.reduce((sum, v) => sum + (v - meanVal) ** 2, 0) /
    allValues.length;
  if (dE === 0) {
    return { value: 1 };
  }
  return { value: 1 - dO / dE };
}

function majorityVote(params: Obj): Record<string, unknown> {
  const codes = codeList(params.annotations, "annotations");
  if (codes.length === 0) {
    return { code: -1, confidence: 0 };
  }
  const counts = countsOf(codes);
  let bestCode = -1;
  let bestCount = 0;
  // Codes are first-appearance order, so scanning ascending and
  // keeping strictly-greater counts reproduces the deleted
  // Counter.most_common tie contract (earliest label wins).
  for (const code of [...counts.keys()].sort((x, y) => x - y)) {
    const count = counts.get(code) ?? 0;
    if (count > bestCount) {
      bestCode = code;
      bestCount = count;
    }
  }
  return { code: bestCode, confidence: bestCount / codes.length };
}

export interface AgreementMetricsRequest {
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

// agreement-check-a: shadow spellings of the space claim or
// the data keys (wrapped / leet / suffixed) and ownership keys
// (tenant_id, org_id, ...) were silently ignored, so a payload
// claiming another Space or carrying a second dataset judged
// as if neither existed. Refuse them; the exact space keys
// still go through guardSpace and unrelated keys pass.
const KNOWN_KEYS = [
  "space_id",
  "agreement_space_id",
  "annotations_a",
  "annotations_b",
  "annotations_matrix",
  "annotations",
  "data",
];

function foldKey(key: string): string {
  const leet: Record<string, string> = {
    "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t",
  };
  return key
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[【】《》「」『』〈〉〔〕〖〗[\](){}@#]/g, "")
    .replace(/[_.\-/:\s]/g, "")
    .replace(/[013457]/g, (ch) => leet[ch]);
}

function guardShadowKeys(params: Obj): void {
  const foldedKnown = new Map(KNOWN_KEYS.map((k) => [foldKey(k), k]));
  for (const key of Object.keys(params)) {
    const folded = foldKey(key);
    const known = foldedKnown.get(folded);
    if (known !== undefined && key !== known) {
      fail(
        "agreement_invalid",
        `shadow spelling of ${known} is not accepted`,
      );
    }
    if (
      known === undefined &&
      /^(tenant|org|workspace|company|account|owner)(id|identifier|name|scope|context)?$/.test(
        folded,
      )
    ) {
      fail(
        "space_mismatch",
        "payload space does not match the signed envelope space",
      );
    }
  }
}

export function dispatchAgreementMetrics(
  request: AgreementMetricsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.agreement_space_id);
  guardShadowKeys(params);
  switch (request.method) {
    case "cohens_kappa":
      return cohensKappa(params);
    case "fleiss_kappa":
      return fleissKappa(params);
    case "krippendorffs_alpha":
      return krippendorffsAlpha(params);
    case "majority_vote":
      return majorityVote(params);
    default:
      return fail(
        "unknown_method",
        `unknown agreement metrics method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AgreementMetricsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAgreementMetrics(request),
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
