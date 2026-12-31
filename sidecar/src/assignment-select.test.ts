import assert from "node:assert/strict";
import test from "node:test";
import { dispatchAssignmentSelect } from "./assignment-select.ts";

function member(over: Record<string, unknown> = {}) {
  return {
    hidden: false,
    id_code: 0,
    id_rank: 0,
    job: "",
    skills_kind: "list",
    skills: [],
    reputation: { kind: "none", text: "" },
    current_load: { kind: "falsy", text: "" },
    order_index: { kind: "falsy", text: "" },
    ...over,
  };
}

function task(over: Record<string, unknown> = {}) {
  return {
    synthesis: false,
    preassigned_code: -1,
    preassigned_truthy: false,
    required_skill: "",
    task_type_kind: "str",
    task_type: "general",
    ...over,
  };
}

function plan(params: Record<string, unknown>) {
  return dispatchAssignmentSelect({
    space_id: "global_legacy",
    method: "plan",
    params,
  }) as {
    needs: { task_index: number; candidates: number[] }[];
    verdict: { results: unknown[] } | null;
    error?: { code: string; task_index: number };
  };
}

test("single job-keyword hit is a direct assignment", () => {
  const out = plan({
    chooser_present: false,
    members: [
      member({ id_code: 0, id_rank: 1, job: "市场调研" }),
      member({ id_code: 1, id_rank: 0, job: "文案编辑" }),
    ],
    tasks: [task({ task_type: "research" })],
  });
  assert.deepEqual(out.needs, []);
  assert.deepEqual(out.verdict?.results, [
    { skip: false, clear: false, chosen_code: 0, reason_code: "direct" },
  ]);
});

test("required skill shadows job keywords; skill in job text counts", () => {
  const out = plan({
    chooser_present: false,
    members: [
      member({ id_code: 0, id_rank: 0, job: "市场调研" }),
      member({ id_code: 1, id_rank: 1, job: "工程师", skills: [" Python "] }),
    ],
    tasks: [task({ task_type: "research", required_skill: "Python" })],
  });
  assert.deepEqual(out.verdict?.results, [
    { skip: false, clear: false, chosen_code: 1, reason_code: "direct" },
  ]);
});

test("preassigned outside pool is refused without reassignment", () => {
  const out = plan({
    chooser_present: false,
    members: [member({ job: "市场调研" })],
    tasks: [
      task({
        task_type: "research",
        preassigned_code: -1,
        preassigned_truthy: true,
      }),
    ],
  });
  assert.deepEqual(out.verdict?.results, [
    {
      skip: false,
      clear: true,
      chosen_code: -1,
      reason_code: "preassigned_not_in_pool",
    },
  ]);
});

test("chooser need carries candidate indices in pool order", () => {
  const out = plan({
    chooser_present: true,
    members: [
      member({ id_code: 0, id_rank: 0, job: "市场调研" }),
      member({ id_code: 1, id_rank: 1, job: "情报搜索", hidden: true }),
      member({ id_code: 2, id_rank: 2, job: "研究员" }),
    ],
    tasks: [task({ task_type: "research" })],
  });
  assert.deepEqual(out.needs, [{ task_index: 0, candidates: [0, 2] }]);
  assert.equal(out.verdict, null);
});

test("reputation minus load, tie keeps order/id rank, load accumulates", () => {
  const out = plan({
    chooser_present: false,
    members: [
      member({
        id_code: 0,
        id_rank: 1,
        reputation: { kind: "float", text: "0.9" },
      }),
      member({
        id_code: 1,
        id_rank: 0,
        reputation: { kind: "float", text: "0.9" },
      }),
    ],
    tasks: [task(), task(), task()],
  });
  const codes = (out.verdict?.results as { chosen_code: number }[]).map(
    (r) => r.chosen_code,
  );
  // Equal scores: lower id rank first, then load penalty flips.
  assert.deepEqual(codes, [1, 0, 1]);
});

test("synthesis tasks skip; empty pool yields none", () => {
  const out = plan({
    chooser_present: false,
    members: [],
    tasks: [task({ synthesis: true }), task()],
  });
  assert.deepEqual(out.verdict?.results, [
    { skip: true, clear: false, chosen_code: -1, reason_code: "" },
    { skip: false, clear: false, chosen_code: -1, reason_code: "none" },
  ]);
});

test("weird-type errors keep old codes and task order", () => {
  const out = plan({
    chooser_present: false,
    members: [member({ skills_kind: "non_iterable", job: "工程师" })],
    tasks: [task({ required_skill: "Python" })],
  });
  assert.deepEqual(out.error, { code: "type", task_index: 0 });
});

test("substitute prefers same job, excludes tried and lead", () => {
  const out = dispatchAssignmentSelect({
    space_id: "global_legacy",
    method: "substitute",
    params: {
      members: [
        member({ id_code: 0, id_rank: 0, job: "市场调研" }),
        member({ id_code: 1, id_rank: 1, job: "情报搜索" }),
        member({
          id_code: 2,
          id_rank: 2,
          job: "文案编辑",
          reputation: { kind: "float", text: "1" },
        }),
      ],
      tried_codes: [0],
      lead_code: -1,
      task_type_kind: "str",
      task_type: "research",
    },
  }) as { chosen_code: number };
  assert.equal(out.chosen_code, 1);
});

test("payload space claim must match the envelope", () => {
  assert.throws(
    () =>
      dispatchAssignmentSelect({
        space_id: "global_legacy",
        method: "plan",
        params: { space_id: "other", members: [], tasks: [] },
      }),
    /space/,
  );
});
