// Intel recommend-intent judgement core: the
// deterministic verdicts behind
// src/intelligence/recommend_intent.py --
// rule_recommend reason selection, ranking order
// and cold-start flags (model never used),
// intent_gate keyword intent selection with
// high-risk and approval flags (permission is
// never granted by classification), emotion_
// triage priority bands and queue order (never
// auto-replied; owner emotion profiling is
// refused), and multimodal_manifest modality
// and engine-status acceptance, understood
// flags and completeness (never fabricated).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python keeps the probes
// (_common coercions, lower-casing, arithmetic
// and equality comparisons) staged in the
// legacy order and extracting typed facts only:
// outcome enums, numeric values,
// comparison/truthiness booleans, probe error
// stages, codepoints and indices. Space,
// item/message text, tags, refs and exception
// text never cross IPC; values and error text
// are rendered locally. A core outage fails
// closed: no verdict is fabricated either way.
// Production caller: gateway/intelligence_api
// recommend-intent endpoints.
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
// judgement): the rules are JARVIS's own
// recommend-intent guard, moved here verbatim.
// Quirks preserved: recommendation reasons
// list only tags with a strictly positive
// preference, ranking is score descending then
// id codepoints ascending; intent rules scan
// in legacy order and the first keyword hit
// wins, high-risk intents require approval and
// classification never grants permission;
// emotion priority is human_first at or below
// -0.6, watch below 0, else normal, queue
// sorts by band then score ascending, stable;
// a manifest is complete only when every item
// engine is available. Narrowing registered:
// evil coercion, equality, hash, truthiness
// and lower-casing hooks keep Python probes
// locally in legacy order, stopping at the
// first potential refusal; str-subclass
// ordering and set membership hooks are not
// reproduced beyond the adapter's exact-string
// probes, and a repeated evil get hook is
// probed once per staged fact rather than on
// every legacy re-read.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: calls travel under the caller's
// real Space envelope; an invalid Space claim
// travels under global_legacy so this core, not
// a local copy, refuses it with the legacy error.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntelRecommendIntentCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntelRecommendIntentCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntelRecommendIntentCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function invalid(): never {
  return fail(
    "invalid_facts",
    "intel recommend-intent facts carry no verdict",
  );
}

function num(value: unknown): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return invalid();
  }
  return value;
}

function int(value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return invalid();
  }
  return value;
}

function bool(value: unknown): boolean {
  if (typeof value !== "boolean") return invalid();
  return value;
}

function intArray(value: unknown): number[] {
  if (!Array.isArray(value)) return invalid();
  return value.map((v) => int(v));
}

function codepoints(value: unknown): number[] {
  const points = intArray(value);
  if (points.some((p) => p < 0 || p > 0x10ffff)) return invalid();
  return points;
}

function compareCodepoints(a: number[], b: number[]): number {
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i += 1) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return a.length - b.length;
}


function stopVerdict(params: Facts): Verdict | null {
  const stop = params.stop;
  if (stop === null || stop === undefined) return null;
  if (typeof stop !== "string" || !stop) return invalid();
  if (stop === "error") {
    const source = params.error_source;
    return typeof source === "string" && source
      ? { action: "raise", source }
      : invalid();
  }
  return { action: stop };
}

function recommendVerdict(params: Facts): Verdict {
  const dropped = int(params.dropped);
  const rowsRaw = params.rows;
  if (!Array.isArray(rowsRaw)) return invalid();
  const rows = rowsRaw.map((raw) => {
    const row = asObj(raw);
    const tagValuesRaw = row.tag_values;
    if (!Array.isArray(tagValuesRaw)) return invalid();
    const tagValues = tagValuesRaw.map((v) =>
      v === null ? null : num(v));
    return {
      id: codepoints(row.id_codepoints),
      score: num(row.score),
      tagValues,
    };
  });
  const order = rows.map((_, i) => i).sort((x, y) => {
    if (rows[x].score !== rows[y].score) {
      return rows[y].score - rows[x].score;
    }
    return compareCodepoints(rows[x].id, rows[y].id);
  });
  const recommendations = order.map((i) => {
    const reasons: number[] = [];
    rows[i].tagValues.forEach((value, j) => {
      if (value !== null && value > 0) reasons.push(j);
    });
    return { row: i, score: rows[i].score, reason_tags: reasons };
  });
  return {
    action: "recommend",
    recommendations,
    model_used: false,
    mode: "rule_cold_start",
    dropped_cross_space: dropped,
  };
}

