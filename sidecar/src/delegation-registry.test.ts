import assert from "node:assert/strict";
import test from "node:test";

import {
  DelegationRegistryCoreError,
  dispatchDelegationRegistry,
} from "./delegation-registry.ts";

function verdict(overrides: Record<string, unknown> = {}) {
  return dispatchDelegationRegistry({
    space_id: "global_legacy",
    method: "register",
    params: {
      parent_present: true,
      child_present: true,
      parent_space_present: false,
      child_space_present: false,
      declared_space_present: false,
      parent_child_space_equal: false,
      parent_declared_space_equal: false,
      child_declared_space_equal: false,
      child_equals_parent: false,
      child_in_chain: false,
      chain_length: 0,
      max_depth: 8,
      spawn_paused: false,
      ...overrides,
    },
  });
}

test("accepts unbound delegation with depth from chain length", () => {
  assert.deepEqual(verdict(), {
    decision: "accept",
    reason: null,
    space_source: "none",
    depth: 1,
  });
  assert.equal(verdict({ chain_length: 3 }).depth, 4);
});

test("missing attribution rejects before space mismatch", () => {
  const out = verdict({
    parent_present: false,
    parent_space_present: true,
    child_space_present: true,
    parent_child_space_equal: false,
  });
  assert.equal(out.decision, "reject");
  assert.equal(out.reason, "missing_attribution");
});

test("parent/child space mismatch rejects even when declared empty", () => {
  const out = verdict({
    parent_space_present: true,
    child_space_present: true,
    parent_child_space_equal: false,
  });
  assert.equal(out.reason, "parent_child_space_mismatch");
});

test("declared space mismatch checks parent before child", () => {
  const both = verdict({
    declared_space_present: true,
    parent_space_present: true,
    child_space_present: true,
    parent_child_space_equal: true,
    parent_declared_space_equal: false,
    child_declared_space_equal: false,
  });
  assert.equal(both.reason, "parent_space_mismatch");
  const childOnly = verdict({
    declared_space_present: true,
    parent_space_present: true,
    child_space_present: true,
    parent_child_space_equal: true,
    parent_declared_space_equal: true,
    child_declared_space_equal: false,
  });
  assert.equal(childOnly.reason, "child_space_mismatch");
});

test("space derivation prefers declared, then parent, then child", () => {
  assert.equal(
    verdict({
      declared_space_present: true,
      parent_space_present: true,
      parent_declared_space_equal: true,
    }).space_source,
    "declared",
  );
  assert.equal(
    verdict({ parent_space_present: true, child_space_present: true, parent_child_space_equal: true })
      .space_source,
    "parent",
  );
  assert.equal(verdict({ child_space_present: true }).space_source, "child");
});

test("cycle rejects before depth and pause", () => {
  assert.equal(
    verdict({ child_equals_parent: true, chain_length: 99, spawn_paused: true }).reason,
    "cycle",
  );
  assert.equal(verdict({ child_in_chain: true }).reason, "cycle");
});

test("depth cap is chain_length + 1 > max_depth, before pause", () => {
  assert.equal(verdict({ chain_length: 7, max_depth: 8 }).decision, "accept");
  assert.equal(
    verdict({ chain_length: 8, max_depth: 8, spawn_paused: true }).reason,
    "depth_exceeded",
  );
});

test("spawn paused rejects last", () => {
  assert.equal(verdict({ spawn_paused: true }).reason, "spawn_paused");
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () =>
      dispatchDelegationRegistry({
        space_id: "global_legacy",
        method: "register",
        params: { delegation_registry_space_id: "other-space" },
      }),
    (error: unknown) =>
      error instanceof DelegationRegistryCoreError &&
      error.reason === "space_mismatch",
  );
});

test("unknown method and missing space fail closed", () => {
  assert.throws(
    () =>
      dispatchDelegationRegistry({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof DelegationRegistryCoreError &&
      error.reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchDelegationRegistry({
        space_id: " ",
        method: "register",
        params: {},
      }),
    (error: unknown) =>
      error instanceof DelegationRegistryCoreError &&
      error.reason === "space_missing",
  );
});
