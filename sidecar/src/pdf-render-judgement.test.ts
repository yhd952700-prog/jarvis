import assert from "node:assert/strict";
import test from "node:test";

import { dispatchPdfRender } from "./pdf-render-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchPdfRender({ space_id: "global_legacy", method, params });
}

const fin = (value: number) => ({ error: null, kind: "finite", value });
const kind = (k: string) => ({ error: null, kind: k, value: null });
const int = (value: number) => ({ error: null, value, value_str: null });

test("scale gate range and nan quirk", () => {
  assert.deepEqual(call({ scale: fin(0.5) }, "scale_gate"),
    { action: "proceed" });
  assert.deepEqual(call({ scale: fin(3) }, "scale_gate"),
    { action: "proceed" });
  assert.deepEqual(call({ scale: fin(3.01) }, "scale_gate"),
    { action: "raise_scale", min_scale: 0.5, max_scale: 3 });
  assert.deepEqual(call({ scale: kind("nan") }, "scale_gate"),
    { action: "raise_scale", min_scale: 0.5, max_scale: 3 });
  assert.deepEqual(call({ scale: kind("inf") }, "scale_gate"),
    { action: "raise_scale", min_scale: 0.5, max_scale: 3 });
  assert.deepEqual(call({ scale: { error: "ValueError", kind: null,
    value: null } }, "scale_gate"), { action: "raise", source: "scale" });
});

test("open and header gates", () => {
  const base = { isinstance_error: null, is_bytes: true,
    truthy_error: null, nonempty: true, len_error: null, length: 100 };
  assert.deepEqual(call(base, "open_gate"), { action: "proceed_header" });
  assert.deepEqual(call({ ...base, is_bytes: false }, "open_gate"),
    { action: "raise_empty" });
  assert.deepEqual(call({ ...base, nonempty: false }, "open_gate"),
    { action: "raise_empty" });
  assert.deepEqual(call({ ...base, length: 21 * 1024 * 1024 }, "open_gate"),
    { action: "raise_too_big", size_mb: 21, max_mb: 20 });
  assert.deepEqual(call({ header_error: null, has_header: false },
    "header_gate"), { action: "raise_header" });
  assert.deepEqual(call({ header_error: null, has_header: true },
    "header_gate"), { action: "proceed_load" });
});

test("load and document outcomes", () => {
  assert.deepEqual(call({ import_error: "ImportError",
    is_import_error: true }, "load_outcome"),
  { action: "raise_unavailable" });
  assert.deepEqual(call({ import_error: "RuntimeError",
    is_import_error: false }, "load_outcome"),
  { action: "raise", source: "import" });
  assert.deepEqual(call({ import_error: null, is_import_error: false },
    "load_outcome"), { action: "proceed_open" });
  const doc = { open_error: null, is_unavailable: false,
    message_error: null, password_in_message: false,
    len_error: null, page_count: 3 };
  assert.deepEqual(call(doc, "document_outcome"),
    { action: "accept", page_count: 3 });
  assert.deepEqual(call({ ...doc, page_count: 0 }, "document_outcome"),
    { action: "raise_no_pages" });
  assert.deepEqual(call({ ...doc, page_count: 301 }, "document_outcome"),
    { action: "raise_too_many_pages", page_count: 301, max_pages: 300 });
  assert.deepEqual(call({ ...doc, open_error: "RuntimeError",
    password_in_message: true }, "document_outcome"),
  { action: "raise_encrypted" });
  assert.deepEqual(call({ ...doc, open_error: "RuntimeError" },
    "document_outcome"), { action: "raise_corrupt" });
  assert.deepEqual(call({ ...doc, open_error: "PdfRenderUnavailableError",
    is_unavailable: true }, "document_outcome"),
  { action: "raise_unavailable_passthrough" });
});

test("info plan, page gate and render size", () => {
  assert.deepEqual(call({ page_count: 3 }, "info_plan"),
    { action: "info", page_count: 3, indices: [0, 1, 2] });
  assert.deepEqual(call({ page_index: int(2), page_count: 3 }, "page_gate"),
    { action: "proceed", page_count: 3 });
  assert.deepEqual(call({ page_index: int(3), page_count: 3 }, "page_gate"),
    { action: "raise_page_range", page_count: 3 });
  assert.deepEqual(call({ page_index: { error: null, value: null,
    value_str: "-99999999999999999" }, page_count: 3 }, "page_gate"),
  { action: "raise_page_range", page_count: 3 });
  assert.deepEqual(call({ width: int(1000), height: int(1000) },
    "render_size"), { action: "proceed" });
  assert.deepEqual(call({ width: int(10000), height: int(5000) },
    "render_size"), { action: "raise_too_many_pixels", max_mp: 40 });
  assert.deepEqual(call({ width: { error: "OverflowError", value: null,
    value_str: null }, height: int(1) }, "render_size"),
  { action: "raise", source: "width" });
});

test("status shape and space guard", () => {
  assert.deepEqual(call({ import_error: null, version_nonempty: true,
    version_bool_error: null }, "status_shape"),
  { action: "status", engine: "pypdfium2", enabled: true,
    version_source: "version", max_pdf_mb: 20, max_pages: 300 });
  assert.deepEqual(call({ import_error: "ImportError",
    version_nonempty: false, version_bool_error: null }, "status_shape"),
  { action: "status", engine: "pypdfium2", enabled: false,
    version_source: "none", max_pdf_mb: 20, max_pages: 300 });
  assert.throws(() => dispatchPdfRender({
    space_id: "global_legacy", method: "nope", params: {},
  }), /unknown pdf-render method/);
  assert.throws(() => dispatchPdfRender({
    space_id: "global_legacy", method: "status_shape",
    params: { pdf_render_space_id: "other" },
  }), /space does not match/);
});
