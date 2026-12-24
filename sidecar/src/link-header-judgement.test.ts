import assert from "node:assert/strict";
import test from "node:test";

import {
  LinkHeaderCoreError,
  dispatchLinkHeader,
} from "./link-header-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchLinkHeader({
    space_id: "global_legacy",
    method: "link_header_judgement",
    params,
  });
}

const ok = {
  phase: "parse",
  is_str: true,
  length: 64,
  has_control: false,
  strip_empty: false,
  entries_count: 2,
  entry_status: ["valid", "valid"],
};

test("gates in old order", () => {
  assert.deepEqual(
    call({ phase: "rel", wanted_error: true, is_str: false }),
    { action: "raise_probe" },
  );
  assert.deepEqual(call({ phase: "parse", is_str: false }), {
    action: "error_type",
  });
  assert.deepEqual(call({ ...ok, length: 8193 }), {
    action: "error_too_long",
  });
  // Boundary: exactly the limit is not too long.
  assert.deepEqual(call({ ...ok, length: 8192 }), {
    action: "entries",
  });
  assert.deepEqual(call({ ...ok, has_control: true }), {
    action: "error_control",
  });
  assert.deepEqual(call({ ...ok, strip_empty: true }), {
    action: "empty",
  });
  assert.deepEqual(
    call({ ...ok, phase: "rel", strip_empty: true }),
    { action: "none" },
  );
  assert.deepEqual(call({ ...ok, httpx_error: true }), {
    action: "raise_probe",
  });
  assert.deepEqual(
    call({ ...ok, entries_count: 0, entry_status: [] }),
    { action: "error_no_entries" },
  );
  assert.deepEqual(
    call({ ...ok, entry_status: ["valid", "invalid"] }),
    { action: "error_entry_url", index: 1 },
  );
  assert.deepEqual(
    call({ ...ok, entry_status: ["probe_error"] }),
    { action: "raise_probe" },
  );
});

test("rel and query selection", () => {
  const rel = {
    ...ok,
    phase: "rel",
    wanted_hash: "next-hash",
    rel_token_hashes: [["prev-hash"], ["next-hash", "x"]],
    rel_match_fallback: [false, false],
  };
  assert.deepEqual(call(rel), { action: "url", index: 1 });
  assert.deepEqual(call({ ...rel, wanted_hash: "nope" }), {
    action: "none",
  });
  assert.deepEqual(
    call({ ...rel, rel_probe_error_index: 0 }),
    { action: "raise_probe" },
  );
  const query = {
    ...rel,
    phase: "query",
    param_hash: "page-hash",
    query_keys: [
      { hash: "x-hash", count: 1 },
      { hash: "page-hash", count: 2 },
    ],
  };
  assert.deepEqual(call(query), {
    action: "query_value",
    index: 1,
  });
  assert.deepEqual(call({ ...query, param_hash: "nope" }), {
    action: "none",
  });
  assert.deepEqual(
    call({ ...query, query_probe_error: true }),
    { action: "raise_probe" },
  );
});

test("space guard and bad phase/method", () => {
  assert.throws(
    () =>
      dispatchLinkHeader({
        space_id: "sp1",
        method: "link_header_judgement",
        params: { phase: "parse", space_id: "sp2" },
      }),
    LinkHeaderCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), LinkHeaderCoreError);
  assert.throws(
    () =>
      dispatchLinkHeader({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    LinkHeaderCoreError,
  );
  assert.throws(
    () =>
      dispatchLinkHeader({
        method: "link_header_judgement",
        params: { phase: "parse" },
      }),
    LinkHeaderCoreError,
  );
});
