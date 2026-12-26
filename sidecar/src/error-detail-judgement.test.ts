import assert from "node:assert/strict";
import test from "node:test";
import { ErrorDetailCoreError, dispatchErrorDetail }
  from "./error-detail-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchErrorDetail(
    { space_id: "global_legacy", method: "select", params });
}

test("safe shape passes through", () => {
  assert.deepEqual(call({ classes: [1, 1, 3, 2], code: "x" }),
    { action: "passthrough" });
  assert.deepEqual(
    call({ classes: Array(200).fill(1), code: "conflict" }),
    { action: "passthrough" });
});

test("unsafe shape falls back by code", () => {
  assert.deepEqual(call({ classes: [], code: "not_found" }),
    { action: "fallback", fallback: "文档不存在或无权访问" });
  assert.deepEqual(call({ classes: [2, 0, 2], code: "conflict" }),
    { action: "fallback", fallback: "操作冲突，请刷新后重试" });
  assert.deepEqual(
    call({ classes: Array(201).fill(1), code: "nope" }),
    { action: "fallback", fallback: "服务内部错误" });
  assert.deepEqual(call({ classes: [0], code: 42 }),
    { action: "fallback", fallback: "服务内部错误" });
});

test("invalid facts and envelope refuse", () => {
  assert.throws(() => call({ classes: "x" }),
    (e: unknown) => e instanceof ErrorDetailCoreError &&
      e.reason === "invalid_facts");
  assert.throws(
    () => dispatchErrorDetail({ space_id: "", method: "select",
      params: { classes: [1] } }),
    (e: unknown) => e instanceof ErrorDetailCoreError &&
      e.reason === "space_missing");
});
