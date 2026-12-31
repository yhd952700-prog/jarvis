// Image format judgement core tests
// (dual288 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  ImageFormatCoreError,
  dispatchImageFormat,
} from "./image-format-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchImageFormat({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof ImageFormatCoreError);
    return (error as ImageFormatCoreError).reason;
  }
  throw new Error("expected refusal");
}

test("allowed and data picks", () => {
  assert.equal(judge("allowed", {
    allowed_present: false, allowed_outcome: "not_present",
  }).pick, "proceed");
  assert.equal(judge("allowed", {
    allowed_present: true, allowed_outcome: "error",
  }).pick, "raise_probe");
  assert.equal(judge("allowed", {
    allowed_present: true, allowed_outcome: "value",
    unknown_truthy: true,
  }).pick, "raise_unknown");
  assert.equal(judge("allowed", {
    allowed_present: true, allowed_outcome: "value",
    unknown_truthy: false,
  }).pick, "proceed");
  assert.equal(judge("data", {
    data_byteslike: false, raw_outcome: "not_converted",
  }).pick, "return_none");
  assert.equal(judge("data", {
    data_byteslike: true, data_truthy: false,
    raw_outcome: "not_converted",
  }).pick, "return_none");
  assert.equal(judge("data", {
    data_byteslike: true, data_truthy: true,
    raw_outcome: "error",
  }).pick, "raise_probe");
  assert.equal(judge("data", {
    data_byteslike: true, data_truthy: true,
    raw_outcome: "value",
  }).pick, "proceed");
});

test("probe picks", () => {
  assert.equal(judge("probe", {
    probe_outcome: "error", allowed_present: false,
  }).pick, "return_none");
  assert.equal(judge("probe", {
    probe_outcome: "value", fmt_truthy: false,
    allowed_present: true,
  }).pick, "return_none");
  assert.equal(judge("probe", {
    probe_outcome: "value", fmt_truthy: true,
    width_nonpos: true, allowed_present: false,
  }).pick, "return_none");
  assert.equal(judge("probe", {
    probe_outcome: "value", fmt_truthy: true,
    width_nonpos: false, height_nonpos: true,
    allowed_present: false,
  }).pick, "return_none");
  assert.equal(judge("probe", {
    probe_outcome: "value", fmt_truthy: true,
    width_nonpos: false, height_nonpos: false,
    allowed_present: true, fmt_member: false,
  }).pick, "return_none");
  assert.equal(judge("probe", {
    probe_outcome: "value", fmt_truthy: true,
    width_nonpos: false, height_nonpos: false,
    allowed_present: true, fmt_member: true,
  }).pick, "proceed");
  assert.equal(judge("probe", {
    probe_outcome: "post_error", fmt_truthy: true,
    width_nonpos: false, height_nonpos: false,
    allowed_present: true,
  }).pick, "raise_probe");
});

test("build picks", () => {
  assert.equal(judge("build", {
    build_outcome: "error",
  }).pick, "raise_probe");
  assert.deepEqual(judge("build", {
    build_outcome: "value",
    media_present: true, extension_present: true,
  }), { pick: "build", media: "value", extension: "value" });
  assert.deepEqual(judge("build", {
    build_outcome: "value",
    media_present: false, extension_present: false,
  }), { pick: "build", media: "none", extension: "none" });
});

test("space guard and malformed facts refused", () => {
  assert.equal(reason("allowed", {
    allowed_present: "yes", allowed_outcome: "value",
  }), "bad_facts");
  assert.equal(reason("nope", {}), "unknown_method");
  assert.throws(
    () => dispatchImageFormat({
      space_id: "global_legacy",
      method: "allowed",
      params: {
        allowed_present: false,
        allowed_outcome: "not_present",
        image_space_id: "space-1",
      },
    }),
    (error: unknown) => error instanceof ImageFormatCoreError
      && error.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchImageFormat({
      method: "allowed",
      params: {},
    }),
    (error: unknown) => error instanceof ImageFormatCoreError
      && error.reason === "space_missing",
  );
});
