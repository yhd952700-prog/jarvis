import assert from "node:assert/strict";
import test from "node:test";

import { dispatchBarcode } from "./barcode-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchBarcode({ space_id: "global_legacy", method, params });
}

test("open gate", () => {
  assert.deepEqual(
    call({ is_bytes: false }, "open_gate"),
    { action: "raise_empty" });
  assert.deepEqual(
    call({ is_bytes: true, nonempty: false }, "open_gate"),
    { action: "raise_empty" });
  assert.deepEqual(
    call({ is_bytes: true, nonempty: true, length: 10485760 }, "open_gate"),
    {
      action: "probe",
      allowed_formats: ["PNG", "JPEG", "WEBP", "BMP", "GIF"],
    });
  assert.deepEqual(
    call({ is_bytes: true, nonempty: true, length: 11534336 }, "open_gate"),
    { action: "raise_too_big", size_mb: 11, max_mb: 10 });
  assert.deepEqual(
    call({ is_bytes: true, truthy_error: "RuntimeError" }, "open_gate"),
    { action: "raise", source: "truthy" });
});

test("probe and pixel gate", () => {
  assert.deepEqual(
    call({ probe_is_none: true }, "probe_gate"),
    { action: "raise_format" });
  assert.deepEqual(
    call({ probe_is_none: false, gt: false }, "probe_gate"),
    { action: "load_engine" });
  assert.deepEqual(
    call({ probe_is_none: false, gt: true }, "probe_gate"),
    { action: "raise_too_many_pixels", max_mp: 40 });
  assert.deepEqual(
    call({ probe_error: "OSError" }, "probe_gate"),
    { action: "raise", source: "probe" });
});

test("load and decode outcome", () => {
  assert.deepEqual(
    call({ import_error: "ModuleNotFoundError", is_import_error: true },
      "load_outcome"),
    { action: "raise_unavailable" });
  assert.deepEqual(
    call({ import_error: "RuntimeError", is_import_error: false },
      "load_outcome"),
    { action: "raise", source: "import" });
  assert.deepEqual(call({}, "load_outcome"), { action: "decode" });
  assert.deepEqual(
    call({ decode_error: "RuntimeError", is_unavailable: true },
      "decode_outcome"),
    { action: "raise_unavailable_passthrough" });
  assert.deepEqual(
    call({ decode_error: "ValueError" }, "decode_outcome"),
    { action: "raise_decode_failed" });
  assert.deepEqual(
    call({ found_truthy: false }, "decode_outcome"),
    { action: "empty_results" });
  assert.deepEqual(
    call({ found_truthy: true }, "decode_outcome"),
    { action: "iterate" });
});

test("item gates", () => {
  assert.deepEqual(
    call({ text_truthy: false }, "item_gate"), { action: "skip" });
  assert.deepEqual(
    call({ text_truthy: true, text_nonempty: false }, "item_gate"),
    { action: "skip" });
  assert.deepEqual(
    call({ text_truthy: true, text_nonempty: true }, "item_gate"),
    { action: "slice", keep_chars: 4096 });
  assert.deepEqual(
    call({ iter_error: "RuntimeError" }, "item_gate"),
    { action: "raise", source: "iter" });
  assert.deepEqual(call({}, "slice_outcome"), { action: "probe_format" });
  assert.deepEqual(
    call({ slice_error: "RuntimeError" }, "slice_outcome"),
    { action: "raise", source: "slice" });
  assert.deepEqual(
    call({ format_truthy: true, kept_count: 0 }, "item_format"),
    { action: "append", format_source: "value", break_after: false });
  assert.deepEqual(
    call({ format_truthy: false, kept_count: 31 }, "item_format"),
    { action: "append", format_source: "fallback", break_after: true });
});

test("status shape and space guard", () => {
  assert.deepEqual(
    call({ version_truthy: true }, "status_shape"),
    {
      action: "shape", engine: "zxing-cpp", enabled: true,
      version_source: "version", max_image_mb: 10,
    });
  assert.deepEqual(
    call({ version_error: "PackageNotFoundError" }, "status_shape"),
    {
      action: "shape", engine: "zxing-cpp", enabled: false,
      version_source: "none", max_image_mb: 10,
    });
  assert.deepEqual(
    call({ version_truthy: false }, "status_shape"),
    {
      action: "shape", engine: "zxing-cpp", enabled: true,
      version_source: "none", max_image_mb: 10,
    });
  assert.throws(
    () => dispatchBarcode({
      space_id: "global_legacy", method: "open_gate",
      params: { space_id: "other" },
    }),
    /space does not match/);
  assert.throws(() => call({}, "nope"), /unknown barcode method/);
});
