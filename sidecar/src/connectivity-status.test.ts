import assert from "node:assert/strict";
import test from "node:test";

import {
  ConnectivityStatusCoreError,
  dispatchConnectivityStatus,
} from "./connectivity-status.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchConnectivityStatus({
    space_id: "global_legacy",
    method,
    params,
  }) as any;
const num = (value: number | null, kind = "finite") => ({ kind, value });

test("probe: online/offline/failed shaping and latency truncation", () => {
  assert.deepEqual(
    call("probe", {
      has_probe: true,
      outcome: { kind: "ok", truthy: true },
      elapsed_ms: num(12.9),
    }),
    {
      online: true,
      method: "injected",
      detail_kind: "reachable",
      latency_ms: 12,
      error: null,
    },
  );
  const off = call("probe", {
    has_probe: false,
    outcome: { kind: "ok", truthy: false },
    elapsed_ms: num(-1.9),
  });
  assert.equal(off.online, false);
  assert.equal(off.method, "tcp");
  assert.equal(off.detail_kind, "unreachable");
  assert.equal(off.latency_ms, -1);
  const failed = call("probe", {
    has_probe: true,
    outcome: { kind: "error", truthy: false },
    elapsed_ms: num(3.2),
  });
  assert.equal(failed.online, false);
  assert.equal(failed.detail_kind, "failed");
});

test("probe: non-finite elapsed is the old int() error", () => {
  for (const [kind, error] of [
    ["inf", "OverflowError"],
    ["-inf", "OverflowError"],
    ["nan", "ValueError"],
  ] as const) {
    const out = call("probe", {
      has_probe: true,
      outcome: { kind: "ok", truthy: true },
      elapsed_ms: num(null, kind),
    });
    assert.equal(out.error, error);
    assert.equal(out.latency_ms, null);
  }
});

test("cache: force/missing/stale re-probe, fresh cache kept, NaN stale", () => {
  const base = { force: false, has_last: true, age: num(5), max_age: num(30) };
  assert.equal(call("cache", base).use_cache, true);
  assert.equal(call("cache", { ...base, force: true }).use_cache, false);
  assert.equal(call("cache", { ...base, has_last: false }).use_cache, false);
  assert.equal(call("cache", { ...base, age: num(30) }).use_cache, false);
  assert.equal(
    call("cache", { ...base, age: num(null, "nan") }).use_cache,
    false,
  );
  assert.equal(
    call("cache", { ...base, max_age: num(null, "inf") }).use_cache,
    true,
  );
});

test("target: host fallback, port fallback only on ValueError", () => {
  assert.deepEqual(
    call("target", {
      host_truthy: false,
      port: { truthy: false, value: null, error: null },
    }),
    { host_from: "default", port: "443", error: null },
  );
  assert.deepEqual(
    call("target", {
      host_truthy: true,
      port: { truthy: true, value: "8443", error: null },
    }),
    { host_from: "env", port: "8443", error: null },
  );
  assert.equal(
    call("target", {
      host_truthy: true,
      port: { truthy: true, value: null, error: "ValueError" },
    }).port,
    "443",
  );
  assert.equal(
    call("target", {
      host_truthy: true,
      port: { truthy: true, value: null, error: "TypeError" },
    }).error,
    "TypeError",
  );
});

test("space guard: missing envelope and claimed mismatch refused", () => {
  assert.throws(
    () =>
      dispatchConnectivityStatus({ space_id: "", method: "cache", params: {} }),
    ConnectivityStatusCoreError,
  );
  assert.throws(
    () => call("cache", { space_id: "other-space" }),
    ConnectivityStatusCoreError,
  );
  assert.throws(() => call("nope", {}), ConnectivityStatusCoreError);
});
