// SEO structure judgement core: the deterministic
// verdicts behind the local article structure check
// -- Space/body presence, title and meta-description
// length bands, Markdown heading bands, word-count
// band, keyword density and position flags,
// readability (English Flesch from a syllable
// histogram, average sentence length), issue order
// and the structure score, in the deleted Python
// evaluation order. This core stores nothing and
// reads nothing -- Python keeps the title, body,
// meta description and keyword phrases and passes
// typed facts only (presence flags, lengths,
// heading/word/paragraph/sentence counts, per-
// keyword occurrence counts and position booleans,
// and a syllable-group histogram); original text
// never crosses IPC, and issue detail strings plus
// the stored report are refilled locally. The check
// is a cold creation-side path: no network fetch,
// no search-ranking claim. Sidecar unavailable
// fails closed in Python: no report is fabricated
// and nothing is stored.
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
// in src/ai/seo_check.py): the rules are JARVIS's
// own judgement, moved here verbatim so SEO
// structure judgement has ONE authority; the Python
// copy is deleted. Quirks preserved: title/meta
// bands are strict inequalities, only the first ten
// keyword entries are judged and blank phrases are
// skipped without a report row, keyword density
// uses max(phrase words, 1) and is 0.0 when the
// word count is zero, Flesch is judged only with
// at least twenty English words and one sentence,
// readability flags precede the sentence-length
// flag, the score floors at zero, and Python
// round-half-even on the binary double is
// reproduced exactly (density/flesch/average travel
// as decimal strings so -0.0 survives JSON).
// Conversion/probe errors captured by the Python
// adapter replay in the old evaluation order.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: SEO structure judgement travels under the
// global_legacy envelope (the report store owns
// Space isolation); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SeoStructureCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SeoStructureCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SeoStructureCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function replayOrNull(fact: Obj, key: string): Obj | null {
  const ref = fact[key];
  return typeof ref === "number" && Number.isInteger(ref) && ref >= 0
    ? { outcome: "replay", ref }
    : null;
}

function countOf(fact: Obj, key: string): number {
  const value = fact[key];
  if (
    typeof value !== "number" || !Number.isInteger(value) || value < 0
  ) {
    fail("fact_invalid", `seo structure fact ${key} is not a count`);
  }
  return value;
}

// Python round(value, ndigits): round-half-even of the
// exact binary double, returned as a decimal string.
export function pyRoundStr(value: number, ndigits: number): string {
  if (!Number.isFinite(value)) {
    fail("fact_invalid", "seo structure rounding of non-finite value");
  }
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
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
  const scale = 10n ** BigInt(ndigits);
  let numerator = mantissa * scale;
  let denominator = 1n;
  if (exponent >= 0) {
    numerator <<= BigInt(exponent);
  } else {
    denominator <<= BigInt(-exponent);
  }
  let quotient = numerator / denominator;
  const remainder = numerator % denominator;
  const twice = remainder * 2n;
  if (twice > denominator || (twice === denominator && quotient % 2n === 1n)) {
    quotient += 1n;
  }
  let digits = quotient.toString();
  if (ndigits > 0) {
    digits = digits.padStart(ndigits + 1, "0");
    digits = `${digits.slice(0, -ndigits)}.${digits.slice(-ndigits)}`;
  }
  return negative ? `-${digits}` : digits;
}

function validateSpace(params: Obj): Obj {
  const replay = replayOrNull(params, "space_ref");
  if (replay) return replay;
  if (params.space_present !== true) {
    return { outcome: "invalid", code: "space_missing" };
  }
  return { outcome: "ok" };
}

