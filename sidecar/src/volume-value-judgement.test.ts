import assert from "node:assert/strict";
import test from "node:test";
import { VolumeValueCoreError, dispatchVolumeValue }
  from "./volume-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchVolumeValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const f = (value: string) => ({ kind: "float", value });
const bad = { kind: "bool", value: null };

test("clamped amplitude verdicts", () => {
  const d = { default: f("0.0") };
  assert.deepEqual(call("clamped_amplitude",
    { value: v("0.5"), ...d }), { volume: "0.5" });
  assert.deepEqual(call("clamped_amplitude",
    { value: v("2.0"), ...d }), { volume: "1" });
  assert.deepEqual(call("clamped_amplitude",
    { value: v("-2.0"), ...d }), { volume: "-1" });
  assert.deepEqual(call("clamped_amplitude",
    { value: v("nan"), ...d }), { volume: "0" });
  assert.deepEqual(call("clamped_amplitude",
    { value: v("inf"), ...d }), { volume: "0" });
  assert.deepEqual(call("clamped_amplitude",
    { value: bad, ...d }), { volume: "0" });
});

test("volume or default verdicts", () => {
  const d = { default: f("0.5"), low: f("0.0"), high: f("1.0") };
  assert.deepEqual(call("volume_or_default",
    { value: v("0.8"), ...d }), { volume: "0.8" });
  // Explicit mute is preserved.
  assert.deepEqual(call("volume_or_default",
    { value: v("0.0"), ...d }), { volume: "0" });
  assert.deepEqual(call("volume_or_default",
    { value: v("1.5"), ...d }), { volume: "0.5" });
  assert.deepEqual(call("volume_or_default",
    { value: v("nan"), ...d }), { volume: "0.5" });
  assert.deepEqual(call("volume_or_default",
    { value: bad, ...d }), { volume: "0.5" });
});

test("rms verdicts", () => {
  assert.deepEqual(call("rms", { samples: [] }),
    { volume: "0" });
  assert.deepEqual(call("rms",
    { samples: [v("1.0"), v("-1.0")] }), { volume: "1" });
  assert.deepEqual(call("rms",
    { samples: [v("0.5"), v("nan")] }), { volume: "0" });
  assert.deepEqual(call("rms",
    { samples: [v("0.5"), bad] }), { volume: "0" });
  // Huge amplitudes scale, never overflow to Inf.
  assert.deepEqual(call("rms",
    { samples: [v("1e+308"), v("1e+308")] }),
    { volume: "1e+308" });
  assert.deepEqual(call("rms",
    { samples: [v("1e-308"), v("1e-308")] }),
    { volume: "1e-308" });
});

test("refusals", () => {
  assert.throws(() => call("bounded",
    { value: v("1.0") }), VolumeValueCoreError);
  assert.throws(() => dispatchVolumeValue(
    { space_id: "", method: "rms",
      params: { samples: [] } }),
    VolumeValueCoreError);
  assert.throws(() => call("rms",
    { samples: [{ kind: "bogus", value: null }] }),
    VolumeValueCoreError);
  assert.throws(() => call("clamped_amplitude",
    { value: bad, default: { kind: "invalid", value: null } }),
    VolumeValueCoreError);
});
