import assert from "node:assert/strict";
import test from "node:test";

import {
  SemverCoreError,
  dispatchSemver,
} from "./semver-judgement.ts";

// Token facts mirror the Python adapter: digit runs
// exact, letter runs lower-cased, punctuation single,
// whitespace / other as markers. The original text
// never crosses IPC.
function tokens(text: string) {
  const out: Array<Record<string, string>> = [];
  let i = 0;
  while (i < text.length) {
    const ch = text[i];
    if (ch >= "0" && ch <= "9") {
      let j = i;
      while (j < text.length && text[j] >= "0" && text[j] <= "9") j++;
      out.push({ k: "d", v: text.slice(i, j) });
      i = j;
    } else if (/[A-Za-z]/.test(ch)) {
      let j = i;
      while (j < text.length && /[A-Za-z]/.test(text[j])) j++;
      out.push({ k: "a", v: text.slice(i, j).toLowerCase() });
      i = j;
    } else if (".-_+!".includes(ch)) {
      out.push({ k: "p", v: ch });
      i++;
    } else if (/\s/.test(ch)) {
      out.push({ k: "w", v: "" });
      i++;
    } else {
      out.push({ k: "x", v: "" });
      i++;
    }
  }
  return out;
}

function parse(text: string) {
  return dispatchSemver({
    space_id: "global_legacy",
    method: "semver_judgement",
    params: {
      op: "parse",
      kind: "str",
      tokens: tokens(text),
      int_limit: 4300,
    },
  });
}

function legacy(target: string, min: string) {
  return dispatchSemver({
    space_id: "global_legacy",
    method: "semver_judgement",
    params: {
      op: "legacy",
      error_source: null,
      truthy: true,
      target_tokens: tokens(target),
      min_kind: "str",
      min_type_name: null,
      min_tokens: tokens(min),
      int_limit: 4300,
    },
  });
}

test("parse: strict three-segment only", () => {
  assert.deepEqual(parse("1.2.3"), {
    action: "verdict",
    major: "1",
    minor: "2",
    patch: "3",
  });
  assert.deepEqual(parse("0.0.0"), {
    action: "verdict",
    major: "0",
    minor: "0",
    patch: "0",
  });
  // Canonicalisable but not strict: refuse, no cause.
  for (const text of [
    "01.2.3",
    "v1.2.3",
    "1.2",
    "1.2.3.4",
    "1!1.2.3",
    "1.2.3rc1",
    "1.2.3+local",
    "1.2.3.post1",
    "1.2.3.dev1",
  ]) {
    assert.deepEqual(
      parse(text),
      { action: "refuse", reason: "not_semver" },
      text,
    );
  }
  // Not PEP 440 at all: refuse as invalid (cause).
  for (const text of ["", "x", "1..2", "1.2.x", "1.2.3-", "é"]) {
    assert.deepEqual(
      parse(text),
      { action: "refuse", reason: "invalid" },
      text,
    );
  }
  assert.deepEqual(
    dispatchSemver({
      space_id: "global_legacy",
      method: "semver_judgement",
      params: { op: "parse", kind: "other", tokens: null, int_limit: 4300 },
    }),
    { action: "refuse", reason: "not_semver" },
  );
});

test("legacy: PEP 440 order, unknown is legacy", () => {
  assert.deepEqual(legacy("0.1.1", "0.1.2"), {
    action: "verdict",
    value: true,
  });
  assert.deepEqual(legacy("0.1.2", "0.1.2"), {
    action: "verdict",
    value: false,
  });
  assert.deepEqual(legacy("garbage", "0.1.2"), {
    action: "verdict",
    value: true,
  });
  assert.deepEqual(legacy("1.0", "garbage"), {
    action: "verdict",
    value: true,
  });
  // Full PEP 440 ordering chain.
  const chain = [
    "1.0.dev1",
    "1.0a1.dev1",
    "1.0a1",
    "1.0a1.post1",
    "1.0",
    "1.0+abc",
    "1.0.post1.dev1",
    "1.0.post1",
    "1!0.1",
  ];
  for (let i = 0; i + 1 < chain.length; i++) {
    assert.deepEqual(
      legacy(chain[i], chain[i + 1]),
      { action: "verdict", value: true },
      `${chain[i]} < ${chain[i + 1]}`,
    );
    assert.deepEqual(
      legacy(chain[i + 1], chain[i]),
      { action: "verdict", value: false },
      `${chain[i + 1]} !< ${chain[i]}`,
    );
  }
  assert.deepEqual(legacy("1.0", "1.0.0"), {
    action: "verdict",
    value: false,
  });
});

test("int limit and probe errors raise in legacy order", () => {
  const huge = "9".repeat(5000);
  assert.deepEqual(parse(`${huge}.1.2`), {
    action: "raise_int_limit",
    digits: 5000,
  });
  assert.deepEqual(legacy(`${huge}.0`, "1.0"), {
    action: "raise_int_limit",
    digits: 5000,
  });
  assert.deepEqual(
    dispatchSemver({
      space_id: "global_legacy",
      method: "semver_judgement",
      params: {
        op: "legacy",
        error_source: "bool_probe",
        truthy: null,
        target_tokens: null,
        min_kind: null,
        min_type_name: null,
        min_tokens: null,
        int_limit: 4300,
      },
    }),
    { action: "raise", source: "bool_probe" },
  );
  assert.deepEqual(
    dispatchSemver({
      space_id: "global_legacy",
      method: "semver_judgement",
      params: {
        op: "legacy",
        error_source: null,
        truthy: false,
        target_tokens: null,
        min_kind: null,
        min_type_name: null,
        min_tokens: null,
        int_limit: 4300,
      },
    }),
    { action: "verdict", value: true },
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchSemver({
        space_id: "global_legacy",
        method: "semver_judgement",
        params: {
          op: "parse",
          kind: "str",
          tokens: tokens("1.2.3"),
          int_limit: 4300,
          space_id: "other-space",
        },
      }),
    (error: unknown) =>
      error instanceof SemverCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchSemver({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof SemverCoreError &&
      error.reason === "unknown_method",
  );
});
