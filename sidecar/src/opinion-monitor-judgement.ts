// Opinion monitor judgement core: the deterministic
// verdicts behind src/ai/opinion_monitor.py -- the
// Space gate, ledger-corruption classification,
// watch-rule normalization (empty-keyword gate,
// name/keyword truncation), rule list/delete/report
// selection, transparent lexicon sentiment scoring
// and label banding, keyword-hit aggregation with
// sentiment counts, and the surge verdict, all in
// the old check order. The former Python judgement
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python probes
// staged in the old order, extracting typed facts
// only: stripped lengths, ledger shape codes,
// per-row match booleans, keyword-match flags and
// lexicon hit counts, and surge numbers. Space ids,
// rule names, keywords, feed titles/summaries/links
// and ledger rows never cross IPC and are refilled
// locally; lexicon/keyword search, JSON parsing,
// file IO, locks and uuid stay Python probe work.
// Sentiment stays a transparent rule-lexicon
// reference (engine rule-lexicon-v1), never a model
// conclusion. A core outage fails closed: no
// verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Lexicon words
// stay a Python probe table and never cross IPC.
//
// JARVIS adaptations, registered not hidden:
// Python str/strip/lower/regex/substring probes
// stay Python; only their typed facts enter IPC.
// Narrowing registered: bounded plain records;
// surge numbers must be bounded JSON numbers
// (safe-integer range when integral; NaN/Infinity
// as codes), otherwise the core refuses
// (bad_facts) instead of guessing at
// arbitrary-precision Python arithmetic.
// Quirks preserved: sentiment score rounds to
// three decimals with the label band at +/-0.15 on
// the rounded score, duplicate keywords keep their
// positions in matched lists, analyze keywords are
// lowercased while watch-rule keywords are not,
// surge compares against max(previous, 1) * factor
// with minimum defaulting in the adapter call, and
// a corrupt ledger never masquerades as empty.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: space-bound calls travel under the
// real Space envelope, unbound legacy calls
// (sentiment/analyze/surge) under global_legacy;
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OpinionMonitorCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OpinionMonitorCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OpinionMonitorCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Fact = Record<string, unknown>;

function asObj(value: unknown): Fact {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Fact)
    : {};
}

function intFact(fact: Fact, key: string): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `opinion monitor fact ${key} is not an integer`);
  }
  return value;
}

function boolFact(fact: Fact, key: string): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `opinion monitor fact ${key} is not a boolean`);
  }
  return value;
}

function boolArrayFact(value: unknown, key: string): boolean[] {
  if (!Array.isArray(value)
      || value.some((item) => typeof item !== "boolean")) {
    return fail(
      "bad_facts", `opinion monitor fact ${key} is not booleans`);
  }
  return value as boolean[];
}

function numFact(fact: Fact, key: string): number {
  const value = fact[key];
  // NaN/Infinity travel as codes (JSON has no such
  // numbers); comparisons then match Python float
  // semantics exactly.
  if (value === "nan") return Number.NaN;
  if (value === "inf") return Number.POSITIVE_INFINITY;
  if (value === "-inf") return Number.NEGATIVE_INFINITY;
  if (typeof value !== "number" || !Number.isFinite(value)
      || (Number.isInteger(value)
        && !Number.isSafeInteger(value))) {
    return fail(
      "bad_facts", `opinion monitor fact ${key} is not a bounded number`);
  }
  return value;
}

const NAME_LIMIT = 80;
const KEYWORD_LIMIT = 20;
const LABEL_BAND = 0.15;

function judgeSpaceGate(params: Fact): Verdict {
  return intFact(params, "stripped_len") > 0
    ? { action: "ok" } : { action: "raise_space" };
}

// Ledger shape codes probed in Python, in old order:
// 0 file missing, 1 unreadable (OSError/Unicode),
// 2 JSON unparsable, 3 root not an object,
// 4 rules present but not a list, 5 well-formed.
function judgeLedger(params: Fact): Verdict {
  switch (intFact(params, "shape_code")) {
    case 0: return { action: "empty" };
    case 1: return { action: "raise_unreadable" };
    case 2: return { action: "raise_json" };
    case 3: return { action: "raise_root" };
    case 4: return { action: "raise_rules" };
    case 5: return { action: "ok" };
    default:
      return fail("bad_facts", "opinion monitor ledger shape mismatch");
  }
}

function judgeAddRule(params: Fact): Verdict {
  const wordCount = intFact(params, "word_count");
  if (wordCount < 0) {
    return fail("bad_facts", "opinion monitor word_count is negative");
  }
  if (wordCount === 0) return { action: "raise_no_keywords" };
  const nameLen = intFact(params, "name_len");
  if (nameLen < 0) {
    return fail("bad_facts", "opinion monitor name_len is negative");
  }
  return {
    action: "ok",
    name_len: Math.min(nameLen, NAME_LIMIT),
    keyword_count: Math.min(wordCount, KEYWORD_LIMIT),
  };
}

