import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchImageBatch,
} from "./image-batch-judgement.ts";

function call(params: Record<string, unknown>, space = "space-a") {
  return dispatchImageBatch({
    space_id: space, method: "image_batch", params,
  });
}

const preflightOk = {
  phase: "preflight", space_blank: false,
  format_is_jpg: false, format_index: 0, batch_count: 1,
  width_present: false, width_le_zero: null,
  height_present: false, height_le_zero: null,
};

test("preflight gates refuse in legacy order", () => {
  assert.equal(call(
    { phase: "preflight", space_blank: true },
    "global_legacy",
  ).action, "refuse_space");
  assert.equal(call({
    ...preflightOk, format_index: -1, batch_count: null,
  }).action, "refuse_format");
  assert.equal(call({
    ...preflightOk, batch_count: 101, width_present: null,
  }).action, "refuse_batch");
  assert.equal(call({
    ...preflightOk, width_present: true, width_le_zero: true,
    height_present: null,
  }).action, "refuse_bound");
  assert.equal(call({
    ...preflightOk, height_present: true, height_le_zero: true,
  }).action, "refuse_bound");
});

test("preflight jpg alias and quality applicability", () => {
  const jpg = call({
    ...preflightOk, format_is_jpg: true, format_index: -1,
  });
  assert.equal(jpg.action, "preflight_ok");
  assert.equal(jpg.format_index, 1);
  assert.equal(jpg.quality_applies, true);
  const png = call(preflightOk);
  assert.equal(png.format_index, 0);
  assert.equal(png.quality_applies, false);
  const webp = call({ ...preflightOk, format_index: 2 });
  assert.equal(webp.quality_applies, true);
});

test("item pixel cap and plan", () => {
  assert.equal(call({
    phase: "item", width_text: "8000", height_text: "5001",
    format_index: 0, any_bound: false,
    thumb_width_text: null, thumb_height_text: null,
    mode_is_rgb: false, mode_is_l: false,
  }).action, "refuse_pixels");
  const plan = call({
    phase: "item", width_text: "8000", height_text: "5000",
    format_index: 1, any_bound: true,
    thumb_width_text: "100", thumb_height_text: "5000",
    mode_is_rgb: false, mode_is_l: false,
  });
  assert.equal(plan.action, "item_ok");
  assert.deepEqual(plan.thumbnail, ["100", "5000"]);
  assert.equal(plan.convert, true);
  const noConvert = call({
    phase: "item", width_text: "4", height_text: "3",
    format_index: 1, any_bound: false,
    thumb_width_text: null, thumb_height_text: null,
    mode_is_rgb: true, mode_is_l: false,
  });
  assert.equal(noConvert.thumbnail, null);
  assert.equal(noConvert.convert, false);
});

test("quality clamp and final counting/truncation", () => {
  assert.equal(call(
    { phase: "quality", quality_text: "250" }).quality, 100);
  assert.equal(call(
    { phase: "quality", quality_text: "-3" }).quality, 1);
  assert.equal(call(
    { phase: "quality", quality_text: "85" }).quality, 85);
  const final = call({
    phase: "final",
    rows: [
      { ok: true, error_length: 0 },
      { ok: false, error_length: 500 },
      { ok: false, error_length: 12 },
    ],
  });
  assert.equal(final.ok, 1);
  assert.equal(final.failed, 2);
  assert.deepEqual(final.error_keep, [0, 200, 12]);
});

test("space guard and bad facts fail closed", () => {
  assert.throws(() => call(
    { ...preflightOk, space_id: "other" }));
  assert.throws(() => call({ phase: "nope" }));
  assert.throws(() => call({
    phase: "quality", quality_text: "1.5",
  }));
  assert.throws(() => dispatchImageBatch({
    space_id: "", method: "image_batch", params: preflightOk,
  }));
});
