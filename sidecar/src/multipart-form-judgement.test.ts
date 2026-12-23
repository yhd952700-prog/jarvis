import assert from "node:assert/strict";
import test from "node:test";

import {
  MultipartFormCoreError,
  dispatchMultipartForm,
} from "./multipart-form-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchMultipartForm({
    space_id: "global_legacy",
    method: "multipart_form_judgement",
    params,
  });
}

function field(over: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    phase: "field_gate",
    name_empty: false,
    name_has_bad: false,
    value_kind: "str",
    filename_present: false,
    filename_has_nul: null,
    content_type_present: false,
    content_type_skeleton: null,
    error_source: null,
    ...over,
  };
}

test("empty field set refused, non-empty passes form gate", () => {
  assert.deepEqual(call({ phase: "form_gate", field_count: 0 }), {
    action: "refuse",
    check: "empty",
  });
  assert.deepEqual(call({ phase: "form_gate", field_count: 3 }), {
    action: "ok",
  });
});

test("field checks refuse in legacy order", () => {
  assert.deepEqual(call(field({ name_empty: true, name_has_bad: null })), {
    action: "refuse",
    check: "name",
  });
  assert.deepEqual(
    call(field({ name_has_bad: true, value_kind: "other" })),
    { action: "refuse", check: "name" },
  );
  assert.deepEqual(
    call(
      field({
        value_kind: "other",
        filename_present: true,
        filename_has_nul: true,
      }),
    ),
    { action: "refuse", check: "value" },
  );
  assert.deepEqual(
    call(field({ filename_present: true, filename_has_nul: true })),
    { action: "refuse", check: "filename" },
  );
  assert.deepEqual(call(field()), { action: "ok" });
  assert.deepEqual(call(field({ value_kind: "bytes" })), { action: "ok" });
});

test("content type skeleton shape gate", () => {
  const ok = (skeleton: string) =>
    call(
      field({ content_type_present: true, content_type_skeleton: skeleton }),
    );
  assert.deepEqual(ok("T/T"), { action: "ok" });
  assert.deepEqual(ok("T/T; T=T"), { action: "ok" });
  assert.deepEqual(ok("T/T ;T=QXXQ"), { action: "ok" });
  assert.deepEqual(ok("T/T;T=QQ"), { action: "ok" });
  // Legacy "$" anchor: single trailing newline still passes.
  assert.deepEqual(ok("T/TN"), { action: "ok" });
  for (const bad of [
    "",
    "T",
    "T/",
    "/T",
    "T/T/",
    "T/T;",
    "T/T;T",
    "T/T;T=",
    "T/T;T=QXRQ",
    "T/T X",
    "T/TNN",
    "TT",
  ]) {
    assert.deepEqual(ok(bad), { action: "refuse", check: "content_type" });
  }
});

test("probe errors raise only when earlier checks pass", () => {
  assert.deepEqual(
    call(
      field({
        name_has_bad: true,
        value_kind: null,
        error_source: "value_access",
      }),
    ),
    { action: "refuse", check: "name" },
  );
  assert.deepEqual(
    call(field({ value_kind: null, error_source: "value_access" })),
    { action: "raise", source: "value_access" },
  );
  assert.deepEqual(
    call(
      field({
        name_empty: null,
        name_has_bad: null,
        value_kind: null,
        filename_present: null,
        content_type_present: null,
        error_source: "name_access",
      }),
    ),
    { action: "raise", source: "name_access" },
  );
});

test("disposition gate", () => {
  assert.deepEqual(
    call({ phase: "disposition_gate", filename_has_nul: true }),
    { action: "refuse", check: "disposition_filename" },
  );
  assert.deepEqual(
    call({ phase: "disposition_gate", filename_has_nul: false }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({
      phase: "disposition_gate",
      filename_has_nul: null,
      error_source: "disposition_scan",
    }),
    { action: "raise", source: "disposition_scan" },
  );
});

test("bad facts and space guard fail closed", () => {
  assert.throws(
    () => call({ phase: "nope" }),
    (e: unknown) =>
      e instanceof MultipartFormCoreError && e.reason === "bad_facts",
  );
  assert.throws(
    () => call(field({ value_kind: "weird" })),
    (e: unknown) =>
      e instanceof MultipartFormCoreError && e.reason === "bad_facts",
  );
  assert.throws(
    () =>
      dispatchMultipartForm({
        space_id: "global_legacy",
        method: "multipart_form_judgement",
        params: { phase: "form_gate", field_count: 1, space_id: "other" },
      }),
    (e: unknown) =>
      e instanceof MultipartFormCoreError && e.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchMultipartForm({
        space_id: "",
        method: "multipart_form_judgement",
        params: {},
      }),
    (e: unknown) =>
      e instanceof MultipartFormCoreError && e.reason === "space_missing",
  );
});