const INTENT_RULES: [string, string[]][] = [
  ["payment", ["付款", "支付", "pay", "payment", "transfer money"]],
  ["send", ["发送", "发给", "send", "email to", "message to"]],
  ["delete", ["删除", "删掉", "delete", "remove file"]],
  ["publish", ["发布", "publish", "post to"]],
  ["create", ["创建", "新建", "create", "make a"]],
  ["read", ["查看", "查询", "show", "list", "read"]],
];
const HIGH_RISK_INTENTS = new Set([
  "payment", "send", "delete", "publish",
]);

// Intent-check: substring matching read "payload" /
// "repayment" as payment, "sender" as send and
// "post tomorrow" as publish, while shadow spellings
// (p4y / fullwidth / zero-width / spaced CJK /
// double-spaced phrases) evaded the high-risk gate
// entirely and a negated "do not pay" still reported
// payment.  ASCII keywords now match whole words
// (verb inflections included) on a judgement fold --
// NFKD, marks/format stripped, leet respelled (1 as
// i and as l) -- CJK keywords match on the
// whitespace-squashed fold, and a negated occurrence
// in its own clause does not count.
const INTENT_NEGATIONS = new Set([
  "not", "never", "no", "without", "avoid", "stop",
  "dont", "don't", "cannot", "can't", "cant",
]);
const INTENT_NEGATION_CANCEL = new Set([
  "forget", "fail", "only", "hesitate",
]);
const INTENT_CJK_NEGATIONS = [
  "不要", "别", "勿", "禁止", "无需", "不用", "不必",
];

function intentFold(points: number[]): string[] {
  const base = String.fromCodePoint(...points)
    .normalize("NFKD").toLowerCase()
    .replace(/[\p{M}\p{Cf}]/gu, "");
  const leet = (one: string) => base.replace(
    /[013457@$]/g,
    (ch) => ({ "0": "o", "1": one, "3": "e", "4": "a",
               "5": "s", "7": "t", "@": "a", "$": "s" }[ch] as string));
  return [base, leet("i"), leet("l")];
}

function intentNegated(text: string, start: number): boolean {
  const prefix = text.slice(0, start);
  if (/(?:no|non|never)-$/.test(prefix)) return true;
  const cut = Math.max(
    ...[...",;.。；，！？!?\n"].map((sep) => prefix.lastIndexOf(sep)));
  let clause = prefix.slice(cut + 1);
  const but = clause.lastIndexOf(" but ");
  if (but >= 0) clause = clause.slice(but + 5);
  for (const neg of INTENT_CJK_NEGATIONS) {
    const idx = clause.lastIndexOf(neg);
    if (idx >= 0 && clause.length - (idx + neg.length) <= 2) {
      return true;
    }
  }
  const tokens = clause.match(/[a-z']+(?:-[a-z']+)*/g) ?? [];
  const window = tokens.slice(-3);
  if (window.some((tok) => INTENT_NEGATION_CANCEL.has(tok))) {
    return false;
  }
  return window.some((tok) => INTENT_NEGATIONS.has(tok));
}

function intentKeywordHit(text: string, keyword: string): boolean {
  if (/[^\x00-\x7F]/.test(keyword)) {
    const squashed = text.replace(/\s+/g, "");
    let start = 0;
    for (;;) {
      const idx = squashed.indexOf(keyword, start);
      if (idx < 0) return false;
      if (!intentNegated(squashed, idx)) return true;
      start = idx + keyword.length;
    }
  }
  const parts = keyword.split(" ");
  const first = parts[0];
  const stems = [first, `${first}s`, `${first}es`,
                 `${first}ing`,
                 ...(first.endsWith("e")
                   ? [`${first.slice(0, -1)}ing`] : [])];
  const rest = parts.slice(1).map((part) =>
    part === "a" ? "an?" : part === "file" ? "files?" : part);
  const pattern = new RegExp(
    `(?<![a-z0-9])(?:${stems.join("|")})` +
    rest.map((part) => `[\\s-]+${part}`).join("") +
    `(?![a-z0-9])(?!-(?:less|free)(?![a-z0-9]))`, "g");
  for (const match of text.matchAll(pattern)) {
    if (!intentNegated(text, match.index)) return true;
  }
  return false;
}

