import assert from "node:assert/strict";
import test from "node:test";

import {
  ByteFormatCoreError,
  dispatchByteFormat,
} from "./byte-format-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchByteFormat({
    space_id: "global_legacy",
    method: "byte_format_judgement",
    params,
  });
}

test("decimals gate", () => {
  assert.deepEqual(
    call({ phase: "decimals_gate", decimals_kind: "int", decimals_text: "2" }),
    { action: "proceed", decimals: 2 },
  );
  for (const params of [
    { decimals_kind: "bool" },
    { decimals_kind: "other" },
    { decimals_kind: "int", decimals_text: "-1" },
    { decimals_kind: "int", decimals_text: "7" },
    { decimals_kind: "int", decimals_text: "99999999999999999999" },
  ]) {
    assert.deepEqual(call({ phase: "decimals_gate", ...params }), {
      action: "error",
      error_key: "decimals",
    });
  }
});

test("value gate", () => {
  assert.deepEqual(
    call({ phase: "value_gate", value_kind: "number", number_text: "1536.0" }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "value_gate", value_kind: "bool" }),
    { action: "error", error_key: "value_type" },
  );
  assert.deepEqual(
    call({ phase: "value_gate", value_kind: "other" }),
    { action: "error", error_key: "value_type" },
  );
  for (const number_text of ["nan", "inf", "-inf", "-1.0", "-0.5"]) {
    assert.deepEqual(
      call({ phase: "value_gate", value_kind: "number", number_text }),
      { action: "error", error_key: "value_range" },
    );
  }
  assert.deepEqual(
    call({ phase: "value_gate", error_source: "float_probe" }),
    { action: "raise", source: "float_probe" },
  );
});

test("render gate units, places and half-even rounding", () => {
  const fmt = (number_text: string, extra: Record<string, unknown> = {}) =>
    call({
      phase: "render_gate",
      number_text,
      decimals: 1,
      binary_truthy: false,
      integer_truthy: false,
      ...extra,
    });
  assert.deepEqual(fmt("0.0", { integer_truthy: true }), {
    action: "formatted",
    text: "0 B",
    places_form: "zero",
  });
  assert.deepEqual(fmt("1024.0"), { action: "formatted", text: "1.0 KB", places_form: "decimals" });
  assert.deepEqual(fmt("1536.0", { binary_truthy: true }), {
    action: "formatted",
    text: "1.5 KiB",
    places_form: "decimals",
  });
  assert.deepEqual(fmt("2.5", { decimals: 0 }), {
    action: "formatted",
    text: "2 B",
    places_form: "decimals",
  });
  assert.deepEqual(fmt("3.5", { decimals: 0 }), {
    action: "formatted",
    text: "4 B",
    places_form: "decimals",
  });
  // rich log-magnitude quirk at 2**50-1
  assert.deepEqual(fmt("1125899906842623.0", { decimals: 2 }), {
    action: "formatted",
    text: "1.00 PB",
    places_form: "decimals",
  });
  assert.deepEqual(fmt("1180591620717411303424.0"), {
    action: "error",
    error_key: "index",
  });
  assert.deepEqual(
    call({
      phase: "render_gate",
      number_text: "1.0",
      decimals: 1,
      error_source: "binary_probe",
    }),
    { action: "raise", source: "binary_probe" },
  );
});

test("space guard and bad phase/method", () => {
  assert.throws(
    () =>
      dispatchByteFormat({
        space_id: "global_legacy",
        method: "byte_format_judgement",
        params: { phase: "decimals_gate", space_id: "other" },
      }),
    (error: unknown) =>
      error instanceof ByteFormatCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(() => call({ phase: "nope" }), ByteFormatCoreError);
  assert.throws(
    () =>
      dispatchByteFormat({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    ByteFormatCoreError,
  );
});
