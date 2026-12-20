import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchWorkflowDefinition,
  normaliseDefinition,
  WorkflowDefinitionError,
} from "./workflow-definition.ts";

const valid = () => ({
  name: " 流程 ",
  nodes: [
    { id: "start", type: "start" },
    { id: "work", type: "agent", config: { instruction: " do ", timeout_seconds: "900" } },
    { id: "end", type: "end" },
  ],
  edges: [
    { from: "start", to: "work" },
    { from: "work", to: "end", condition: { field: "steps.work.ok", op: "truthy" } },
  ],
});

test("normalises defaults, labels, positions and triggers", () => {
  const out = normaliseDefinition(valid(), "owner", "creator") as any;
  assert.equal(out.name, "流程");
  assert.equal(out.schema_version, 1);
  assert.equal(out.enabled, true);
  assert.equal(out.owner_account_id, "owner");
  assert.equal(out.nodes[1].name, "Agent 执行");
  assert.equal(out.nodes[1].config.instruction, "do");
  assert.equal(out.nodes[1].config.timeout_seconds, 900);
  assert.equal(out.nodes[1].config.wait, true);
  assert.deepEqual(out.nodes[0].position, { x: 80, y: 60 });
  assert.deepEqual(out.triggers, [{ type: "manual" }]);
  assert.equal(out.edges[0].id, "e1");
});

test("refuses cycles, duplicate ids and parallel approval", () => {
  const cyclic: any = valid();
  cyclic.edges.push({ from: "end", to: "start" });
  assert.throws(() => normaliseDefinition(cyclic), (e: any) => e instanceof WorkflowDefinitionError);
  const dup: any = valid();
  dup.nodes.push({ id: "work", type: "notify" });
  assert.throws(() => normaliseDefinition(dup), (e: any) => e.reason === "duplicate_node_id");
  const parallel = {
    name: "p",
    nodes: [
      { id: "s", type: "start" }, { id: "p", type: "parallel" },
      { id: "a", type: "approval" }, { id: "j", type: "join" }, { id: "e", type: "end" },
    ],
    edges: [
      { from: "s", to: "p" }, { from: "p", to: "a" },
      { from: "a", to: "j" }, { from: "j", to: "e" },
    ],
  };
  assert.throws(() => normaliseDefinition(parallel), (e: any) => e.reason === "invalid_graph");
});

test("refuses bad condition, trigger and branch shape", () => {
  const bad: any = valid();
  bad.edges[1].condition = { field: "x", op: "regex" };
  assert.throws(() => normaliseDefinition(bad), (e: any) => e.reason === "invalid_condition");
  const trig: any = valid();
  trig.triggers = [{ type: "daily", at: "25:00" }];
  assert.throws(() => normaliseDefinition(trig), (e: any) => e.reason === "invalid_trigger");
  const branch: any = valid();
  branch.nodes.splice(2, 0, { id: "note", type: "notify" });
  branch.edges = [
    { from: "start", to: "work" }, { from: "start", to: "note" },
    { from: "work", to: "end" }, { from: "note", to: "end" },
  ];
  assert.throws(() => normaliseDefinition(branch), (e: any) => e.reason === "invalid_graph");
});

test("space guard: envelope required, cross-space claims refused", () => {
  const ok = dispatchWorkflowDefinition({
    space_id: "global_legacy", method: "normalise_definition",
    params: { definition: valid(), owner_account_id: "o", created_by: "c" },
  }) as any;
  assert.equal(ok.definition.name, "流程");
  assert.throws(
    () => dispatchWorkflowDefinition({ method: "normalise_definition", params: { definition: valid() } }),
    (e: any) => e.reason === "space_missing",
  );
  assert.throws(
    () => dispatchWorkflowDefinition({
      space_id: "global_legacy", method: "normalise_definition",
      params: { space_id: "other", definition: valid() },
    }),
    (e: any) => e.reason === "space_mismatch",
  );
  const claimed: any = valid();
  claimed.variables = { space_id: "other" };
  assert.throws(
    () => dispatchWorkflowDefinition({
      space_id: "global_legacy", method: "normalise_definition",
      params: { definition: claimed },
    }),
    (e: any) => e.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchWorkflowDefinition({ space_id: "s", method: "nope", params: {} }),
    (e: any) => e.reason === "unknown_method",
  );
});
