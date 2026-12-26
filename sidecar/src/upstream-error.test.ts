import assert from "node:assert/strict";
import test from "node:test";
import { dispatchUpstreamError } from "./upstream-error.ts";

function facts(over: Record<string, unknown> = {}): Record<string, unknown> {
  const outcome = (value: boolean) => ({ value });
  return {
    existing_present: false,
    hits: {
      context: false,
      quota: false,
      model_missing: false,
      revoked: false,
      rate: false,
      invalid_key: false,
      html: false,
    },
    comparisons: {
      eq_402: outcome(false),
      eq_407: outcome(false),
      range_redirect: outcome(false),
      range_server: outcome(false),
      eq_400: outcome(false),
      in_401_403: outcome(false),
      eq_404: outcome(false),
      eq_429: outcome(false),
      in_none_200: outcome(false),
    },
    ...over,
  };
}

function kindOf(params: Record<string, unknown>) {
  const v = call(params);
  return { source: v.source, kind: v.kind };
}

function call(params: Record<string, unknown>) {
  return dispatchUpstreamError({
    space_id: "global_legacy",
    method: "classify",
    params,
  }) as Record<string, unknown>;
}

function withHits(hits: Record<string, boolean>) {
  const base = facts();
  return { ...base, hits: { ...(base.hits as object), ...hits } };
}

function withComparisons(comparisons: Record<string, unknown>) {
  const base = facts();
  return {
    ...base,
    comparisons: { ...(base.comparisons as object), ...comparisons },
  };
}

test("existing label wins before any other fact", () => {
  assert.deepEqual(call(facts({ existing_present: true })), {
    source: "existing",
  });
});

test("context and quota keyword hits precede status branches", () => {
  assert.deepEqual(kindOf(withHits({ context: true, quota: true })), {
    source: "judged",
    kind: "context_length_exceeded",
  });
  assert.deepEqual(kindOf(withHits({ quota: true })), {
    source: "judged",
    kind: "quota_exhausted",
  });
});

test("status priority chain", () => {
  const cases: Array<[string, string]> = [
    ["eq_402", "quota_exhausted"],
    ["eq_407", "proxy_auth"],
    ["range_redirect", "redirect_blocked"],
    ["range_server", "server_error"],
    ["eq_400", "bad_request"],
    ["in_401_403", "invalid_key"],
    ["eq_404", "endpoint_not_found"],
    ["eq_429", "rate_limited"],
  ];
  for (const [name, kind] of cases) {
    assert.deepEqual(
      kindOf(withComparisons({ [name]: { value: true } })),
      { source: "judged", kind },
      name,
    );
  }
  assert.deepEqual(kindOf(facts()), {
    source: "judged",
    kind: "upstream_error",
  });
});

test("keyword sub-branches inside status and fake-200 branches", () => {
  const merge = (
    comparisons: Record<string, unknown>,
    hits: Record<string, boolean>,
  ) => {
    const base = withComparisons(comparisons);
    return { ...base, hits: { ...(base.hits as object), ...hits } };
  };
  assert.deepEqual(
    kindOf(merge({ eq_400: { value: true } }, { model_missing: true })),
    { source: "judged", kind: "model_not_found" },
  );
  assert.deepEqual(
    kindOf(merge({ in_401_403: { value: true } }, { revoked: true })),
    { source: "judged", kind: "key_revoked" },
  );
  assert.deepEqual(
    kindOf(merge({ eq_404: { value: true } }, { model_missing: true })),
    { source: "judged", kind: "model_not_found" },
  );
  const fake200 = { in_none_200: { value: true } };
  assert.deepEqual(kindOf(merge(fake200, { html: true, rate: true })), {
    source: "judged",
    kind: "redirect_blocked",
  });
  assert.deepEqual(kindOf(merge(fake200, { rate: true, revoked: true })), {
    source: "judged",
    kind: "rate_limited",
  });
  assert.deepEqual(
    kindOf(merge(fake200, { revoked: true, invalid_key: true })),
    { source: "judged", kind: "key_revoked" },
  );
  assert.deepEqual(
    kindOf(merge(fake200, { invalid_key: true, model_missing: true })),
    { source: "judged", kind: "invalid_key" },
  );
  assert.deepEqual(kindOf(merge(fake200, { model_missing: true })), {
    source: "judged",
    kind: "model_not_found",
  });
});

