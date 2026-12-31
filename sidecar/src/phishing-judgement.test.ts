import assert from "node:assert/strict";
import test from "node:test";

import {
  PhishingCoreError,
  dispatchPhishing,
} from "./phishing-judgement.ts";

function call(
  method: string,
  params: Record<string, unknown> = {},
) {
  return dispatchPhishing({
    space_id: "global_legacy",
    method,
    params,
  });
}

function brands(
  overrides: Record<number, Record<string, unknown>> = {},
) {
  return Array.from({ length: 11 }, (_, i) => ({
    official: false,
    contains: false,
    brand_len: 6,
    min_dist: null,
    ...(overrides[i] ?? {}),
  }));
}

function urlFacts(overrides: Record<string, unknown> = {}) {
  return {
    is_str: true,
    strip_empty: false,
    parse_error: false,
    scheme_kind: "https",
    host_present: true,
    host_has_dot: true,
    host_is_localhost: false,
    userinfo: false,
    ip_host: false,
    punycode: false,
    shortener: false,
    plain_http: false,
    label_count: 2,
    brands: brands(),
    credential_param: false,
    is_known: false,
    ...overrides,
  };
}

test("space guard and unknown method refuse", () => {
  assert.throws(
    () => call("assess_url", { space_id: "other" }),
    PhishingCoreError);
  assert.throws(() => call("nope", {}), PhishingCoreError);
});

test("fail-closed early blocks", () => {
  assert.deepEqual(
    call("assess_url", urlFacts({ is_str: false })),
    {
      verdict: "block", score: 100, host_kind: "none",
      with_registrable: false,
      reasons: [{ code: "empty_or_non_string_url" }],
    });
  assert.deepEqual(
    call("assess_url", urlFacts({ scheme_kind: "other" })).reasons,
    [{ code: "non_http_scheme" }]);
  assert.deepEqual(
    call("assess_url", urlFacts({ host_has_dot: false })).host_kind,
    "host_or_none");
});

test("scoring, brand break and known cap", () => {
  const lookalike = call("assess_url", urlFacts({
    brands: brands({ 0: { contains: true } }),
  }));
  assert.equal(lookalike.verdict, "block");
  assert.deepEqual(lookalike.reasons,
    [{ code: "brand_lookalike", brand_index: 0 }]);
  const typosquat = call("assess_url", urlFacts({
    brands: brands({ 0: { min_dist: 1 } }),
  }));
  assert.deepEqual(typosquat.reasons,
    [{ code: "brand_typosquat", brand_index: 0 }]);
  const knownWeak = call("assess_url", urlFacts({
    shortener: true, plain_http: true, is_known: true,
  }));
  assert.equal(knownWeak.score, 10);
  assert.equal(knownWeak.verdict, "allow");
  const knownHard = call("assess_url", urlFacts({
    userinfo: true, is_known: true,
  }));
  assert.equal(knownHard.score, 60);
  assert.equal(knownHard.verdict, "block");
});

test("text combination verdicts", () => {
  assert.deepEqual(
    call("assess_text", { is_str: false, strip_empty: false }),
    { verdict: "allow", score: 0, reasons: [], urls: [] });
  const combined = call("assess_text", {
    is_str: true,
    strip_empty: false,
    urls: [urlFacts({ shortener: true })],
    urgency: true,
    credential: true,
    sender_present: true,
    sender_eq: [false],
  });
  assert.equal(combined.score, 25 + 15 + 20 + 20 + 15);
  assert.equal(combined.verdict, "block");
  assert.deepEqual(combined.reasons, [
    "urgency_language",
    "credential_request",
    "urgency_plus_credential_plus_link",
    "sender_link_domain_mismatch",
  ]);
});
