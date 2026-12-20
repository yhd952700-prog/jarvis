// Numeric evaluation-metrics judgement core: pass@k, accuracy,
// precision/recall/F1 (binary/macro/micro/weighted), AUC-ROC and
// the retrievaluation metrics recall@k, precision@k, MRR and NDCG@k.
// Deterministic judgement only: this core reads no files and
// stores nothing -- Python keeps the evaluation data (label and
// item sources) as single truth and applies the scores. Labels
// and retrieved items never cross IPC: Python identity-encodes
// them to integer codes first, so only codes, counts, scores and
// the averaging enum cross IPC; no user content, no label text
// and no credential crosses IPC. Text metrics (BLEU/ROUGE/
// toxicity and friends) stay in Python -- their inputs are user
// text and never enter this core.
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
// the deleted Python judgement in src/evaluation/metrics.py):
// - The formulas and zero contracts are JARVIS's own judgement,
//   moved here verbatim so numeric evaluation metrics have ONE
//   authority; the Python copies are deleted. Branch order is
//   preserved exactly, including the quirks: length mismatch or
//   empty input scores 0, single-class AUC scores 0.5, an
//   unknown averaging name falls into the weighted branch,
//   negative k follows Python slice semantics (and the
//   precision@k denominator min(k, len) can go negative), tied
//   AUC scores keep input order (stable sort), and macro/
//   weighted class sums run in encoded-code order where the
//   deleted Python summed in set order (float-order difference
//   only, differential parity within 1e-12).
// - Inputs outside the judged domain fail closed here instead
//   of raising incidental Python TypeErrors: non-numeric
//   counts/scores and non-finite AUC/NDCG scores are refused
//   (the deleted Python sorted NaN scores in an
//   algorithm-dependent order). Unhashable labels/items are
//   refused by Python fact extraction with the same TypeError
//   the deleted set/dict operations raised.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space
//   must match the params Space (enforced in server.ts), and a
//   payload claiming a Space must claim the envelope Space.
//   Evaluation callers are global judgements with no Space of
//   their own, so calls travel under the global_legacy bucket,
//   which grants nothing. Sidecar unavailable fails closed in
//   Python: the metrics call raises -- no score is fabricated
//   locally and no Python fallback decision path runs when the
//   core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class EvaluationMetricsCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "EvaluationMetricsCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new EvaluationMetricsCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function numFact(params: Obj, name: string): number {
  const value = params[name];
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail("metrics_invalid", `${name} must be a finite number`);
  }
  return value;
}

function intFact(params: Obj, name: string): number {
  const value = numFact(params, name);
  if (!Number.isInteger(value)) {
    return fail("metrics_invalid", `${name} must be an integer`);
  }
  return value;
}

function codeList(params: Obj, name: string): number[] {
  const value = params[name];
  if (!Array.isArray(value)) {
    return fail("metrics_invalid", `${name} must be a list of codes`);
  }
  for (const item of value) {
    if (typeof item !== "number" || !Number.isInteger(item) || item < 0) {
      return fail("metrics_invalid", `${name} must be a list of codes`);
    }
  }
  return value as number[];
}

function scoreList(params: Obj, name: string): number[] {
  const value = params[name];
  if (!Array.isArray(value)) {
    return fail("metrics_invalid", `${name} must be a list of scores`);
  }
  for (const item of value) {
    if (typeof item !== "number" || !Number.isFinite(item)) {
      return fail("metrics_invalid", `${name} must be finite numbers`);
    }
  }
  return value as number[];
}

// Unhashable label/item facts: Python sends the type name /
// indices only (never content); the core refuses with the
// TypeError the deleted set/dict operations raised, at the
// same point in branch order (zero contracts first).
function unhashableName(params: Obj, name: string): string {
  const value = params[name];
  return typeof value === "string" ? value : "";
}

function failUnhashable(typeName: string): never {
  return fail("metrics_type_error", `unhashable type: '${typeName}'`);
}

function retrievedUnhashable(params: Obj): Map<number, string> {
  const value = params.retrieved_unhashable;
  const indices = new Map<number, string>();
  if (Array.isArray(value)) {
    for (const item of value) {
      if (
        Array.isArray(item) &&
        typeof item[0] === "number" &&
        Number.isInteger(item[0]) &&
        typeof item[1] === "string"
      ) {
        indices.set(item[0], item[1]);
      }
    }
  }
  return indices;
}

// Python slice [:k] semantics, negative k included.
function topK<T>(items: T[], k: number): T[] {
  if (k >= 0) return items.slice(0, k);
  return items.slice(0, Math.max(0, items.length + k));
}