test("comparison error replays only when the chain reaches it", () => {
  const errored = withComparisons({ eq_402: { error: true } });
  assert.deepEqual(call(errored), {
    source: "error",
    fact: "eq_402",
  });
  // Context hit returns first, exactly like the deleted Python chain:
  // the eq_402 comparison was never evaluated there.
  const base = withHits({ context: true });
  assert.deepEqual(
    kindOf({
      ...base,
      comparisons: {
        ...(base.comparisons as object),
        eq_402: { error: true },
      },
    }),
    { source: "judged", kind: "context_length_exceeded" },
  );
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () => call({ ...facts(), space_id: "other-space" }),
    (error: unknown) =>
      (error as { reason: string }).reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchUpstreamError({
        space_id: "global_legacy",
        method: "bogus",
        params: facts(),
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchUpstreamError({
        space_id: " ",
        method: "classify",
        params: facts(),
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "space_missing",
  );
});

test("hermes expansion: billing vs rate, waf/region, policy, overloaded", () => {
  const merge = (
    comparisons: Record<string, unknown>,
    hits: Record<string, boolean>,
  ) => {
    const base = withComparisons(comparisons);
    return { ...base, hits: { ...(base.hits as object), ...hits } };
  };
  // soft quota + transient signal = throttling, not billing
  let v = call(withHits({ quota: true, usage_transient: true }));
  assert.equal(v.kind, "rate_limited");
  assert.equal(v.reason, "rate_limit");
  // hard billing never downgrades even with transient wording
  v = call(withHits({ quota: true, usage_transient: true, billing_hard: true }));
  assert.equal(v.kind, "quota_exhausted");
  assert.equal(v.reason, "billing");
  assert.equal((v.hints as Record<string, unknown>).should_rotate_credential, true);
  // 403 WAF / region: key healthy, never rotate
  for (const [hitName, reason] of [
    ["upstream_blocked", "upstream_blocked"],
    ["region_blocked", "region_blocked"],
  ] as const) {
    v = call(merge({ in_401_403: { value: true } }, { [hitName]: true }));
    assert.equal(v.reason, reason);
    assert.equal((v.hints as Record<string, unknown>).should_rotate_credential, false);
    assert.equal((v.hints as Record<string, unknown>).should_fallback, true);
  }
  // content policy: no retry unchanged, no rotate
  v = call(merge({ eq_400: { value: true } }, { content_policy: true }));
  assert.equal(v.reason, "content_policy_blocked");
  assert.equal((v.hints as Record<string, unknown>).retryable, false);
  // overloaded 503/529 and 429: back off same key
  v = call(merge({ range_server: { value: true } }, { overloaded: true }));
  assert.equal(v.reason, "overloaded");
  assert.equal((v.hints as Record<string, unknown>).should_rotate_credential, false);
  v = call(merge({ eq_429: { value: true } }, { upstream_rate: true }));
  assert.equal(v.reason, "upstream_rate_limit");
  assert.equal((v.hints as Record<string, unknown>).should_rotate_credential, false);
  // ssl fail-fast, image split, payload 413, entitlement, timeout
  v = call(withHits({ ssl_cert: true }));
  assert.equal(v.reason, "ssl_cert_verification");
  assert.equal((v.hints as Record<string, unknown>).retryable, false);
  v = call(merge({ eq_400: { value: true } }, { image_corrupt: true }));
  assert.equal(v.reason, "image_corrupt");
  v = call(merge({ eq_400: { value: true } }, { image_too_large: true }));
  assert.equal(v.reason, "image_too_large");
  assert.equal((v.hints as Record<string, unknown>).should_compress, true);
  v = call(withComparisons({ eq_413: { value: true } }));
  assert.equal(v.kind, "payload_too_large");
  v = call(merge({ in_401_403: { value: true } }, { model_entitlement: true }));
  assert.equal(v.reason, "model_entitlement");
  v = call(merge({ in_none_200: { value: true } }, { timeout: true }));
  assert.equal(v.kind, "timeout");
});