function intentVerdict(params: Facts): Verdict {
  const folds = intentFold(codepoints(params.lowered_codepoints));
  let intent = "unknown";
  for (const [name, keywords] of INTENT_RULES) {
    const hit = keywords.some((keyword) =>
      folds.some((text) => intentKeywordHit(text, keyword)));
    if (hit) {
      intent = name;
      break;
    }
  }
  const highRisk = HIGH_RISK_INTENTS.has(intent);
  return {
    action: "intent",
    intent,
    classifier: "deterministic_keyword_narrow",
    high_risk: highRisk,
    approval_required: highRisk,
    permission_granted: false,
  };
}

function emotionVerdict(params: Facts): Verdict {
  const dropped = int(params.dropped);
  const scoresRaw = params.scores;
  if (!Array.isArray(scoresRaw)) return invalid();
  const scores = scoresRaw.map((v) => num(v));
  const bands = scores.map((score) =>
    score <= -0.6 ? "human_first"
      : score < 0 ? "watch" : "normal");
  const rank: Record<string, number> = {
    human_first: 0, watch: 1, normal: 2,
  };
  const order = scores.map((_, i) => i).sort((x, y) => {
    if (rank[bands[x]] !== rank[bands[y]]) {
      return rank[bands[x]] - rank[bands[y]];
    }
    return scores[x] - scores[y];
  });
  return {
    action: "emotion",
    queue: order.map((i) => ({
      row: i,
      sentiment_score: scores[i],
      priority: bands[i],
    })),
    dropped_cross_space: dropped,
    auto_replied: false,
  };
}

const MODALITIES = new Set([
  "text", "image", "audio", "video", "screen", "document",
]);
const ENGINE_STATUSES = new Set(["available", "unavailable"]);

function memberVerdict(
  kind: unknown,
  points: unknown,
  member: unknown,
  allowed: Set<string>,
): boolean {
  if (kind === "str") {
    const text = String.fromCodePoint(...codepoints(points));
    return allowed.has(text);
  }
  if (kind === "other") return bool(member);
  return invalid();
}

function manifestVerdict(params: Facts): Verdict {
  const dropped = int(params.dropped);
  const rowsRaw = params.rows;
  if (!Array.isArray(rowsRaw)) return invalid();
  const rows = rowsRaw.map((raw) => {
    const row = asObj(raw);
    return {
      modalityKnown: memberVerdict(
        row.modality_kind, row.modality_codepoints,
        row.modality_member, MODALITIES),
      statusKnown: memberVerdict(
        row.status_kind, row.status_codepoints,
        row.status_member, ENGINE_STATUSES),
      statusAvailable: bool(row.status_available),
    };
  });
  return {
    action: "manifest",
    rows: rows.map((row) => ({
      modality_known: row.modalityKnown,
      status_known: row.statusKnown,
      understood: row.statusAvailable,
    })),
    complete: rows.every((row) => row.statusAvailable),
    fabricated: false,
    dropped_cross_space: dropped,
  };
}

function gate(params: Facts): Verdict {
  if (params.phase === "space") {
    const stop = stopVerdict(params);
    if (stop) return stop;
    if (params.space_kind === "ok") return { action: "continue" };
    if (params.space_kind === "not_str" ||
        params.space_kind === "blank") {
      return { action: "refuse_space" };
    }
    return invalid();
  }
  if (params.phase !== "body") {
    return fail(
      "unknown_phase",
      `unknown intel recommend-intent phase: ${String(params.phase)}`,
    );
  }
  const stop = stopVerdict(params);
  if (stop) return stop;
  switch (params.method_kind) {
    case "recommend":
      return recommendVerdict(params);
    case "intent":
      return intentVerdict(params);
    case "emotion":
      return emotionVerdict(params);
    case "manifest":
      return manifestVerdict(params);
    default:
      return invalid();
  }
}

export interface IntelRecommendIntentRequest {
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

const METHODS = new Set([
  "rule_recommend", "intent_gate",
  "emotion_triage", "multimodal_manifest",
]);

export function dispatchIntelRecommendIntent(
  request: IntelRecommendIntentRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.intel_recommend_intent_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail(
      "unknown_method",
      `unknown intel recommend-intent method: ${String(request.method)}`,
    );
  }
  return gate(params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelRecommendIntentRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIntelRecommendIntent(request),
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
