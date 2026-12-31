import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";
import { BoolValueCoreError, dispatchBoolValue }
  from "./bool-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchBoolValue(
    { space_id: "global_legacy", method, params });
}
const h = (w: string) => createHash("sha256")
  .update(w, "utf8").digest("hex");
const word = (w: string) => ({ kind: "word", value: h(w) });

test("bool verdicts", () => {
  assert.deepEqual(call("parse_bool",
    { value: { kind: "bool", value: true } }),
    { parsed: true });
  assert.deepEqual(call("parse_bool",
    { value: { kind: "number", value: "1.0" } }),
    { parsed: true });
  assert.deepEqual(call("parse_bool",
    { value: { kind: "number", value: "0.0" } }),
    { parsed: false });
  assert.deepEqual(call("parse_bool",
    { value: { kind: "number", value: "2.0" } }),
    { parsed: null });
  assert.deepEqual(call("parse_bool",
    { value: { kind: "number", value: "nan" } }),
    { parsed: null });
  assert.deepEqual(call("parse_bool",
    { value: word("true") }), { parsed: true });
  // The trap word itself.
  assert.deepEqual(call("parse_bool",
    { value: word("false") }), { parsed: false });
  assert.deepEqual(call("parse_bool",
    { value: word("maybe") }), { parsed: null });
  assert.deepEqual(call("parse_bool",
    { value: { kind: "none", value: null } }),
    { parsed: null });
  assert.deepEqual(call("parse_bool",
    { value: { kind: "invalid", value: null } }),
    { parsed: null });
});

test("refusals", () => {
  assert.throws(() => call("bounded",
    { value: word("true") }), BoolValueCoreError);
  assert.throws(() => dispatchBoolValue(
    { space_id: "", method: "parse_bool",
      params: { value: word("true") } }),
    BoolValueCoreError);
  assert.throws(() => call("parse_bool",
    { value: { kind: "word", value: "true" } }),
    BoolValueCoreError);
  assert.throws(() => call("parse_bool",
    { value: { kind: "bogus", value: null } }),
    BoolValueCoreError);
});
