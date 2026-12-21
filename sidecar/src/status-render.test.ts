import assert from "node:assert/strict";
import test from "node:test";

import {
  StatusRenderCoreError,
  dispatchStatusRender,
} from "./status-render.ts";

const call = (params: Record<string, unknown>) =>
  dispatchStatusRender({
    space_id: "global_legacy",
    method: "render",
    params,
  }) as any;

const base = (over: Record<string, unknown> = {}) => ({
  uptime: { state: "value", value: 90061.9, special: null },
  gateway_uptime: { state: "value", value: 61, special: null },
  gateway_status: "alive",
  runners_status: "alive",
  queue_status: "ok",
  backup_status: "ok",
  disk_status: "degraded",
  rate_status: "ok",
  death_status: "unknown",
  backup_timestamp_text_present: false,
  backup_encrypted: true,
  unknown_fields_present: true,
  ...over,
});

test("render: section modes keep gateway asymmetry", () => {
  const out = call(base());
  assert.equal(out.gateway_mode, "known");
  assert.equal(out.runners_mode, "known");
  assert.equal(out.death_mode, "unknown");
  assert.equal(out.backup_time_source, "epoch");
  assert.equal(out.encrypted_label, true);
  assert.equal(out.unknown_fields_present, true);
  const other = call(base({ gateway_status: "ok", runners_status: "other" }));
  assert.equal(other.gateway_mode, "unknown");
  assert.equal(other.runners_mode, "known");
});

test("render: uptime divmod tiers incl. negative floor quirk", () => {
  const out = call(base());
  assert.deepEqual(out.uptime, {
    state: "ok", tier: "days", days: "1", hours: "1",
    minutes: "1", secs: "1", error_kind: null,
  });
  assert.equal(out.gateway_uptime.tier, "minutes");
  const neg = call(base({
    uptime: { state: "value", value: -1, special: null },
  }));
  assert.deepEqual(
    [neg.uptime.tier, neg.uptime.days, neg.uptime.hours, neg.uptime.minutes],
    ["days", "-1", "23", "59"],
  );
  const bad = call(base({ uptime: { state: "error", value: null, special: null } }));
  assert.equal(bad.uptime.state, "unknown");
  const inf = call(base({
    uptime: { state: "value", value: null, special: "inf" },
  }));
  assert.equal(inf.uptime.error_kind, "overflow");
  const nan = call(base({
    uptime: { state: "value", value: null, special: "nan" },
  }));
  assert.equal(nan.uptime.error_kind, "value");
});

test("render: gateway uptime error only when gateway known", () => {
  const hidden = call(base({
    gateway_status: "stopped",
    gateway_uptime: { state: "value", value: null, special: "inf" },
  }));
  assert.equal(hidden.gateway_uptime.error_kind, null);
  const shown = call(base({
    gateway_uptime: { state: "value", value: null, special: "inf" },
  }));
  assert.equal(shown.gateway_uptime.error_kind, "overflow");
});

test("space claim mismatch refused", () => {
  assert.throws(
    () => call(base({ space_id: "other-space" })),
    StatusRenderCoreError,
  );
});
