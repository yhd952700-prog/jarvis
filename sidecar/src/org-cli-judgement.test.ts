import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOrgCli } from "./org-cli-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchOrgCli({ space_id: "global_legacy", method, params });
}

test("tree roots children manager counts", () => {
  const verdict = call("tree", {
    root_code: 0,
    root_truthy: false,
    teams: [
      { team_code: 1, parent_code: 0, lookup_index: 0,
        manager_truthy: true, manager_index: 0, member_count: 2 },
      { team_code: 2, parent_code: 1, lookup_index: 1,
        manager_truthy: false, manager_index: -1, member_count: 1 },
      { team_code: 3, parent_code: 0, lookup_index: 2,
        manager_truthy: true, manager_index: -1, member_count: 0 },
    ],
    total_members: 3,
  });
  assert.equal(verdict.root_is_top, true);
  assert.equal(verdict.total_teams, 3);
  const roots = verdict.roots as Array<Record<string, unknown>>;
  assert.equal(roots.length, 2);
  assert.equal((roots[0].children as unknown[]).length, 1);
  assert.equal(roots[0].manager_index, 0);
  assert.equal(roots[1].manager_index, -1);
});

test("capacity aggregation round half even", () => {
  const verdict = call("capacity", {
    team_truthy: false,
    members: [
      { team_eq: false, is_agent_truthy: true,
        capacity: { kind: "float", value: "0.125" } },
      { team_eq: false, is_agent_truthy: false,
        capacity: { kind: "int", value: "100" } },
    ],
    teams: [
      { team_eq: true, member_count: 2, member_ids_truthy: true,
        capacities: [
          { present: true, capacity: { kind: "float", value: "0.125" } },
          { present: true, capacity: { kind: "int", value: "100" } },
        ] },
    ],
  });
  assert.deepEqual(verdict.total_capacity_pct,
    { kind: "float", value: "100.12" });
  assert.equal(verdict.agent_count, 1);
  assert.equal(verdict.human_count, 1);
});

test("members filter and sort, roles count, gates", () => {
  const members = call("members", {
    team_truthy: true, role_truthy: false, is_agent_present: true,
    members: [
      { team_eq: true, role_eq: false, is_agent_eq: true,
        name_kind: "str", name_rank: 1, name_num: null },
      { team_eq: true, role_eq: false, is_agent_eq: true,
        name_kind: "str", name_rank: 0, name_num: null },
      { team_eq: false, role_eq: false, is_agent_eq: true,
        name_kind: "str", name_rank: 0, name_num: null },
    ],
  });
  assert.deepEqual(members.indices, [1, 0]);
  const roles = call("roles", {
    members: [{ role_eq: [true, false, false, false, false, false] }],
  });
  assert.deepEqual(
    (roles.roles as Array<Record<string, unknown>>).map((r) => r.count),
    [1, 0, 0, 0, 0, 0]);
  assert.equal(call("add_gate", {
    team_truthy: true, team_present: false, team_error: null,
    role_error: "ValueError", role_value: null,
  }).error, "team_not_found");
  assert.equal(call("performance", { team_truthy: false }).scope_is_org,
    true);
});

test("space guard refuses mismatch", () => {
  assert.throws(
    () => call("performance", { space_id: "other", team_truthy: false }),
    /space/);
});
