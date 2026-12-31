import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";
import { TimbreValueCoreError, dispatchTimbreValue }
  from "./timbre-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchTimbreValue(
    { space_id: "global_legacy", method, params });
}
const name = (s: string) => ({
  kind: "name",
  value: createHash("sha256").update(s).digest("hex"),
});
const blank = { kind: "blank", value: null };
const bad = { kind: "invalid", value: null };
const v = (value: string) => ({ kind: "value", value });

test("cloud voice verdicts", () => {
  assert.deepEqual(call("cloud_voice",
    { requested: name("nova"), configured: name("echo") }),
    { voice: "nova" });
  assert.deepEqual(call("cloud_voice",
    { requested: name("zm_010"), configured: name("echo") }),
    { voice: "echo" });
  assert.deepEqual(call("cloud_voice",
    { requested: blank, configured: bad }),
    { voice: "alloy" });
  assert.deepEqual(call("cloud_voice",
    { requested: bad, configured: name("verse") }),
    { voice: "verse" });
});

test("voice name verdicts", () => {
  assert.deepEqual(call("voice_name", { value: name("zm_010") }),
    { present: true });
  assert.deepEqual(call("voice_name", { value: blank }),
    { present: false });
  assert.deepEqual(call("voice_name", { value: bad }),
    { present: false });
});

test("program verdicts", () => {
  assert.deepEqual(call("program", { value: v("0") }),
    { program: "0" });
  assert.deepEqual(call("program", { value: v("127") }),
    { program: "127" });
  for (const raw of ["-1", "128",
    "99999999999999999999999999"]) {
    assert.deepEqual(call("program", { value: v(raw) }),
      { program: null });
  }
  assert.deepEqual(call("program",
    { value: { kind: "bool", value: null } }),
    { program: null });
});

test("refusals", () => {
  assert.throws(() => call("bounded",
    { value: v("5") }), TimbreValueCoreError);
  assert.throws(() => dispatchTimbreValue(
    { space_id: "", method: "program",
      params: { value: v("5") } }),
    TimbreValueCoreError);
  assert.throws(() => call("program",
    { value: { kind: "bogus", value: null } }),
    TimbreValueCoreError);
  assert.throws(() => call("cloud_voice",
    { requested: { kind: "name", value: "nova" },
      configured: blank }),
    TimbreValueCoreError);
});
