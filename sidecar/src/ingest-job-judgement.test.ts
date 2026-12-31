// Ingest job judgement core tests (dual283 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  IngestJobCoreError,
  dispatchIngestJob,
} from "./ingest-job-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchIngestJob({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("classify verdicts", () => {
  assert.deepEqual(
    judge("classify", {
      phase: "code", code_taken: true, message_known: true }),
    { outcome: "code", code: null, message: "known" });
  assert.deepEqual(
    judge("classify", {
      phase: "code", code_taken: true, message_known: false }),
    { outcome: "code", code: null, message: "fallback" });
  assert.deepEqual(
    judge("classify", {
      phase: "enospc", code_taken: false, enospc_taken: true }),
    { outcome: "fixed", code: "disk_full", message: "known" });
  assert.deepEqual(
    judge("classify", {
      phase: "name_token", code_taken: false,
      enospc_taken: false, name_token_taken: true }),
    { outcome: "fixed", code: "service_unavailable",
      message: "known" });
  assert.deepEqual(
    judge("classify", {
      phase: "extraction", code_taken: false,
      enospc_taken: false, name_token_taken: false,
      extraction_taken: true }),
    { outcome: "fixed", code: "extraction_failed",
      message: "known" });
  assert.deepEqual(
    judge("classify", {
      phase: "oserror", code_taken: false,
      enospc_taken: false, name_token_taken: false,
      extraction_taken: false, oserror_taken: true,
      errno_is_enospc: true }),
    { outcome: "fixed", code: "disk_full", message: "known" });
  assert.deepEqual(
    judge("classify", {
      phase: "oserror", code_taken: false,
      enospc_taken: false, name_token_taken: false,
      extraction_taken: false, oserror_taken: true,
      errno_is_enospc: false }),
    { outcome: "fixed", code: "service_unavailable",
      message: "known" });
  assert.deepEqual(
    judge("classify", {
      phase: "fallback", code_taken: false,
      enospc_taken: false, name_token_taken: false,
      extraction_taken: false, oserror_taken: false }),
    { outcome: "fixed", code: "ingest_failed", message: "known" });
});

test("progress verdicts", () => {
  assert.deepEqual(
    judge("progress", {
      phase: "succeeded", status_succeeded: true }),
    { percent_text: "100" });
  assert.deepEqual(
    judge("progress", {
      phase: "paged", status_succeeded: false,
      total_pages: 10, extracted_pages: 10, embedded_pages: 5 }),
    { percent_text: "75" });
  assert.deepEqual(
    judge("progress", {
      phase: "paged", status_succeeded: false,
      total_pages: 2, extracted_pages: 2, embedded_pages: 2 }),
    { percent_text: "99" });
  assert.deepEqual(
    judge("progress", {
      phase: "chunked", status_succeeded: false,
      total_pages: 0, total_chunks: 8, processed_chunks: 1 }),
    { percent_text: "12.5" });
  assert.deepEqual(
    judge("progress", {
      phase: "idle", status_succeeded: false,
      total_pages: 0, total_chunks: 0 }),
    { percent_text: "0" });
});

test("queue limit verdicts", () => {
  assert.deepEqual(
    judge("queue_limit", { raw_empty: true }),
    { limit_text: "32" });
  assert.deepEqual(
    judge("queue_limit", { raw_empty: false, parse_ok: false }),
    { limit_text: "32" });
  assert.deepEqual(
    judge("queue_limit", {
      raw_empty: false, parse_ok: true, value_text: "0" }),
    { limit_text: "1" });
  assert.deepEqual(
    judge("queue_limit", {
      raw_empty: false, parse_ok: true, value_text: "64" }),
    { limit_text: "64" });
});

test("refusals", () => {
  assert.throws(
    () => judge("classify", {
      phase: "code", code_taken: false, message_known: true }),
    IngestJobCoreError);
  assert.deepEqual(
    judge("progress", {
      phase: "paged", status_succeeded: false,
      total_pages: 0, extracted_pages: 0, embedded_pages: 0 }),
    { zero_division: true });
  assert.deepEqual(
    judge("progress", {
      phase: "paged", status_succeeded: false,
      total_pages: 100000, extracted_pages: -1, embedded_pages: 0 }),
    { percent_text: "-0.0" });
  assert.throws(
    () => judge("queue_limit", {
      raw_empty: false, parse_ok: true, value_text: "x" }),
    IngestJobCoreError);
  assert.throws(
    () => judge("nope", {}),
    IngestJobCoreError);
  assert.throws(
    () => dispatchIngestJob({
      space_id: "global_legacy",
      method: "queue_limit",
      params: { raw_empty: true, space_id: "other" },
    }),
    IngestJobCoreError);
});
