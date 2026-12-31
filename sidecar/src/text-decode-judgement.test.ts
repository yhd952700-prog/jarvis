import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchTextDecode,
} from "./text-decode-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchTextDecode({
    space_id: "global_legacy", method: "text_decode", params,
  });
}

test("empty and bom gates", () => {
  assert.deepEqual(
    call({ phase: "empty", empty: true }),
    { action: "return_empty" });
  assert.deepEqual(
    call({ phase: "empty", empty: false }),
    { action: "next_bom" });
  assert.deepEqual(
    call({ phase: "empty", empty: null,
           error_source: "empty_probe" }),
    { action: "raise", source: "empty_probe" });
  assert.deepEqual(
    call({ phase: "bom", bom_le: true, bom_be: null }),
    { action: "bom_decode" });
  assert.deepEqual(
    call({ phase: "bom", bom_le: false, bom_be: true }),
    { action: "bom_decode" });
  assert.deepEqual(
    call({ phase: "bom", bom_le: false, bom_be: false }),
    { action: "next_utf8" });
});

test("decode stage fallthrough kinds", () => {
  assert.deepEqual(
    call({ phase: "bom_decode", ok: true }),
    { action: "return_text" });
  assert.deepEqual(
    call({ phase: "bom_decode", ok: false,
           error_kind: "unicode", error_source: "bom_decode" }),
    { action: "refuse_utf16", source: "bom_decode" });
  assert.deepEqual(
    call({ phase: "bom_decode", ok: false,
           error_kind: "other", error_source: "bom_decode" }),
    { action: "raise", source: "bom_decode" });
  assert.deepEqual(
    call({ phase: "utf8", ok: false,
           error_kind: "unicode", error_source: "utf8" }),
    { action: "next_detect_gate" });
  assert.deepEqual(
    call({ phase: "utf8", ok: false,
           error_kind: "lookup", error_source: "utf8" }),
    { action: "raise", source: "utf8" });
  assert.deepEqual(
    call({ phase: "detect_decode", ok: false,
           error_kind: "lookup", error_source: "detect_decode" }),
    { action: "next_gb18030" });
  assert.deepEqual(
    call({ phase: "gb18030", ok: false,
           error_kind: "unicode", error_source: "gb18030" }),
    { action: "refuse_unrecognized", source: "gb18030" });
});

test("detect gate and chaos trust", () => {
  assert.deepEqual(
    call({ phase: "detect_gate", length: 31 }),
    { action: "next_gb18030" });
  assert.deepEqual(
    call({ phase: "detect_gate", length: 32 }),
    { action: "detect" });
  assert.deepEqual(
    call({ phase: "detect", present: false, chaos_le: null }),
    { action: "next_gb18030" });
  assert.deepEqual(
    call({ phase: "detect", present: true, chaos_le: true }),
    { action: "detect_decode" });
  assert.deepEqual(
    call({ phase: "detect", present: true, chaos_le: false }),
    { action: "next_gb18030" });
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchTextDecode({
      space_id: "global_legacy", method: "text_decode",
      params: { phase: "empty", empty: true, space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }), /unknown text decode phase/);
  assert.throws(
    () => call({ phase: "empty", empty: "yes" }), /not boolean/);
});
