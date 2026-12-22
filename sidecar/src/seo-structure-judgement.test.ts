import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSeoStructure } from "./seo-structure-judgement.ts";

function analyze(params: Record<string, unknown>) {
  return dispatchSeoStructure({
    space_id: "global_legacy",
    method: "analyze",
    params,
  });
}

function facts(over: Record<string, unknown> = {}) {
  return {
    space_present: true,
    body_present: true,
    title_length: 24,
    meta_length: 60,
    headings: { h1: 1, h2: 2, h3: 0 },
    en_words: 320,
    cjk_chars: 0,
    paragraphs: 4,
    keywords: [],
    sentences: 16,
    syllable_hist: [[1, false, 320]],
    ...over,
  };
}

test("clean article scores 100 with no issues", () => {
  const r = analyze(facts());
  assert.equal(r.outcome, "ok");
  assert.equal(r.score, 100);
  assert.deepEqual(r.issues, []);
  assert.equal(r.word_count, 320);
});

test("space and body presence decide first in old order", () => {
  assert.equal(
    analyze(facts({ space_present: false, body_present: false })).code,
    "space_missing",
  );
  assert.equal(
    analyze(facts({ body_present: false })).code,
    "body_empty",
  );
});

test("title meta heading and length bands flag in old order", () => {
  const r = analyze(facts({
    title_length: 5,
    meta_length: 0,
    headings: { h1: 0, h2: 0, h3: 0 },
    en_words: 10,
    syllable_hist: [[1, false, 10]],
  }));
  assert.deepEqual(
    (r.issues as Array<{ code: string }>).map((i) => i.code),
    ["title_too_short", "meta_missing", "no_h1", "no_h2",
     "body_too_short"],
  );
  assert.equal(r.score, 40);
});

test("keyword density stuffing and title position", () => {
  const r = analyze(facts({
    keywords: [{
      present: true, count: 20, phrase_words: 2,
      in_title: false, in_first_paragraph: true,
    }],
  }));
  const kw = (r.keywords as Array<Record<string, unknown>>)[0];
  assert.equal(kw.density_pct, "12.50");
  assert.deepEqual(
    (r.issues as Array<{ code: string }>).map((i) => i.code),
    ["keyword_stuffing", "keyword_not_in_title"],
  );
});

test("readability flags and python rounding", () => {
  const r = analyze(facts({
    en_words: 100,
    sentences: 1,
    syllable_hist: [[3, false, 100]],
  }));
  const read = r.readability as Record<string, unknown>;
  assert.equal(read.flesch, "-148.5");
  assert.deepEqual(
    (r.issues as Array<{ code: string }>).map((i) => i.code),
    ["body_too_short", "readability_hard", "sentences_too_long"],
  );
});

test("validate_space and space claim guard", () => {
  assert.deepEqual(
    dispatchSeoStructure({
      space_id: "global_legacy",
      method: "validate_space",
      params: { space_present: true },
    }),
    { outcome: "ok" },
  );
  assert.equal(
    dispatchSeoStructure({
      space_id: "global_legacy",
      method: "validate_space",
      params: { space_present: false },
    }).code,
    "space_missing",
  );
  assert.throws(
    () => analyze(facts({ seo_space_id: "other" })),
    /space/,
  );
  assert.throws(
    () => dispatchSeoStructure({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    /unknown seo structure/,
  );
});
