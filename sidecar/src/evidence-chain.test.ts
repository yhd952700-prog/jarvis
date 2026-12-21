import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchEvidenceChain,
  EvidenceChainCoreError,
} from "./evidence-chain.ts";

const judge = (params: Record<string, unknown>) =>
  dispatchEvidenceChain({
    space_id: "global_legacy",
    method: "judge",
    params,
  }) as any;

const src = (valid: boolean, stance = "supports", contains = false) => ({
  valid,
  stance,
  excerpt_contains_value: contains,
});

test("tier classification quirks preserved", () => {
  const out = judge({
    sources: [
      { host: "arxiv.org", provider: "" },
      { host: "www.gov.uk", provider: "" },
      { host: "science.nasa.gov", provider: "" },
      { host: "en.wikipedia.org", provider: "" },
      { host: "wikipedia.org", provider: "" },
      { host: "github.com", provider: "" },
      { host: "user.github.io", provider: "" },
      { host: "example.com", provider: "" },
      { host: "", provider: "" },
      { host: "example.com", provider: "openalex" },
      { host: "sub.doi.org", provider: "" },
      { host: "x.ac.uk", provider: "" },
    ],
    claims: [],
  });
  assert.deepEqual(out.tiers, [
    "authoritative", "secondary", "primary", "secondary",
    "secondary", "community", "community", "secondary",
    "unknown", "authoritative", "authoritative", "primary",
  ]);
  assert.equal(out.run_status, "not_found");
});

test("guard: no valid evidence and value missing downgrade", () => {
  const out = judge({
    sources: [],
    claims: [
      { topic_code: 0, has_value: true, value_code: 0, value_rank: 0,
        sources: [] },
      { topic_code: 0, has_value: true, value_code: 1, value_rank: 1,
        sources: [src(true, "supports", false)] },
      { topic_code: 0, has_value: false, value_code: -1, value_rank: 0,
        sources: [src(true, "contradicts", true)] },
    ],
  });
  assert.deepEqual(out.claims.map((c: any) => c.status),
    ["not_found", "not_found", "not_found"]);
  assert.deepEqual(out.claims.map((c: any) => c.guard_kind),
    ["no_valid_evidence", "value_not_in_excerpt", "no_valid_evidence"]);
  assert.equal(out.run_status, "not_found");
  assert.equal(out.counts.not_found, 3);
});

test("conflict side by side, values sorted by rank", () => {
  const out = judge({
    sources: [],
    claims: [
      { topic_code: 0, has_value: true, value_code: 0, value_rank: 1,
        sources: [src(true, "supports", true)] },
      { topic_code: 0, has_value: true, value_code: 1, value_rank: 0,
        sources: [src(true, "supports", true)] },
      { topic_code: 1, has_value: true, value_code: 2, value_rank: 2,
        sources: [src(true, "supports", true)] },
    ],
  });
  assert.deepEqual(out.claims.map((c: any) => c.status),
    ["conflict", "conflict", "supported"]);
  assert.equal(out.conflicts.length, 1);
  assert.deepEqual(
    out.conflicts[0].values.map((v: any) => v.value_code), [1, 0]);
  assert.equal(out.run_status, "conflict");
});

test("all supported and partial unverified run status", () => {
  const ok = judge({
    sources: [],
    claims: [{ topic_code: 0, has_value: false, value_code: -1,
      value_rank: 0, sources: [src(true)] }],
  });
  assert.equal(ok.run_status, "supported");
  assert.equal(ok.run_reason, "");
  const partial = judge({
    sources: [],
    claims: [
      { topic_code: 0, has_value: false, value_code: -1, value_rank: 0,
        sources: [src(true)] },
      { topic_code: 0, has_value: false, value_code: -1, value_rank: 0,
        sources: [] },
    ],
  });
  assert.equal(partial.run_status, "unverified");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchEvidenceChain({
      space_id: "global_legacy", method: "judge",
      params: { space_id: "other" },
    }),
    EvidenceChainCoreError,
  );
  assert.throws(
    () => dispatchEvidenceChain({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    EvidenceChainCoreError,
  );
});