function passAtK(params: Obj): Record<string, unknown> {
  const numSamples = numFact(params, "num_samples");
  const numCorrect = numFact(params, "num_correct");
  const k = intFact(params, "k");
  if (numCorrect === 0) return { value: 0 };
  if (numCorrect >= numSamples) return { value: 1 };
  if (k >= numSamples) return { value: numCorrect > 0 ? 1 : 0 };
  // Unbiased estimator 1 - C(n-c, k) / C(n, k), product form.
  let product = 1.0;
  for (let i = 0; i < k; i++) {
    product *= (numSamples - numCorrect - i) / (numSamples - i);
  }
  return { value: 1.0 - product };
}

function accuracyOf(yTrue: number[], yPred: number[]): number {
  if (yTrue.length !== yPred.length || yTrue.length === 0) return 0;
  let correct = 0;
  for (let i = 0; i < yTrue.length; i++) {
    if (yTrue[i] === yPred[i]) correct += 1;
  }
  return correct / yTrue.length;
}

function binaryPrf(
  yTrue: number[],
  yPred: number[],
  positive: number,
): { precision: number; recall: number; f1: number } {
  let tp = 0;
  let fp = 0;
  let fn = 0;
  for (let i = 0; i < yTrue.length; i++) {
    if (yTrue[i] === positive && yPred[i] === positive) tp += 1;
    else if (yTrue[i] !== positive && yPred[i] === positive) fp += 1;
    else if (yTrue[i] === positive && yPred[i] !== positive) fn += 1;
  }
  const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
  const recall = tp + fn > 0 ? tp / (tp + fn) : 0;
  const f1 =
    precision + recall > 0
      ? (2 * precision * recall) / (precision + recall)
      : 0;
  return { precision, recall, f1 };
}

function precisionRecallF1(params: Obj): Record<string, unknown> {
  const yTrue = codeList(params, "y_true");
  const yPred = codeList(params, "y_pred");
  const positive = intFact(params, "positive_label");
  const average = typeof params.average === "string" ? params.average : "";
  if (yTrue.length !== yPred.length || yTrue.length === 0) {
    return { precision: 0, recall: 0, f1: 0 };
  }
  if (average === "binary") {
    return binaryPrf(yTrue, yPred, positive);
  }
  if (average === "macro") {
    const badTrue = unhashableName(params, "y_true_unhashable");
    if (badTrue) failUnhashable(badTrue);
    const badPred = unhashableName(params, "y_pred_unhashable");
    if (badPred) failUnhashable(badPred);
    const classes = [...new Set([...yTrue, ...yPred])];
    let precision = 0;
    let recall = 0;
    let f1 = 0;
    for (const cls of classes) {
      const result = binaryPrf(yTrue, yPred, cls);
      precision += result.precision;
      recall += result.recall;
      f1 += result.f1;
    }
    const n = classes.length;
    return {
      precision: n ? precision / n : 0,
      recall: n ? recall / n : 0,
      f1: n ? f1 / n : 0,
    };
  }
  if (average === "micro") {
    const acc = accuracyOf(yTrue, yPred);
    return { precision: acc, recall: acc, f1: acc };
  }
  // Weighted -- also the fall-through for unknown averaging
  // names, exactly as the deleted Python else-branch. Only
  // y_true went through a set there; y_pred unhashable labels
  // were compared, not hashed.
  const badTrue = unhashableName(params, "y_true_unhashable");
  if (badTrue) failUnhashable(badTrue);
  const classes = [...new Set(yTrue)];
  const total = yTrue.length;
  let weightedP = 0;
  let weightedR = 0;
  let weightedF = 0;
  for (const cls of classes) {
    const result = binaryPrf(yTrue, yPred, cls);
    const count = yTrue.filter((y) => y === cls).length;
    const weight = total > 0 ? count / total : 0;
    weightedP += result.precision * weight;
    weightedR += result.recall * weight;
    weightedF += result.f1 * weight;
  }
  return { precision: weightedP, recall: weightedR, f1: weightedF };
}

function aucRoc(params: Obj): Record<string, unknown> {
  const yTrue = codeList(params, "y_true");
  const yScores = scoreList(params, "y_scores");
  const positive = intFact(params, "positive_label");
  if (yTrue.length !== yScores.length || yTrue.length === 0) {
    return { value: 0 };
  }
  // Sort by score descending; stable, ties keep input order.
  const pairs = yScores.map((score, i) => ({ score, label: yTrue[i] }));
  pairs.sort((a, b) => b.score - a.score);
  const positives = yTrue.filter((y) => y === positive).length;
  const negatives = yTrue.length - positives;
  if (positives === 0 || negatives === 0) return { value: 0.5 };
  let tp = 0;
  let fp = 0;
  let prevTpr = 0;
  let prevFpr = 0;
  let auc = 0;
  for (const pair of pairs) {
    if (pair.label === positive) tp += 1;
    else fp += 1;
    const tpr = tp / positives;
    const fpr = fp / negatives;
    auc += ((fpr - prevFpr) * (tpr + prevTpr)) / 2;
    prevTpr = tpr;
    prevFpr = fpr;
  }
  return { value: auc };
}