function analyze(params: Obj): Obj {
  const spaceReplay = replayOrNull(params, "space_ref");
  if (spaceReplay) return spaceReplay;
  if (params.space_present !== true) {
    return { outcome: "invalid", code: "space_missing" };
  }
  const bodyReplay = replayOrNull(params, "body_ref");
  if (bodyReplay) return bodyReplay;
  if (params.body_present !== true) {
    return { outcome: "invalid", code: "body_empty" };
  }
  for (const key of ["title_ref", "meta_ref", "extract_ref",
                     "keywords_ref"]) {
    const replay = replayOrNull(params, key);
    if (replay) return replay;
  }

  const titleLength = countOf(params, "title_length");
  const metaLength = countOf(params, "meta_length");
  const headingsFact = asObj(params.headings);
  const headings = {
    h1: countOf(headingsFact, "h1"),
    h2: countOf(headingsFact, "h2"),
    h3: countOf(headingsFact, "h3"),
  };
  const enWords = countOf(params, "en_words");
  const cjkChars = countOf(params, "cjk_chars");
  const wordCount = enWords + cjkChars;
  const paragraphs = countOf(params, "paragraphs");
  const sentences = countOf(params, "sentences");

  const issues: Obj[] = [];
  const flag = (code: string, kwIndex?: number) => {
    issues.push(kwIndex === undefined
      ? { code }
      : { code, kw_index: kwIndex });
  };

  if (titleLength < 10) flag("title_too_short");
  else if (titleLength > 60) flag("title_too_long");
  if (metaLength === 0) flag("meta_missing");
  else if (metaLength > 160) flag("meta_too_long");
  else if (metaLength < 50) flag("meta_too_short");

  if (headings.h1 === 0) flag("no_h1");
  else if (headings.h1 > 1) flag("multiple_h1");
  if (headings.h2 === 0) flag("no_h2");

  if (wordCount < 300) flag("body_too_short");

  const keywordFacts = Array.isArray(params.keywords)
    ? params.keywords
    : null;
  if (keywordFacts === null) {
    fail("keywords_missing", "unknown seo structure keywords");
  }
  const keywords: Obj[] = [];
  for (let index = 0; index < keywordFacts.length; index += 1) {
    const fact = asObj(keywordFacts[index]);
    const replay = replayOrNull(fact, "ref");
    if (replay) return replay;
    if (fact.present !== true) continue;
    const count = countOf(fact, "count");
    const phraseWords = countOf(fact, "phrase_words");
    const density = wordCount
      ? pyRoundStr(
          count * Math.max(phraseWords, 1) / wordCount * 100, 2)
      : "0.0";
    const inTitle = fact.in_title === true;
    const inFirst = fact.in_first_paragraph === true;
    keywords.push({
      index,
      count,
      density_pct: density,
      in_title: inTitle,
      in_first_paragraph: inFirst,
    });
    if (count === 0) flag("keyword_missing", index);
    else if (Number(density) > 3.0) flag("keyword_stuffing", index);
    if (!inTitle) flag("keyword_not_in_title", index);
  }

  let flesch: string | null = null;
  if (enWords >= 20 && sentences > 0) {
    const hist = Array.isArray(params.syllable_hist)
      ? params.syllable_hist
      : null;
    if (hist === null) {
      fail("syllables_missing", "unknown seo structure syllables");
    }
    let syllables = 0;
    for (const raw of hist) {
      if (!Array.isArray(raw) || raw.length !== 3) {
        fail("fact_invalid", "seo structure syllable histogram row");
      }
      const [groups, endsE, words] = raw as [unknown, unknown, unknown];
      if (
        typeof groups !== "number" || !Number.isInteger(groups)
        || groups < 0 || typeof words !== "number"
        || !Number.isInteger(words) || words < 0
      ) {
        fail("fact_invalid", "seo structure syllable histogram row");
      }
      const adjusted = groups - (endsE === true && groups > 1 ? 1 : 0);
      syllables += words * Math.max(adjusted, 1);
    }
    flesch = pyRoundStr(
      206.835 - 1.015 * (enWords / sentences)
        - 84.6 * (syllables / enWords),
      1,
    );
    if (Number(flesch) < 30) flag("readability_hard");
  }
  const avgSentence = sentences
    ? pyRoundStr(wordCount / sentences, 1)
    : "0.0";
  if (Number(avgSentence) > 40) flag("sentences_too_long");

  return {
    outcome: "ok",
    title_length: titleLength,
    meta_length: metaLength,
    word_count: wordCount,
    en_words: enWords,
    cjk_chars: cjkChars,
    headings,
    paragraphs,
    keywords,
    readability: {
      flesch,
      avg_sentence_length: avgSentence,
      sentences,
    },
    issues,
    score: Math.max(0, 100 - 12 * issues.length),
  };
}

export interface SeoStructureRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchSeoStructure(
  request: SeoStructureRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.seo_space_id);
  switch (request.method) {
    case "analyze":
      return analyze(params);
    case "validate_space":
      return validateSpace(params);
    default:
      return fail(
        "unknown_method",
        `unknown seo structure method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SeoStructureRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSeoStructure(request),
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
