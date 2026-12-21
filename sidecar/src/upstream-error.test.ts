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
  assert.deepEqual(call(withHits({ context: true, quota: true })), {
    source: "judged",
    kind: "context_length_exceeded",
  });
  assert.deepEqual(call(withHits({ quota: true })), {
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
      call(withComparisons({ [name]: { value: true } })),
      { source: "judged", kind },
      name,
    );
  }
  assert.deepEqual(call(facts()), {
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
    call(merge({ eq_400: { value: true } }, { model_missing: true })),
    { source: "judged", kind: "model_not_found" },
  );
  assert.deepEqual(
    call(merge({ in_401_403: { value: true } }, { revoked: true })),
    { source: "judged", kind: "key_revoked" },
  );
  assert.deepEqual(
    call(merge({ eq_404: { value: true } }, { model_missing: true })),
    { source: "judged", kind: "model_not_found" },
  );
  const fake200 = { in_none_200: { value: true } };
  assert.deepEqual(call(merge(fake200, { html: true, rate: true })), {
    source: "judged",
    kind: "redirect_blocked",
  });
  assert.deepEqual(call(merge(fake200, { rate: true, revoked: true })), {
    source: "judged",
    kind: "rate_limited",
  });
  assert.deepEqual(
    call(merge(fake200, { revoked: true, invalid_key: true })),
    { source: "judged", kind: "key_revoked" },
  );
  assert.deepEqual(
    call(merge(fake200, { invalid_key: true, model_missing: true })),
    { source: "judged", kind: "invalid_key" },
  );
  assert.deepEqual(call(merge(fake200, { model_missing: true })), {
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
    call({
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
