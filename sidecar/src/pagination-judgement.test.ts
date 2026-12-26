import assert from "node:assert/strict";
import test from "node:test";
import { PaginationCoreError, dispatchPagination }
  from "./pagination-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchPagination(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const bad = { kind: "invalid", value: null };

test("clamp limit and offset bounds", () => {
  assert.deepEqual(call("clamp_page", {
    limit: v("9999"), offset: v("-5"),
    default: v("50"), max_limit: "500",
    max_offset: "1000000" }),
    { limit: "500", offset: "0" });
  assert.deepEqual(call("clamp_page", {
    limit: bad, offset: bad,
    default: v("50"), max_limit: "500",
    max_offset: "1000000" }),
    { limit: "50", offset: "0" });
  assert.deepEqual(call("clamp_limit", {
    limit: v("-1"), default: v("50"),
    max_limit: "500" }), { limit: "1" });
  assert.deepEqual(call("clamp_offset", {
    offset: v("1" + "0".repeat(30)),
    max_offset: "1000000" }), { offset: "1000000" });
  // Default itself bounded; max below 1 reads 1.
  assert.deepEqual(call("clamp_limit", {
    limit: bad, default: v("99"),
    max_limit: "8" }), { limit: "8" });
  assert.deepEqual(call("clamp_limit", {
    limit: v("5"), default: v("50"),
    max_limit: "0" }), { limit: "1" });
});

test("paginate meta and next offset progress", () => {
  const base = { default: v("50"), max_limit: "500",
    max_offset: "1000000" };
  assert.deepEqual(call("paginate", { ...base,
    limit: v("50"), offset: v("100"),
    items_len: "120", total: null }), {
    limit: "50", offset: "100", total: "120",
    page_start: "100", page_len: "20",
    has_more: false, next_offset: null,
    truncated: false });
  const empty = call("paginate", { ...base,
    limit: v("10"), offset: v("0"),
    items_len: "0", total: v("100") });
  assert.equal(empty.has_more, true);
  assert.equal(empty.next_offset, "10");
  const neg = call("paginate", { ...base,
    limit: v("10"), offset: v("0"),
    items_len: "2", total: v("-5") });
  assert.equal(neg.total, "2");
  assert.equal(neg.has_more, false);
});

test("invalid facts and space refuse", () => {
  assert.throws(() => call("clamp_limit", {
    limit: v("1.5"), default: v("50"),
    max_limit: "500" }),
    (e: unknown) => e instanceof PaginationCoreError &&
      e.reason === "invalid_facts");
  assert.throws(() => dispatchPagination(
    { space_id: "", method: "clamp_limit", params: {} }),
    (e: unknown) => e instanceof PaginationCoreError &&
      e.reason === "space_missing");
  assert.throws(() => call("clamp_limit", {
    limit: v("5"), default: v("50"), max_limit: "500",
    pagination_space_id: "other" }),
    (e: unknown) => e instanceof PaginationCoreError &&
      e.reason === "space_mismatch");
});
