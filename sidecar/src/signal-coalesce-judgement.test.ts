// Signal coalesce judgement core tests (dual281 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  SignalCoalesceCoreError,
  dispatchSignalCoalesce,
} from "./signal-coalesce-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchSignalCoalesce({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("kind prefix verdicts", () => {
  assert.deepEqual(
    judge("kind", { phase: "prefix", matched_index: 0 }),
    { outcome: "mapped", kind: "approvals" });
  assert.deepEqual(
    judge("kind", { phase: "prefix", matched_index: 2 }),
    { outcome: "mapped", kind: "approvals" });
  assert.deepEqual(
    judge("kind", { phase: "prefix", matched_index: 9 }),
    { outcome: "mapped", kind: "notifications" });
  assert.deepEqual(
    judge("kind", { phase: "prefix", matched_index: -1 }),
    { outcome: "probe_head" });
});

test("kind head verdicts", () => {
  assert.deepEqual(
    judge("kind", {
      phase: "head", head_present: true, head_valid: true }),
    { outcome: "head" });
  assert.deepEqual(
    judge("kind", {
      phase: "head", head_present: true, head_valid: false }),
    { outcome: "generic", kind: "events" });
  assert.deepEqual(
    judge("kind", {
      phase: "head", head_present: false, head_valid: false }),
    { outcome: "generic", kind: "events" });
});

test("merge verdicts", () => {
  assert.deepEqual(
    judge("merge", {
      phase: "kind", has_prev: false, kind_eq: false }),
    { outcome: "append" });
  assert.deepEqual(
    judge("merge", {
      phase: "kind", has_prev: true, kind_eq: false }),
    { outcome: "append" });
  assert.deepEqual(
    judge("merge", {
      phase: "kind", has_prev: true, kind_eq: true }),
    { outcome: "probe_space" });
  assert.deepEqual(
    judge("merge", { phase: "space", space_eq: true }),
    { outcome: "merge" });
  assert.deepEqual(
    judge("merge", { phase: "space", space_eq: false }),
    { outcome: "append" });
});

test("bad facts and space claim refused", () => {
  assert.throws(
    () => judge("kind", { phase: "prefix", matched_index: 18 }),
    SignalCoalesceCoreError);
  assert.throws(
    () => judge("kind", { phase: "prefix", matched_index: "0" }),
    SignalCoalesceCoreError);
  assert.throws(
    () => judge("merge", { phase: "space", space_eq: "yes" }),
    SignalCoalesceCoreError);
  assert.throws(
    () => judge("kind", {
      phase: "prefix", matched_index: 0, space_id: "other" }),
    SignalCoalesceCoreError);
  assert.throws(
    () => judge("merge", {
      phase: "space", space_eq: true,
      signal_coalesce_space_id: "other" }),
    SignalCoalesceCoreError);
  assert.throws(
    () => dispatchSignalCoalesce({
      space_id: "global_legacy", method: "drive", params: {} }),
    SignalCoalesceCoreError);
});
