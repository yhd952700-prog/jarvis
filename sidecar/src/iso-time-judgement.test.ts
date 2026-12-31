import assert from "node:assert/strict";
import test from "node:test";

import {
  IsoTimeCoreError,
  dispatchIsoTime,
} from "./iso-time-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchIsoTime({
    space_id: "global_legacy",
    method: "iso_time_judgement",
    params,
  });
}

test("parse phase", () => {
  assert.deepEqual(call({ phase: "parse", is_str: false }), {
    action: "error_type",
  });
  assert.deepEqual(
    call({ phase: "parse", is_str: true, stripped_empty: true }),
    { action: "error_empty" },
  );
  assert.deepEqual(
    call({
      phase: "parse",
      is_str: true,
      stripped_empty: false,
      parse_error_kind: "value",
    }),
    { action: "raise_parse" },
  );
  assert.deepEqual(
    call({
      phase: "parse",
      is_str: true,
      stripped_empty: false,
      parse_error_kind: "none",
      has_tz: true,
    }),
    { action: "parsed", stamp_utc: false },
  );
  assert.deepEqual(
    call({ phase: "parse", error_source: "strip" }),
    { action: "raise", source: "strip" },
  );
});

test("order key phase", () => {
  for (const params of [
    { is_str: false },
    { is_str: true, stripped_empty: true },
    { is_str: true, stripped_empty: false, parse_error_kind: "value" },
  ]) {
    assert.deepEqual(call({ phase: "order_key", ...params }), {
      action: "oldest",
    });
  }
  assert.deepEqual(
    call({
      phase: "order_key",
      is_str: true,
      stripped_empty: false,
      parse_error_kind: "other",
    }),
    { action: "raise_parse" },
  );
  assert.deepEqual(
    call({
      phase: "order_key",
      is_str: true,
      stripped_empty: false,
      parse_error_kind: "none",
      has_tz: false,
    }),
    { action: "epoch", stamp_utc: true },
  );
});

test("or none phase", () => {
  assert.deepEqual(call({ phase: "or_none", coerced_empty: true }), {
    action: "none",
  });
  assert.deepEqual(
    call({
      phase: "or_none",
      coerced_empty: false,
      parse_error_kind: "value",
    }),
    { action: "none" },
  );
  assert.deepEqual(
    call({
      phase: "or_none",
      coerced_empty: false,
      parse_error_kind: "none",
      has_tz: false,
      want_utc: true,
    }),
    { action: "value", stamp_utc: true },
  );
  assert.deepEqual(
    call({
      phase: "or_none",
      coerced_empty: false,
      parse_error_kind: "none",
      has_tz: false,
      want_utc: false,
    }),
    { action: "value", stamp_utc: false },
  );
});

test("space guard and bad phase", () => {
  assert.throws(
    () =>
      dispatchIsoTime({
        space_id: "global_legacy",
        method: "iso_time_judgement",
        params: { phase: "parse", iso_time_space_id: "other" },
      }),
    IsoTimeCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), IsoTimeCoreError);
});
