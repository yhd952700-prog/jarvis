import assert from "node:assert/strict";
import test from "node:test";

import {
  WebExtractCoreError,
  dispatchWebExtract,
} from "./web-extract-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchWebExtract({
    space_id: "global_legacy",
    method: "web_extract_judgement",
    params,
  });
}

const ok = {
  phase: "extract",
  is_str: true,
  stripped_empty: false,
  sanitize_error_kind: "none",
  cleaned_len: 100,
  max_input_chars: 2000000,
  import_error_kind: "none",
  extraction_error: false,
  text_len: 250,
  document_is_none: false,
  title_empty: false,
  author_empty: true,
  date_empty: false,
};

test("extract gates in old order", () => {
  assert.deepEqual(call({ phase: "extract", is_str: false }), {
    action: "error_type",
  });
  assert.deepEqual(
    call({ phase: "extract", is_str: true, strip_error: true }),
    { action: "raise_probe" },
  );
  assert.deepEqual(
    call({ phase: "extract", is_str: true, stripped_empty: true }),
    {
      action: "empty",
      method: "lxml-fulltext",
      fallback_reason: "empty_input",
    },
  );
  assert.deepEqual(
    call({ ...ok, sanitize_error_kind: "sanitize" }),
    { action: "error_sanitize" },
  );
  assert.deepEqual(call({ ...ok, sanitize_error_kind: "other" }), {
    action: "raise_probe",
  });
});

test("extract fallback selection and reasons", () => {
  assert.deepEqual(call({ ...ok, cleaned_len: 2000001 }), {
    action: "fallback",
    method: "lxml-fulltext",
    fallback_reason: "input_too_large",
  });
  // Boundary: equal to the limit is not too large.
  assert.equal(call({ ...ok, cleaned_len: 2000000 }).action, "article");
  assert.deepEqual(
    call({ ...ok, cleaned_len: 5, fallback_error: true,
           max_input_chars: 4 }),
    { action: "error_fallback", fallback_reason: "input_too_large" },
  );
  assert.equal(
    call({ ...ok, import_error_kind: "import" }).fallback_reason,
    "trafilatura_unavailable",
  );
  assert.deepEqual(call({ ...ok, import_error_kind: "other" }), {
    action: "raise_probe",
  });
  assert.equal(
    call({ ...ok, extraction_error: true }).fallback_reason,
    "trafilatura_error",
  );
  assert.deepEqual(call({ ...ok, text_error: true }), {
    action: "raise_probe",
  });
  assert.equal(
    call({ ...ok, document_is_none: true }).fallback_reason,
    "article_too_short",
  );
  assert.equal(
    call({ ...ok, text_len: 199 }).fallback_reason,
    "article_too_short",
  );
  // Boundary: exactly 200 chars is an article.
  assert.equal(call({ ...ok, text_len: 200 }).action, "article");
  assert.deepEqual(call({ ...ok, clean_error: true }), {
    action: "raise_probe",
  });
});

test("extract article metadata presence", () => {
  assert.deepEqual(call(ok), {
    action: "article",
    method: "trafilatura",
    fallback_reason: null,
    title_present: true,
    author_present: false,
    date_present: true,
  });
});

test("status phase", () => {
  const keys = ["engine", "enabled", "version", "fallback"];
  assert.deepEqual(
    call({ phase: "status", import_error_kind: "none",
           version_empty: false }),
    {
      action: "status_dict",
      engine: "trafilatura",
      enabled: true,
      version_present: true,
      fallback: "lxml-fulltext",
      keys,
    },
  );
  assert.deepEqual(
    call({ phase: "status", import_error_kind: "import" }),
    {
      action: "status_dict",
      engine: "trafilatura",
      enabled: false,
      version_present: false,
      fallback: "lxml-fulltext",
      keys,
    },
  );
  assert.equal(
    call({ phase: "status", import_error_kind: "none",
           version_empty: true }).version_present,
    false,
  );
  assert.deepEqual(
    call({ phase: "status", import_error_kind: "other" }),
    { action: "raise_probe" },
  );
});

test("space guard and bad phase/method", () => {
  assert.throws(
    () =>
      dispatchWebExtract({
        space_id: "sp1",
        method: "web_extract_judgement",
        params: { phase: "status", space_id: "sp2" },
      }),
    WebExtractCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), WebExtractCoreError);
  assert.throws(
    () =>
      dispatchWebExtract({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    WebExtractCoreError,
  );
  assert.throws(
    () =>
      dispatchWebExtract({
        method: "web_extract_judgement",
        params: { phase: "status" },
      }),
    WebExtractCoreError,
  );
});
