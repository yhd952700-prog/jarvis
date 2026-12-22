import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRegistryFields } from "./registry-field-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchRegistryFields({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, any>;
}

const avatar = {
  convert_error: false,
  is_empty: false,
  is_custom: false,
  in_mascot: false,
  allow_chief: false,
  is_chief: false,
  error_step: -1,
};

const scope = {
  convert_error: false,
  is_empty: false,
  in_scopes: false,
  error_step: -1,
};

test("avatar: empty, custom and mascot pass", () => {
  assert.equal(judge("avatar_id", { ...avatar, is_empty: true }).outcome, "ok");
  assert.equal(judge("avatar_id", { ...avatar, is_custom: true }).outcome, "ok");
  assert.equal(judge("avatar_id", { ...avatar, in_mascot: true }).outcome, "ok");
});

test("avatar: chief only when allowed, else invalid", () => {
  assert.equal(judge("avatar_id", {
    ...avatar, allow_chief: true, is_chief: true,
  }).outcome, "ok");
  assert.equal(judge("avatar_id", {
    ...avatar, allow_chief: false, is_chief: true,
  }).outcome, "invalid");
  assert.equal(judge("avatar_id", {
    ...avatar, allow_chief: true, is_chief: false,
  }).outcome, "invalid");
  assert.equal(judge("avatar_id", avatar).outcome, "invalid");
});

test("avatar: conversion and probe errors replay in old order", () => {
  assert.deepEqual(judge("avatar_id", {
    ...avatar, convert_error: true, error_step: 0,
  }), { outcome: "error", fact: "convert" });
  // An earlier pass wins over a later probe that old code never ran.
  assert.equal(judge("avatar_id", {
    ...avatar, is_empty: true, error_step: 3,
  }).outcome, "ok");
  assert.deepEqual(judge("avatar_id", {
    ...avatar, error_step: 2,
  }), { outcome: "error", fact: "custom" });
  assert.deepEqual(judge("avatar_id", {
    ...avatar, error_step: 3,
  }), { outcome: "error", fact: "mascot" });
  assert.deepEqual(judge("avatar_id", {
    ...avatar, allow_chief: true, error_step: 5,
  }), { outcome: "error", fact: "chief" });
});

test("memory scope: empty defaults, known passes, unknown invalid", () => {
  assert.equal(judge("memory_scope", {
    ...scope, is_empty: true,
  }).outcome, "default");
  assert.equal(judge("memory_scope", {
    ...scope, in_scopes: true,
  }).outcome, "ok");
  assert.equal(judge("memory_scope", scope).outcome, "invalid");
});

test("memory scope: errors replay, default wins over later probe", () => {
  assert.deepEqual(judge("memory_scope", {
    ...scope, convert_error: true, error_step: 0,
  }), { outcome: "error", fact: "convert" });
  assert.equal(judge("memory_scope", {
    ...scope, is_empty: true, error_step: 2,
  }).outcome, "default");
  assert.deepEqual(judge("memory_scope", {
    ...scope, error_step: 2,
  }), { outcome: "error", fact: "scopes" });
});

test("space guard and unknown method", () => {
  assert.throws(() => dispatchRegistryFields({
    space_id: "global_legacy",
    method: "avatar_id",
    params: { ...avatar, registry_fields_space_id: "sp-other" },
  }), /space/);
  assert.throws(() => judge("nope", {}), /unknown registry field method/);
});
