import assert from "node:assert/strict";
import test from "node:test";
import { PitchValueCoreError, dispatchPitchValue }
  from "./pitch-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchPitchValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const bad = { kind: "bool", value: null };

test("midi pitch verdicts", () => {
  assert.deepEqual(call("midi_pitch", { value: v("0") }),
    { pitch: "0" });
  assert.deepEqual(call("midi_pitch", { value: v("127") }),
    { pitch: "127" });
  for (const raw of ["-1", "128", "200",
    "99999999999999999999999999"]) {
    assert.deepEqual(call("midi_pitch", { value: v(raw) }),
      { pitch: null });
  }
  assert.deepEqual(call("midi_pitch", { value: bad }),
    { pitch: null });
});

test("semitones verdicts", () => {
  assert.deepEqual(call("semitones", { value: v("-127") }),
    { pitch: "-127" });
  assert.deepEqual(call("semitones", { value: v("127") }),
    { pitch: "127" });
  for (const raw of ["-128", "128"]) {
    assert.deepEqual(call("semitones", { value: v(raw) }),
      { pitch: null });
  }
  assert.deepEqual(call("semitones", { value: bad }),
    { pitch: null });
});

test("transposed pitch verdicts", () => {
  const t = (pitch: unknown, semitones: unknown) =>
    call("transposed_pitch", { pitch, semitones });
  assert.deepEqual(t(v("60"), v("12")), { pitch: "72" });
  assert.deepEqual(t(v("60"), v("100")), { pitch: null });
  // Malformed pitch byte never rewrites to valid.
  assert.deepEqual(t(v("200"), v("-100")), { pitch: null });
  assert.deepEqual(t(v("60"), bad), { pitch: null });
});

test("refusals", () => {
  assert.throws(() => call("bounded",
    { value: v("60") }), PitchValueCoreError);
  assert.throws(() => dispatchPitchValue(
    { space_id: "", method: "midi_pitch",
      params: { value: v("60") } }),
    PitchValueCoreError);
  assert.throws(() => call("midi_pitch",
    { value: { kind: "bogus", value: null } }),
    PitchValueCoreError);
  assert.throws(() => call("midi_pitch",
    { value: v("60.0") }), PitchValueCoreError);
});