function judgeListRules(params: Fact): Verdict {
  const matches = boolArrayFact(params.matches, "matches");
  const include: number[] = [];
  matches.forEach((match, index) => {
    if (match) include.push(index);
  });
  return { action: "ok", include };
}

function judgeDeleteRule(params: Fact): Verdict {
  const rows = params.rows;
  if (!Array.isArray(rows)) {
    return fail("bad_facts", "opinion monitor rows shape mismatch");
  }
  const keep: number[] = [];
  rows.forEach((row, index) => {
    const fact = asObj(row);
    const drop = boolFact(fact, "id_eq") && boolFact(fact, "space_eq");
    if (!drop) keep.push(index);
  });
  return {
    action: "ok",
    keep,
    found: keep.length !== rows.length,
  };
}

function sentimentVerdict(
  posEn: number, posZh: number, negEn: number, negZh: number,
): Verdict {
  for (const hit of [posEn, posZh, negEn, negZh]) {
    if (!Number.isInteger(hit) || hit < 0) {
      fail("bad_facts", "opinion monitor lexicon hits mismatch");
    }
  }
  const pos = posEn + posZh;
  const neg = negEn + negZh;
  const total = pos + neg;
  // Exact rational rounding to three decimals. The
  // Python original rounded the binary double; with
  // lexicon-bounded counts (total <= 41) no exact
  // tie is reachable and the nearest tie boundary
  // is far beyond double error, so both agree.
  const score = total === 0
    ? 0
    : Math.round(((pos - neg) / total) * 1000) / 1000;
  const label = score > LABEL_BAND
    ? "positive"
    : score < -LABEL_BAND ? "negative" : "neutral";
  return { score, label, pos_hits: pos, neg_hits: neg };
}

function judgeSentiment(params: Fact): Verdict {
  return {
    action: "ok",
    ...sentimentVerdict(
      intFact(params, "pos_en"), intFact(params, "pos_zh"),
      intFact(params, "neg_en"), intFact(params, "neg_zh")),
  };
}

function judgeAnalyze(params: Fact): Verdict {
  const wordCount = intFact(params, "word_count");
  const rows = params.entries;
  if (wordCount < 0 || !Array.isArray(rows)) {
    return fail("bad_facts", "opinion monitor analyze shape mismatch");
  }
  const hits: Verdict[] = [];
  const counts = { positive: 0, negative: 0, neutral: 0 };
  rows.forEach((row, index) => {
    const fact = asObj(row);
    const matched = boolArrayFact(fact.matched, "matched");
    if (matched.length !== wordCount) {
      fail("bad_facts", "opinion monitor matched shape mismatch");
    }
    const matchedIndices: number[] = [];
    matched.forEach((flag, wordIndex) => {
      if (flag) matchedIndices.push(wordIndex);
    });
    if (matchedIndices.length === 0) return;
    const sentiment = sentimentVerdict(
      intFact(fact, "pos_en"), intFact(fact, "pos_zh"),
      intFact(fact, "neg_en"), intFact(fact, "neg_zh"));
    counts[sentiment.label as keyof typeof counts] += 1;
    hits.push({
      entry_index: index,
      matched_indices: matchedIndices,
      sentiment,
    });
  });
  return {
    action: "ok",
    hit_count: hits.length,
    sentiment_counts: counts,
    hits,
  };
}

function judgeSurge(params: Fact): Verdict {
  const current = numFact(params, "current");
  const previous = numFact(params, "previous");
  const factor = numFact(params, "factor");
  const minimum = numFact(params, "minimum");
  const surge = current >= minimum
    && current >= Math.max(previous, 1) * factor;
  return { action: "ok", surge };
}

function judgeReportRule(params: Fact): Verdict {
  const matches = boolArrayFact(params.matches, "matches");
  const index = matches.findIndex((match) => match);
  return index < 0
    ? { action: "raise_no_rule" }
    : { action: "ok", rule_index: index };
}

function judge(method: string, params: Fact): Verdict {
  if (method !== "opinion_monitor") {
    return fail(
      "unknown_method",
      `unknown opinion monitor method: ${method}`);
  }
  switch (params.phase) {
    case "space_gate": return judgeSpaceGate(params);
    case "ledger": return judgeLedger(params);
    case "add_rule": return judgeAddRule(params);
    case "list_rules": return judgeListRules(params);
    case "delete_rule": return judgeDeleteRule(params);
    case "sentiment": return judgeSentiment(params);
    case "analyze": return judgeAnalyze(params);
    case "surge": return judgeSurge(params);
    case "report_rule": return judgeReportRule(params);
    default:
      return fail(
        "unknown_phase",
        `unknown opinion monitor phase: ${String(params.phase)}`);
  }
}

export interface OpinionMonitorRequest {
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

export function dispatchOpinionMonitor(
  request: OpinionMonitorRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.opinion_monitor_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OpinionMonitorRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOpinionMonitor(request),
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
