import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOcr } from "./ocr-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchOcr({ space_id: "global_legacy", method, params });
}

test("status engine/hint/note selection", () => {
  const off = call("status", { available: false });
  assert.equal(off.action, "done");
  assert.equal(off.engine, null);
  assert.match(String(off.install_hint), /rapidocr-onnxruntime/);
  assert.match(String(off.note), /不送上云/);
  const on = call("status", { available: true });
  assert.equal(on.engine, "rapidocr");
  assert.equal(on.install_hint, "");
  assert.deepEqual(
    call("status", { available_error: true }),
    { action: "raise", source: "available" },
  );
  assert.deepEqual(
    call("status", { available: true, privacy_error: true }),
    { action: "raise", source: "privacy" },
  );
});

test("check gates in old order", () => {
  assert.deepEqual(
    call("check", { data_error: true }),
    { action: "raise", source: "data" },
  );
  assert.deepEqual(
    call("check", { data_empty: true }),
    { action: "raise_empty" },
  );
  assert.deepEqual(
    call("check", { too_big: true }),
    { action: "raise_too_big" },
  );
  assert.deepEqual(
    call("check", { probe_error: true }),
    { action: "raise", source: "probe" },
  );
  assert.deepEqual(
    call("check", { probe_none: true }),
    { action: "raise_bad_format" },
  );
  assert.deepEqual(
    call("check", { width_error: true }),
    { action: "raise", source: "width" },
  );
  assert.deepEqual(
    call("check", { too_many_pixels: true }),
    { action: "raise_too_many_pixels" },
  );
  assert.deepEqual(call("check", {}), { action: "ok" });
});

test("recognize header gates", () => {
  assert.deepEqual(
    call("recognize", { phase: "available", available_error: true }),
    { action: "raise", source: "available" },
  );
  const absent = call("recognize", {
    phase: "available", available: false,
  });
  assert.equal(absent.action, "raise_unavailable");
  assert.match(String(absent.install_hint), /rapidocr-onnxruntime/);
  assert.deepEqual(
    call("recognize", { phase: "available", available: true }),
    { action: "probe_decode" },
  );
  assert.deepEqual(
    call("recognize", { phase: "decode", decode_error: true }),
    { action: "raise_bad_image" },
  );
  assert.deepEqual(
    call("recognize", { phase: "decode" }),
    { action: "probe_engine" },
  );
  assert.deepEqual(
    call("recognize", { phase: "engine", engine_error: true }),
    { action: "raise", source: "engine" },
  );
  assert.deepEqual(
    call("recognize", { phase: "engine", result_truthy: false }),
    { action: "done_empty" },
  );
  assert.deepEqual(
    call("recognize", { phase: "engine", result_truthy: true }),
    { action: "iterate" },
  );
});

test("line gates, totals, rect indices, phone source", () => {
  assert.deepEqual(
    call("line", { phase: "text", unpack_error: true }),
    { action: "raise", source: "unpack" },
  );
  assert.deepEqual(
    call("line", { phase: "text", text_empty: true }),
    { action: "skip" },
  );
  assert.deepEqual(
    call("line", { phase: "text", text_empty: false }),
    { action: "probe_mask" },
  );
  const done = call("line", {
    phase: "finish",
    totals: { phone: "1", card: "2", iban: "3", password_field: "4" },
    report: { phone: "10", card: "20", iban: "30", password_field: "40" },
    phone_current_truthy: true,
    report_phone_present: true,
    xs: ["0", "10", "5"],
    ys: ["7", "1", "9"],
  });
  assert.equal(done.action, "append");
  assert.deepEqual(done.totals, {
    phone: "11", card: "22", iban: "33", password_field: "44",
    id_card: "0", passport: "0", address: "0", email: "0",
  });
  assert.equal(done.phone_source, "report");
  assert.deepEqual(done.rect_indices, [0, 1, 1, 2]);
  const badBox = call("line", {
    phase: "finish", box_error: true,
    totals: { phone: "0", card: "0", iban: "0", password_field: "0" },
    report: { phone: "0", card: "0", iban: "0", password_field: "0" },
    phone_current_truthy: false,
  });
  assert.equal(badBox.rect_indices, null);
  assert.equal(badBox.phone_source, "current");
  assert.deepEqual(
    call("line", { phase: "finish", confidence_error: true }),
    { action: "raise", source: "confidence" },
  );
});

test("ocr-check garbage rows, masked-empty, bad result", () => {
  assert.deepEqual(
    call("line", { phase: "text", item_garbage: true }),
    { action: "skip" },
  );
  assert.deepEqual(
    call("line", { phase: "text", text_garbage: true }),
    { action: "skip" },
  );
  assert.deepEqual(
    call("recognize", {
      phase: "engine", result_truthy: true, result_garbage: true,
    }),
    { action: "raise_bad_result" },
  );
  const consumed = call("line", {
    phase: "finish", masked_empty: true,
    totals: { phone: "0" }, report: { id_card: "1", email: "2" },
    phone_current_truthy: true, report_phone_present: true,
    xs: ["0"], ys: ["0"],
  });
  assert.equal(consumed.action, "skip");
  assert.equal(consumed.totals.id_card, "1");
  assert.equal(consumed.totals.email, "2");
});

test("final constants and space guard", () => {
  const fin = call("final", {
    totals: { phone: "1", card: "2", iban: "3", password_field: "4" },
  });
  assert.equal(fin.action, "done");
  assert.equal(fin.engine, "rapidocr");
  assert.equal(fin.needs_review, true);
  assert.throws(
    () => dispatchOcr({
      space_id: "global_legacy", method: "status",
      params: { available: true, space_id: "other" },
    }),
    /space/,
  );
  assert.throws(() => call("bogus", {}), /unknown/);
  assert.throws(
    () => dispatchOcr({ method: "status", params: {} }),
    /space_id/,
  );
});
