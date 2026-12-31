// Distill retrieval judgement core: the
// deterministic verdicts behind the example
// category / retrieval / few-shot functions in
// src/ai/distill.py (classify_text keyword
// category order, normalize_category code /
// label / fallback pick, score_example overlap
// plus same-category bonus, retrieve_examples
// category pick, positive filter, ranking and
// Top-K slice, build_fewshot_block enabled /
// no-examples / over-limit truncation picks,
// fewshot_enabled_for default). The former
// Python judgement for these functions is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes only (str/lower/substring, strip and
// equality, token sets and overlap counts,
// dict access, len, sorting ranks, truthiness)
// and extracts typed facts. Question, example
// and category text never cross IPC; the
// Python adapter refills the exact old values
// locally per this verdict. Data-level
// classification (normalize_level) and
// sanitisation (sanitize_text) are NOT here:
// they stay Python security surfaces. A core
// outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*;
// packages/shared package.json license=MIT,
// root LICENSE MIT; no enterprise/ee/AGPL/
// BSL/SSPL paths), upstream not checked out
// or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probe execution stays Python
// (substring, tokenisation, overlap and
// equality probes are not reimplemented
// here); only typed facts (booleans, counts,
// ranks, lengths) enter IPC. Narrowing
// registered: example rows are store-shaped
// dicts (question/answer/category text,
// numeric created_at, string example_id),
// k/max_chars are exact int/float/bool, and
// settings is a mapping or falsy; arbitrary
// evil objects beyond the probed hooks are
// not passed by any production caller.
// Quirks preserved: email keywords beat
// briefing beat summary, same-category bonus
// is a flat 10.0, ranking is score desc then
// created_at then example_id (stable), a
// was_cut first part is kept only when the
// remaining budget exceeds 200 chars, and
// fewshot defaults on. Unknown methods and
// malformed facts are refused, never faked.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: distill retrieval is not bound
// to a Space, so calls travel under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AiDistillRetrievalCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AiDistillRetrievalCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AiDistillRetrievalCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts",
    `ai distill retrieval fact ${fact} is not valid`);
}

