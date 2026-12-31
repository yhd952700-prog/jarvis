import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSessionLifecycle } from "./session-lifecycle-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchSessionLifecycle({
    space_id: "global_legacy",
    method: "session_lifecycle",
    params,
  });
}

// Alphabet "0falseno": symbol = index + 1, 0 = other char.
function symbols(text: string): number[] {
  const alphabet = "0falseno";
  return [...text].map((ch) => alphabet.indexOf(ch) + 1);
}

test("enabled env flag selection", () => {
  for (const off of ["0", "false", "no", "off"]) {
    assert.deepEqual(
      call({ phase: "enabled", symbols: symbols(off) }),
      { action: "enabled", enabled: false },
    );
  }
  for (const on of ["", "1", "true", "yes", "on", "falsey", "of"]) {
    assert.deepEqual(
      call({ phase: "enabled", symbols: symbols(on) }),
      { action: "enabled", enabled: true },
    );
  }
  assert.deepEqual(
    call({ phase: "enabled", error_source: "env_get" }),
    { action: "raise", source: "env_get" },
  );
});

test("title source validation probe order", () => {
  assert.deepEqual(
    call({
      phase: "validate_source",
      kind: "title",
      probes: [{ eq: false }, { eq: true }],
    }),
    { action: "valid" },
  );
  assert.deepEqual(
    call({
      phase: "validate_source",
      kind: "auto",
      probes: [{ eq: false }, { eq: false }],
    }),
    { action: "invalid" },
  );
  assert.deepEqual(
    call({
      phase: "validate_source",
      kind: "title",
      probes: [{ eq: false }, { error: "eq_1" }, { eq: true }],
    }),
    { action: "raise", source: "eq_1" },
  );
});

test("auto title allowed selection", () => {
  assert.deepEqual(
    call({ phase: "auto_title_allowed", eq_user: true, title_truthy: true }),
    { action: "allowed", allowed: false },
  );
  assert.deepEqual(
    call({ phase: "auto_title_allowed", eq_user: true, title_truthy: false }),
    { action: "allowed", allowed: true },
  );
  // Non-user source ignores a title probe error (short-circuit).
  assert.deepEqual(
    call({
      phase: "auto_title_allowed",
      eq_user: false,
      title_error: "title_strip",
    }),
    { action: "allowed", allowed: true },
  );
  assert.deepEqual(
    call({
      phase: "auto_title_allowed",
      eq_user: true,
      title_error: "title_strip",
    }),
    { action: "raise", source: "title_strip" },
  );
});

test("next title lineage first free slot", () => {
  assert.deepEqual(
    call({ phase: "next_title", base_empty: false, items: [] }),
    { action: "title", n: 0 },
  );
  assert.deepEqual(
    call({
      phase: "next_title",
      base_empty: false,
      items: [{ match: 1 }, { match: 2 }, { match: 4 }],
    }),
    { action: "title", n: 3 },
  );
  assert.deepEqual(
    call({
      phase: "next_title",
      base_empty: true,
      items: [{ error: "item_0" }],
    }),
    { action: "empty_base" },
  );
  assert.deepEqual(
    call({
      phase: "next_title",
      base_empty: false,
      items: [{ match: 1 }, { error: "item_1" }],
    }),
    { action: "raise", source: "item_1" },
  );
});

test("clean label collapse strip cap segments", () => {
  // "  ab   cd  " classes: ws=1 other=0
  const classes = [1, 1, 0, 0, 1, 1, 1, 0, 0, 1, 1];
  assert.deepEqual(call({ phase: "clean_label", classes }), {
    action: "clean",
    segments: [[2, 4], [-1, -1], [7, 9]],
  });
  assert.deepEqual(call({ phase: "clean_label", classes: [1, 1] }), {
    action: "clean",
    segments: [],
  });
  const long = new Array(200).fill(0);
  assert.deepEqual(call({ phase: "clean_label", classes: long }), {
    action: "clean",
    segments: [[0, 120]],
  });
  // Cap may end exactly on the collapsed space.
  const edge = [...new Array(119).fill(0), 1, 1, 0];
  assert.deepEqual(call({ phase: "clean_label", classes: edge }), {
    action: "clean",
    segments: [[0, 119], [-1, -1]],
  });
});

test("clean end reason default", () => {
  assert.deepEqual(call({ phase: "clean_reason", classes: [1] }), {
    action: "default",
    take: 5,
  });
  assert.deepEqual(call({ phase: "clean_reason", classes: [0, 0] }), {
    action: "clean",
    segments: [[0, 2]],
  });
});

test("safe component strip cap digest selection", () => {
  // class 0 replace, 1 keep, 2 dot, 3 underscore
  assert.deepEqual(
    call({ phase: "safe_component", classes: [1, 1, 3, 1] }),
    {
      action: "component",
      start: 0,
      end: 4,
      use_session: false,
      needs_digest: false,
    },
  );
  // "..a/b.." -> strip dots, slash replaced inside: changed, digest.
  assert.deepEqual(
    call({ phase: "safe_component", classes: [2, 2, 1, 0, 1, 2, 2] }),
    {
      action: "component",
      start: 2,
      end: 5,
      use_session: false,
      needs_digest: true,
    },
  );
  assert.deepEqual(call({ phase: "safe_component", classes: [] }), {
    action: "component",
    start: 0,
    end: 0,
    use_session: true,
    needs_digest: true,
  });
  const long = new Array(200).fill(1);
  assert.deepEqual(call({ phase: "safe_component", classes: long }), {
    action: "component",
    start: 0,
    end: 96,
    use_session: false,
    needs_digest: true,
  });
});

test("space guard and unknown phase", () => {
  assert.throws(
    () =>
      dispatchSessionLifecycle({
        space_id: "global_legacy",
        method: "session_lifecycle",
        params: { phase: "enabled", symbols: [], space_id: "other" },
      }),
    /space/,
  );
  assert.throws(() => call({ phase: "nope" }), /unknown/);
});
