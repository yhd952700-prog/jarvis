import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchIntelProposal,
  IntelProposalError,
  judgeAdoptable,
  judgeBuild,
} from "./intel-proposal.ts";

function build(
  allowed: boolean,
  requiresNote: boolean,
  statuses: string[],
): Record<string, unknown> {
  return judgeBuild({
    candidate: { name: "acme-lib", repo_url: "https://github.com/acme/lib" },
    decision: {
      allowed,
      requires_note: requiresNote,
      license_id: "MIT",
      verdict: "permissive",
      category: "runtime",
      reason: "宽松许可证",
    },
    findings: statuses.map((status) => ({ status })),
    created_at: "2026-12-19T00:00:00Z",
  }).proposal as Record<string, unknown>;
}

test("licence not adoptable is never adoptable, borrow only", () => {
  const p = build(false, false, ["missing"]);
  assert.equal(p.adoptable, false);
  assert.equal(p.strategy, "仅借鉴设计");
  assert.equal(p.effort, "高");
  assert.equal(p.risk, "高：许可证不可采用");
  assert.equal(p.license_conclusion, "宽松许可证");
  assert.equal(
    p.summary,
    "acme-lib 不进入建议采用列表；许可证结论：MIT / permissive",
  );
  assert.equal(p.repo_url, "https://github.com/acme/lib");
  assert.equal(p.created_at, "2026-12-19T00:00:00Z");
  assert.equal(p.disclaimer, "由 AI 生成，未经人工复核");
});

test("missing or fake gap proposes adopt with high effort", () => {
  for (const statuses of [["missing"], ["fake"], ["existing", "partial", "fake"]]) {
    const p = build(true, false, statuses);
    assert.equal(p.strategy, "采用");
    assert.equal(p.effort, "高");
    assert.equal(p.adoptable, true);
    assert.equal(p.risk, "低");
  }
});

test("partial-only gap proposes adapt with medium effort", () => {
  const p = build(true, true, ["existing", "partial"]);
  assert.equal(p.strategy, "改造");
  assert.equal(p.effort, "中");
  assert.equal(p.risk, "中：许可证需要注明约束");
  assert.equal(
    p.license_conclusion,
    "MIT / permissive / runtime：宽松许可证",
  );
  assert.equal(
    p.summary,
    "acme-lib 建议策略为「改造」；对照能力 2 项（缺失/半成品由缺口分析给出）",
  );
});

test("no gap proposes borrow with low effort", () => {
  for (const statuses of [[], ["existing"], ["existing", "existing"]]) {
    const p = build(true, false, statuses);
    assert.equal(p.strategy, "仅借鉴设计");
    assert.equal(p.effort, "低");
    assert.equal(p.adoptable, true);
  }
});

test("unknown status counts as no gap", () => {
  const p = build(true, false, ["unknown-status"]);
  assert.equal(p.strategy, "仅借鉴设计");
  assert.equal(p.effort, "低");
});

test("adoptable indices keep order, python truthiness", () => {
  assert.deepEqual(
    judgeAdoptable({ adoptable: [true, false, 1, 0, "x", "", null] }),
    { indices: [0, 2, 4] },
  );
  assert.deepEqual(judgeAdoptable({ adoptable: [] }), { indices: [] });
});

test("dispatch space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchIntelProposal({ method: "build", params: {} }),
    (err: unknown) =>
      err instanceof IntelProposalError && err.reason === "space_missing",
  );
  assert.throws(
    () =>
      dispatchIntelProposal({
        space_id: "space-a",
        method: "build",
        params: { proposal_space_id: "space-b", findings: [] },
      }),
    (err: unknown) =>
      err instanceof IntelProposalError && err.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchIntelProposal({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (err: unknown) =>
      err instanceof IntelProposalError && err.reason === "unknown_method",
  );
  const ok = dispatchIntelProposal({
    space_id: "global_legacy",
    method: "adoptable",
    params: { adoptable: [false, true] },
  });
  assert.deepEqual(ok, { indices: [1] });
});
