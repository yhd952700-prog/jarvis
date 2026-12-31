import assert from "node:assert/strict";
import test from "node:test";

import {
  DataRetentionError,
  dispatchDataRetention,
  judgeBriefs,
  judgePlan,
  judgeSettings,
} from "./data-retention.ts";

test("settings defaults and env overrides keep old judgement", () => {
  assert.deepEqual(judgeSettings({ env: {} }), {
    enabled: true,
    conversation_days: "365",
    knowledge_days: "365",
    workflow_days: "365",
    brief_days: "365",
    max_delete: "10000",
  });
  assert.deepEqual(
    judgeSettings({
      env: {
        JARVIS_RETENTION_ENABLED: "0",
        JARVIS_RETENTION_CONVERSATION_DAYS: "30",
        JARVIS_RETENTION_KNOWLEDGE_DAYS: "90",
        JARVIS_RETENTION_WORKFLOW_DAYS: "7",
        JARVIS_RETENTION_BRIEF_DAYS: "180",
        JARVIS_RETENTION_MAX_DELETE: "5",
      },
    }),
    {
      enabled: false,
      conversation_days: "30",
      knowledge_days: "90",
      workflow_days: "7",
      brief_days: "180",
      max_delete: "5",
    },
  );
  // Python int() shape: sign, underscores, unicode digits, blanks.
  const shaped = judgeSettings({
    env: {
      JARVIS_RETENTION_CONVERSATION_DAYS: " +1_000 ",
      JARVIS_RETENTION_KNOWLEDGE_DAYS: "٣٠",
      JARVIS_RETENTION_WORKFLOW_DAYS: "  ",
    },
  });
  assert.equal(shaped.conversation_days, "1000");
  assert.equal(shaped.knowledge_days, "30");
  assert.equal(shaped.workflow_days, "365");
});

test("settings invalid values refuse with exact old messages", () => {
  assert.throws(
    () =>
      judgeSettings({
        env: { JARVIS_RETENTION_CONVERSATION_DAYS: "0" },
      }),
    (error: unknown) =>
      error instanceof DataRetentionError &&
      error.reason === "invalid_settings" &&
      error.message ===
        "JARVIS_RETENTION_CONVERSATION_DAYS must be >= 1 day, got 0",
  );
  assert.throws(
    () =>
      judgeSettings({
        env: { JARVIS_RETENTION_CONVERSATION_DAYS: "abc" },
      }),
    /must be an integer number of days, got 'abc'/,
  );
  assert.throws(
    () => judgeSettings({ env: { JARVIS_RETENTION_MAX_DELETE: "-1" } }),
    /JARVIS_RETENTION_MAX_DELETE must be >= 1, got -1/,
  );
});

test("plan cutoffs match old epoch/text/date shapes", () => {
  const plan = judgePlan({
    settings: {
      enabled: true,
      conversation_days: 365,
      knowledge_days: 365,
      workflow_days: 365,
      brief_days: 365,
      max_delete: 10000,
    },
    now_epoch: Date.UTC(2026, 11, 1, 12, 0, 0) / 1000,
    wall: { year: 2026, month: 12, day: 1, hour: 12, minute: 0, second: 0 },
  });
  assert.equal(plan.knowledge_text_cutoff, "2025-12-01 12:00:00");
  assert.equal(plan.brief_date_cutoff, "2025-12-01");
  assert.equal(
    plan.conversation_epoch_cutoff,
    Date.UTC(2025, 11, 1, 12, 0, 0) / 1000,
  );
  assert.equal(plan.workflow_epoch_cutoff, plan.conversation_epoch_cutoff);
});

test("plan refuses below-floor settings dict (fail closed)", () => {
  assert.throws(
    () =>
      judgePlan({
        settings: { conversation_days: 0 },
        now_epoch: 0,
        wall: { year: 2026, month: 1, day: 1, hour: 0, minute: 0, second: 0 },
      }),
    (error: unknown) =>
      error instanceof DataRetentionError &&
      error.reason === "invalid_settings",
  );
});

test("briefs expiry keeps unparseable dates, raw run comparison", () => {
  const verdict = judgeBriefs({
    cutoff_date: "2025-12-01",
    file_stems: ["2025-11-30", "2025-12-01", "not-a-date", "2025-2-9"],
    run_dates: ["2025-11-30", null, "garbage", "2025-2-9", "2026-01-01"],
  });
  // File stems compare zero-padded ISO; run dates compare the raw
  // string, so "2025-2-9" is NOT < "2025-12-01" lexicographically.
  assert.deepEqual(verdict.expired_file_indexes, [0, 3]);
  assert.deepEqual(verdict.expired_run_indexes, [0]);
});

test("dispatch space guard refuses cross-space claims", () => {
  assert.throws(
    () =>
      dispatchDataRetention({
        space_id: "global_legacy",
        method: "settings",
        params: { env: {}, retention_space_id: "space-b" },
      }),
    (error: unknown) =>
      error instanceof DataRetentionError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchDataRetention({ space_id: "", method: "settings", params: {} }),
    /space_id is required/,
  );
  const ok = dispatchDataRetention({
    space_id: "global_legacy",
    method: "settings",
    params: { env: {} },
  });
  assert.equal(ok.enabled, true);
});
