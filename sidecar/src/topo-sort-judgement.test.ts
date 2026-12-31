import assert from "node:assert/strict";
import test from "node:test";

import {
  TopoSortCoreError,
  dispatchTopoSort,
} from "./topo-sort-judgement.ts";

// Facts mirror the Python adapter: node indices and
// probe outcomes only. Node names never cross IPC.
function call(method: string, params: Record<string, unknown>) {
  return dispatchTopoSort({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("nodes phase refuses shape in legacy order", () => {
  assert.deepEqual(
    call("topological_order", {
      phase: "nodes",
      error_source: null,
      nodes: [
        { is_str: true, nonempty: true, error: false },
        { is_str: false, nonempty: null, error: false },
      ],
    }),
    { action: "shape_error", index: 1 },
  );
  assert.deepEqual(
    call("topological_order", {
      phase: "nodes",
      error_source: "nodes_probe",
      nodes: [],
    }),
    { action: "raise", source: "nodes_probe" },
  );
  assert.deepEqual(
    call("topological_order", {
      phase: "nodes",
      error_source: null,
      nodes: [{ is_str: true, nonempty: true, error: false }],
    }),
    { action: "proceed" },
  );
});

test("deps phase dedupes, drops external, detects conflict", () => {
  assert.deepEqual(
    call("topological_order", {
      phase: "deps",
      error_source: null,
      occurrence: 0,
      dep_indices: [-1, 1, 1],
      prior_graph: [],
    }),
    { action: "proceed", deps: [1] },
  );
  assert.deepEqual(
    call("topological_order", {
      phase: "deps",
      error_source: null,
      occurrence: 0,
      dep_indices: [1],
      prior_graph: [[0, [2]]],
    }),
    { action: "conflict", index: 0 },
  );
});

test("order phase keeps graphlib batching and cycle report", () => {
  // a=0,b=1,c=2,d=3; a<-c, b<-c (predecessors c)
  assert.deepEqual(
    call("topological_order", {
      phase: "order",
      mode: "order",
      graph: [[0, [2]], [1, [2]], [2, []], [3, []]],
      input_indices: [0, 1, 2, 3],
    }),
    { action: "order", order: [2, 3, 0, 1] },
  );
  assert.deepEqual(
    call("topological_order", {
      phase: "order",
      mode: "order",
      graph: [[0, [1]], [1, [0]]],
      input_indices: [0, 1],
    }),
    { action: "cycle", cycle: [0, 1, 0] },
  );
  assert.deepEqual(
    call("has_cycle", {
      phase: "order",
      mode: "has_cycle",
      graph: [[0, [0]]],
      input_indices: [0],
    }),
    { action: "has_cycle", value: true },
  );
  assert.deepEqual(
    call("topological_order_best_effort", {
      phase: "order",
      mode: "best_effort",
      graph: [[0, [1]], [1, [0]], [2, [0]], [3, []]],
      input_indices: [0, 1, 2, 3],
    }),
    { action: "order", order: [3, 0, 1, 2] },
  );
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchTopoSort({
        space_id: "global_legacy",
        method: "topological_order",
        params: { phase: "nodes", space_id: "other", nodes: [] },
      }),
    (error: unknown) =>
      error instanceof TopoSortCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () => call("nope", { phase: "nodes", nodes: [] }),
    (error: unknown) =>
      error instanceof TopoSortCoreError &&
      error.reason === "unknown_method",
  );
});
