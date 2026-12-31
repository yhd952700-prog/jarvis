// Intel report judgement core tests
// (dual293 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  IntelReportCoreError,
  dispatchIntelReport,
} from "./intel-report-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchIntelReport({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, any>;
}

function base(over: Record<string, unknown> = {}) {
  return {
    quota_notes_count: 0,
    capability_custom: false,
    repo_kind_token: 90,
    advisory_kind_token: 91,
    candidates: [],
    licenses: [],
    advisories: [],
    changes: [],
    gaps: [],
    proposals: [],
    snapshots: [],
    provenance: [],
    ...over,
  };
}

function candidate(status: number, repo = 1) {
  return {
    status, lang: true, stars_none: false, commit: true,
    error: false, repo_token: repo,
  };
}

test("counts, labels and empty sections", () => {
  const verdict = judge("render", base({
    candidates: [candidate(0), candidate(1, 2),
      candidate(2, 3), candidate(3, 4)],
  }));
  assert.deepEqual(verdict.counts, [1, 1, 1]);
  assert.equal(verdict.has_candidates, true);
  assert.equal(verdict.candidate_rows[3].label, 3);
  assert.equal(verdict.has_licenses, false);
  assert.equal(verdict.quota_has_notes, false);
});

test("advisory queried-empty and fallback choices", () => {
  const verdict = judge("render", base({
    advisories: [{
      status: 0, advisory: false, eco: true, pkg: false,
      affected: false, severity: false, error: false,
      note: true, repo_token: 1, source_token: 2,
    }],
    changes: [{ pv: false, pc: true, cv: false, cc: false }],
  }));
  assert.equal(verdict.advisory_rows[0].status_kind, 0);
  assert.equal(verdict.advisory_rows[0].eco_pkg_dash, true);
  assert.equal(verdict.advisory_rows[0].error_note, 1);
  assert.deepEqual(verdict.change_rows[0], { prev: 1, curr: 2 });
});

test("gap relevance and proposal partition", () => {
  const verdict = judge("render", base({
    gaps: [
      { relevant: false, status: 0, files: true },
      { relevant: true, status: 4, files: false },
    ],
    proposals: [{ adoptable: true }, { adoptable: false }],
  }));
  assert.deepEqual(verdict.relevant, [1]);
  assert.equal(verdict.relevant_empty_note, false);
  assert.equal(verdict.gap_rows[1].label, 4);
  assert.deepEqual(verdict.adoptable, [0]);
  assert.deepEqual(verdict.rejected, [1]);
  const empty = judge("render", base({
    gaps: [{ relevant: false, status: 0, files: true }],
  }));
  assert.equal(empty.relevant_empty_note, true);
});

test("unfetched three-source dedup order", () => {
  const verdict = judge("render", base({
    candidates: [{ ...candidate(2, 7), error: false }],
    snapshots: [{
      repo_token: 7,
      details: [
        { fetched: false, resource_token: 90,
          url_token: 7, reason: true },
        { fetched: false, resource_token: 8,
          url_token: 9, reason: false },
        { fetched: true, resource_token: 8,
          url_token: 10, reason: true },
      ],
    }],
    advisories: [{
      status: 2, advisory: false, eco: false, pkg: false,
      affected: false, severity: false, error: true,
      note: false, repo_token: 7, source_token: 11,
    }],
  }));
  assert.deepEqual(
    verdict.unfetched.map((e: any) => [e.kind, e.fallback]),
    [[0, true], [1, true], [2, false]]);
});

test("provenance history branches and stamp", () => {
  const history = (over: Record<string, boolean>) => ({
    empty: false, first: false, changed: false,
    pv: false, pc: false, cv: false, cc: false,
    detected: false, ...over,
  });
  const verdict = judge("render", base({
    provenance: [
      { version: false, license: false,
        history: history({ empty: true }) },
      { version: true, license: true,
        history: history({ first: true, changed: true }) },
      { version: true, license: true,
        history: history({ changed: true, pc: true,
          detected: true }) },
      { version: true, license: true, history: history({}) },
    ],
  }));
  assert.deepEqual(
    verdict.provenance_rows.map((r: any) => r.history),
    [0, 1, 2, 3]);
  assert.equal(verdict.provenance_rows[2].prev, 1);
  assert.equal(judge("stamp", { length: 20 }).take, 15);
  assert.equal(judge("stamp", { length: 4 }).take, 4);
});

test("space guard, unknown method and bad facts refuse", () => {
  const reason = (fn: () => unknown) => {
    try {
      fn();
    } catch (error) {
      assert.ok(error instanceof IntelReportCoreError);
      return (error as IntelReportCoreError).reason;
    }
    throw new Error("expected refusal");
  };
  assert.equal(reason(() => dispatchIntelReport({
    space_id: "global_legacy", method: "render",
    params: base({ intel_report_space_id: "other" }),
  })), "space_mismatch");
  assert.equal(reason(() => judge("nope", {})), "unknown_method");
  assert.equal(
    reason(() => judge("render", base({ candidates: [{}] }))),
    "bad_facts");
  assert.equal(reason(() => dispatchIntelReport({
    method: "render", params: base(),
  })), "space_missing");
});
