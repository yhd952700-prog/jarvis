// Event JSON-safe judgement core tests (dual282 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  EventJsonSafeCoreError,
  dispatchEventJsonSafe,
} from "./event-json-safe-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchEventJsonSafe({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("node verdicts", () => {
  assert.deepEqual(
    judge("node", { phase: "none", is_none: true }),
    { outcome: "identity" });
  assert.deepEqual(
    judge("node", {
      phase: "scalar", is_none: false, is_scalar: true,
      is_datetime: false }),
    { outcome: "identity" });
  assert.deepEqual(
    judge("node", {
      phase: "scalar", is_none: false, is_scalar: true,
      is_datetime: true }),
    { outcome: "isoformat" });
  assert.deepEqual(
    judge("node", {
      phase: "dict", is_none: false, is_scalar: false,
      is_dict: true }),
    { outcome: "dict" });
  assert.deepEqual(
    judge("node", {
      phase: "seq", is_none: false, is_scalar: false,
      is_dict: false, is_seq: true }),
    { outcome: "seq" });
  assert.deepEqual(
    judge("node", {
      phase: "dumps", is_none: false, is_scalar: false,
      is_dict: false, is_seq: false, dumps_ok: true }),
    { outcome: "identity" });
  assert.deepEqual(
    judge("node", {
      phase: "dumps", is_none: false, is_scalar: false,
      is_dict: false, is_seq: false, dumps_ok: false }),
    { outcome: "repr" });
});

test("summary verdicts", () => {
  assert.deepEqual(
    judge("summary", {
      phase: "parts", is_dict: true, dict_truthy: true }),
    { outcome: "parts" });
  assert.deepEqual(
    judge("summary", {
      phase: "text", is_dict: false, is_str: true,
      str_truthy: true }),
    { outcome: "text" });
  assert.deepEqual(
    judge("summary", {
      phase: "fallback", is_dict: false, is_str: false,
      is_none: true }),
    { outcome: "empty" });
  assert.deepEqual(
    judge("summary", {
      phase: "fallback", is_dict: true, dict_truthy: false,
      is_str: false, is_none: false }),
    { outcome: "repr" });
  assert.deepEqual(
    judge("summary", {
      phase: "fallback", is_dict: false, is_str: true,
      str_truthy: false, is_none: false }),
    { outcome: "repr" });
});

test("bad facts and space claim refused", () => {
  assert.throws(
    () => judge("node", {
      phase: "scalar", is_none: false, is_scalar: true,
      is_datetime: "yes" }),
    EventJsonSafeCoreError);
  assert.throws(
    () => judge("node", {
      phase: "dict", is_none: false, is_scalar: true,
      is_dict: true }),
    EventJsonSafeCoreError);
  assert.throws(
    () => judge("summary", {
      phase: "parts", is_dict: true, dict_truthy: false }),
    EventJsonSafeCoreError);
  assert.throws(
    () => judge("node", {
      phase: "none", is_none: true, space_id: "other" }),
    EventJsonSafeCoreError);
  assert.throws(
    () => judge("summary", {
      phase: "parts", is_dict: true, dict_truthy: true,
      event_json_safe_space_id: "other" }),
    EventJsonSafeCoreError);
  assert.throws(
    () => dispatchEventJsonSafe({
      space_id: "global_legacy", method: "drive", params: {} }),
    EventJsonSafeCoreError);
});