function recallAtK(params: Obj): Record<string, unknown> {
  const relevant = codeList(params, "relevant");
  const retrieved = codeList(params, "retrieved");
  const k = intFact(params, "k");
  if (relevant.length === 0) return { value: 0 };
  const top = topK(retrieved, k);
  for (const [index, typeName] of retrievedUnhashable(params)) {
    if (index < top.length) failUnhashable(typeName);
  }
  const relevantSet = new Set(relevant);
  const hits = new Set(top.filter((item) => relevantSet.has(item)));
  return { value: hits.size / relevantSet.size };
}

function precisionAtK(params: Obj): Record<string, unknown> {
  const relevant = codeList(params, "relevant");
  const retrieved = codeList(params, "retrieved");
  const k = intFact(params, "k");
  if (k === 0) return { value: 0 };
  const top = topK(retrieved, k);
  for (const [index, typeName] of retrievedUnhashable(params)) {
    if (index < top.length) failUnhashable(typeName);
  }
  const relevantSet = new Set(relevant);
  const hits = new Set(top.filter((item) => relevantSet.has(item)));
  return {
    value: retrieved.length ? hits.size / Math.min(k, retrieved.length) : 0,
  };
}

function mrr(params: Obj): Record<string, unknown> {
  const relevant = new Set(codeList(params, "relevant"));
  const retrieved = codeList(params, "retrieved");
  const unhashable = retrievedUnhashable(params);
  for (let i = 0; i < retrieved.length; i++) {
    const bad = unhashable.get(i);
    if (bad) failUnhashable(bad);
    if (relevant.has(retrieved[i])) return { value: 1.0 / (i + 1) };
  }
  return { value: 0 };
}

function ndcgAtK(params: Obj): Record<string, unknown> {
  const raw = params.relevant_scores;
  if (!Array.isArray(raw)) {
    return fail("metrics_invalid", "relevant_scores must be code/score pairs");
  }
  const entries: Array<{ code: number; score: number }> = [];
  for (const pair of raw) {
    if (
      !Array.isArray(pair) ||
      pair.length !== 2 ||
      typeof pair[0] !== "number" ||
      !Number.isInteger(pair[0]) ||
      typeof pair[1] !== "number" ||
      !Number.isFinite(pair[1])
    ) {
      return fail("metrics_invalid", "relevant_scores must be code/score pairs");
    }
    entries.push({ code: pair[0], score: pair[1] });
  }
  const retrieved = codeList(params, "retrieved");
  const k = intFact(params, "k");
  const scores = new Map(entries.map((e) => [e.code, e.score]));
  const dcg = (items: number[]): number => {
    let total = 0;
    const top = topK(items, k);
    for (let i = 0; i < top.length; i++) {
      total += (scores.get(top[i]) ?? 0) / Math.log2(i + 2);
    }
    return total;
  };
  const topLength = topK(retrieved, k).length;
  for (const [index, typeName] of retrievedUnhashable(params)) {
    if (index < topLength) failUnhashable(typeName);
  }
  const actualDcg = dcg(retrieved);
  // Ideal DCG: relevant items by score descending, stable over
  // the Python dict insertion order the entries arrived in.
  const idealItems = [...entries]
    .sort((a, b) => b.score - a.score)
    .map((e) => e.code);
  const idealDcg = dcg(idealItems);
  if (idealDcg === 0) return { value: 0 };
  return { value: actualDcg / idealDcg };
}

export interface EvaluationMetricsRequest {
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

export function dispatchEvaluationMetrics(
  request: EvaluationMetricsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.metrics_space_id);
  switch (request.method) {
    case "pass_at_k":
      return passAtK(params);
    case "accuracy":
      return {
        value: accuracyOf(codeList(params, "y_true"), codeList(params, "y_pred")),
      };
    case "precision_recall_f1":
      return precisionRecallF1(params);
    case "auc_roc":
      return aucRoc(params);
    case "recall_at_k":
      return recallAtK(params);
    case "precision_at_k":
      return precisionAtK(params);
    case "mrr":
      return mrr(params);
    case "ndcg_at_k":
      return ndcgAtK(params);
    default:
      return fail(
        "unknown_method",
        `unknown evaluation metrics method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EvaluationMetricsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEvaluationMetrics(request),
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
