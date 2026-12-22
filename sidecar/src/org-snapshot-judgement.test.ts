import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOrgSnapshot } from "./org-snapshot-judgement.ts";

function nodes(params: Record<string, unknown>) {
  return dispatchOrgSnapshot({
    space_id: "global_legacy",
    method: "validate_nodes",
    params,
  });
}

function nodeFact(over: Record<string, unknown> = {}) {
  return {
    is_dict: true, token: 1, parent_token: 0, kind: "company",
    name_present: true, numeric: "ok", captured: null, ...over,
  };
}

test("valid nodes pass", () => {
  assert.deepEqual(
    nodes({ structure_ok: true, nodes: [nodeFact()] }),
    { outcome: "ok" },
  );
});

test("structure invalid decides first", () => {
  assert.equal(
    nodes({ structure_ok: false, nodes: [nodeFact({ kind: "bogus" })] }).code,
    "structure_invalid",
  );
});

test("duplicate token and bad kind refuse", () => {
  assert.equal(
    nodes({ structure_ok: true, nodes: [nodeFact(), nodeFact()] }).code,
    "node_invalid",
  );
  assert.equal(
    nodes({ structure_ok: true, nodes: [nodeFact({ kind: "bogus" })] }).code,
    "node_invalid",
  );
});

test("parent missing before cycle", () => {
  const r = nodes({
    structure_ok: true,
    nodes: [
      nodeFact({ token: 1, parent_token: 2 }),
      nodeFact({ token: 2, parent_token: 1 }),
      nodeFact({ token: 3, parent_token: 99 }),
    ],
  });
  assert.equal(r.code, "parent_missing");
});

test("cycle refuses", () => {
  const r = nodes({
    structure_ok: true,
    nodes: [
      nodeFact({ token: 1, parent_token: 2 }),
      nodeFact({ token: 2, parent_token: 1 }),
    ],
  });
  assert.equal(r.code, "cycle");
});

test("space claim mismatch and unknown method refused", () => {
  assert.throws(
    () =>
      dispatchOrgSnapshot({
        space_id: "global_legacy",
        method: "validate_nodes",
        params: { structure_ok: true, nodes: [], org_snapshot_space_id: "x" },
      }),
    /space/,
  );
  assert.throws(
    () =>
      dispatchOrgSnapshot({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown org snapshot/,
  );
});