function boolFact(
  params: Record<string, unknown>,
  name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function boolArray(
  value: unknown,
  name: string,
  length?: number,
): boolean[] {
  if (!Array.isArray(value)) return badFacts(name);
  if (length !== undefined && value.length !== length) {
    return badFacts(name);
  }
  for (const item of value) {
    if (typeof item !== "boolean") return badFacts(name);
  }
  return value as boolean[];
}

function intFact(
  params: Record<string, unknown>,
  name: string,
  min: number,
  max: number,
): number {
  const value = params[name];
  if (
    typeof value !== "number" || !Number.isInteger(value)
    || value < min || value > max
  ) {
    return badFacts(name);
  }
  return value;
}

const CATEGORIES = ["briefing", "email_draft", "summary", "other"];

function classifyCategory(
  raw: unknown,
): string {
  const facts = asObj(raw);
  const email = boolArray(facts.email, "email", 7);
  const briefing = boolArray(facts.briefing, "briefing", 6);
  const summary = boolArray(facts.summary, "summary", 10);
  if (email.some(Boolean)) return "email_draft";
  if (briefing.some(Boolean)) return "briefing";
  if (summary.some(Boolean)) return "summary";
  return "other";
}

function judgeClassify(
  params: Record<string, unknown>,
): Verdict {
  return { category: classifyCategory(params.classify) };
}

function judgeNormalizeCategory(
  params: Record<string, unknown>,
): Verdict {
  const valueNone = boolFact(params, "value_none");
  const codeIndex = intFact(params, "code_index", -1, 3);
  if (valueNone) {
    if (codeIndex !== -1 || params.label_eq !== null) {
      return badFacts("label_eq");
    }
    return { category: classifyCategory(params.classify) };
  }
  if (codeIndex >= 0) {
    if (params.label_eq !== null || params.classify !== null) {
      return badFacts("label_eq");
    }
    return { category: CATEGORIES[codeIndex] };
  }
  const labelEq = boolArray(params.label_eq, "label_eq", 4);
  const labelIndex = labelEq.indexOf(true);
  if (labelIndex >= 0) {
    if (params.classify !== null) return badFacts("classify");
    return { category: CATEGORIES[labelIndex] };
  }
  return { category: classifyCategory(params.classify) };
}

function scoreOf(overlap: number, categoryEq: boolean): number {
  return overlap + (categoryEq ? 10.0 : 0.0);
}

function judgeScore(
  params: Record<string, unknown>,
): Verdict {
  const overlap = intFact(params, "overlap", 0, 1000000000);
  const categoryEq = boolFact(params, "category_eq");
  return { score: scoreOf(overlap, categoryEq) };
}

function judgeRetrieveScores(
  params: Record<string, unknown>,
): Verdict {
  const categoryTruthy = boolFact(params, "category_truthy");
  let category: string | null = null;
  if (categoryTruthy) {
    if (params.classify !== null) return badFacts("classify");
  } else {
    category = classifyCategory(params.classify);
  }
  if (!Array.isArray(params.items)) return badFacts("items");
  const scores: number[] = [];
  for (const raw of params.items) {
    const item = asObj(raw);
    const overlap = intFact(item, "overlap", 0, 1000000000);
    let categoryEq: boolean;
    if (categoryTruthy) {
      if (item.category_matches !== null) {
        return badFacts("category_matches");
      }
      categoryEq = boolFact(item, "category_eq");
    } else {
      if (item.category_eq !== null) {
        return badFacts("category_eq");
      }
      const matches = boolArray(
        item.category_matches, "category_matches", 4);
      categoryEq = matches[CATEGORIES.indexOf(category as string)];
    }
    scores.push(scoreOf(overlap, categoryEq));
  }
  return {
    category_pick: categoryTruthy ? "provided" : "classified",
    category,
    scores,
  };
}

function judgeRetrieveOrder(
  params: Record<string, unknown>,
): Verdict {
  if (!Array.isArray(params.entries)) return badFacts("entries");
  const kRaw = params.k_int;
  if (typeof kRaw !== "string" || !/^-?\d+$/.test(kRaw)) {
    return badFacts("k_int");
  }
  const entries: {
    index: number;
    score: number;
    createdRank: number;
    idRank: number;
  }[] = [];
  const seen = new Set<number>();
  for (const raw of params.entries) {
    const entry = asObj(raw);
    const index = intFact(entry, "index", 0, 1000000000);
    if (seen.has(index)) return badFacts("index");
    seen.add(index);
    const score = entry.score;
    if (typeof score !== "number" || !Number.isFinite(score)
      || score <= 0) {
      return badFacts("score");
    }
    entries.push({
      index,
      score,
      createdRank: intFact(entry, "created_rank", 0, 1000000000),
      idRank: intFact(entry, "id_rank", 0, 1000000000),
    });
  }
  entries.sort((a, b) =>
    b.score - a.score
    || a.createdRank - b.createdRank
    || a.idRank - b.idRank
    || a.index - b.index);
  const k = BigInt(kRaw);
  const limit = k <= 0n
    ? 0
    : k > BigInt(entries.length) ? entries.length : Number(k);
  return {
    order: entries.slice(0, limit).map((entry) => entry.index),
  };
}

function judgeBuildFewshot(
  params: Record<string, unknown>,
): Verdict {
  const categoryTruthy = boolFact(params, "category_truthy");
  let category: string | null = null;
  if (categoryTruthy) {
    if (params.classify !== null) return badFacts("classify");
  } else {
    category = classifyCategory(params.classify);
  }
  const enabled = boolFact(params, "enabled_truthy");
  const headerLen = intFact(params, "header_len", 0, 1000000000);
  if (!enabled) {
    if (params.part_lens !== null || params.max_chars !== null) {
      return badFacts("part_lens");
    }
    return {
      used: false, reason: "disabled", category,
      was_cut: false, included: [],
    };
  }
  if (!Array.isArray(params.part_lens)) {
    return badFacts("part_lens");
  }
  const partLens: number[] = [];
  for (const raw of params.part_lens) {
    if (typeof raw !== "number" || !Number.isInteger(raw)
      || raw < 0) {
      return badFacts("part_lens");
    }
    partLens.push(raw);
  }
  const maxFacts = asObj(params.max_chars);
  const maxIsInt = boolFact(maxFacts, "is_int");
  let maxChars: number;
  if (maxFacts.kind === "finite") {
    if (typeof maxFacts.value !== "number"
      || !Number.isFinite(maxFacts.value)) {
      return badFacts("max_chars");
    }
    maxChars = maxFacts.value;
  } else if (maxFacts.kind === "inf") {
    maxChars = Number.POSITIVE_INFINITY;
  } else if (maxFacts.kind === "-inf") {
    maxChars = Number.NEGATIVE_INFINITY;
  } else if (maxFacts.kind === "nan") {
    maxChars = Number.NaN;
  } else {
    return badFacts("max_chars");
  }
  if (!partLens.length) {
    return {
      used: false, reason: "no_examples", category,
      was_cut: false, included: [],
    };
  }
  const included: Verdict[] = [];
  let was_cut = false;
  let total = headerLen;
  for (let index = 0; index < partLens.length; index += 1) {
    const partLen = partLens[index];
    if (total + partLen + 2 > maxChars) {
      was_cut = true;
      const remaining = maxChars - total - 2;
      if (remaining > 200 && !included.length) {
        included.push({
          index, slice: remaining, slice_is_int: maxIsInt,
        });
      }
      break;
    }
    included.push({ index, slice: null, slice_is_int: maxIsInt });
    total += partLen + 2;
  }
  if (!included.length) {
    return {
      used: false, reason: "over_limit", category,
      was_cut: true, included: [],
    };
  }
  return {
    used: true, reason: "", category, was_cut, included,
  };
}

function judgeFewshotEnabled(
  params: Record<string, unknown>,
): Verdict {
  const settingsTruthy = boolFact(params, "settings_truthy");
  if (!settingsTruthy) {
    if (params.value_truthy !== null) {
      return badFacts("value_truthy");
    }
    return { enabled: true };
  }
  return { enabled: boolFact(params, "value_truthy") };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "classify") return judgeClassify(params);
  if (method === "normalize_category") {
    return judgeNormalizeCategory(params);
  }
  if (method === "score") return judgeScore(params);
  if (method === "retrieve_scores") {
    return judgeRetrieveScores(params);
  }
  if (method === "retrieve_order") {
    return judgeRetrieveOrder(params);
  }
  if (method === "build_fewshot") {
    return judgeBuildFewshot(params);
  }
  if (method === "fewshot_enabled") {
    return judgeFewshotEnabled(params);
  }
  return fail(
    "unknown_method",
    `unknown ai distill retrieval method: ${method}`);
}

export interface AiDistillRetrievalRequest {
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

export function dispatchAiDistillRetrieval(
  request: AiDistillRetrievalRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.distill_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AiDistillRetrievalRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchAiDistillRetrieval(request),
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
