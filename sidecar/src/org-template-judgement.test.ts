import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOrgTemplate } from "./org-template-judgement.ts";

function nameFact(over: Record<string, unknown> = {}) {
  return {
    ref: null, length: 4, stripped_empty: false,
    first_control: -1, first_surrogate: -1, has_newline_tab: false,
    ...over,
  };
}

function textFact(over: Record<string, unknown> = {}) {
  return {
    ref: null, length: 2, first_control: -1, first_surrogate: -1,
    ...over,
  };
}

function nodeFact(over: Record<string, unknown> = {}) {
  return {
    depth: 1, is_dict: true, key_ref: null, key_len: 4,
    key_first_alnum: true, key_rest_ok: true, key_token: 1,
    name_get_ref: null, name: nameFact(), name_token: 1,
    sibling_group: 0, kind_get_ref: null, kind_conv_ref: null,
    kind_value: "company", desc_get_ref: null,
    description: textFact(), children_ref: null,
    children_is_list: true, iter_ref: null,
    ...over,
  };
}

function payloadParams(over: Record<string, unknown> = {}) {
  return {
    payload_is_dict: true, kind_ref: null, kind_ok: true,
    schema: { outcome: "ok", value: 1 },
    template_ref: null, template_is_dict: true,
    template_name_get_ref: null, template_name: nameFact(),
    root_ref: null, root_is_dict: true,
    nodes: [nodeFact()],
    tail: {
      template_key_ref: null, industry_get_ref: null,
      industry: textFact(), description_get_ref: null,
      description: textFact(), version_ref: null, sort_ref: null,
    },
    ...over,
  };
}

function call(method: string, params: Record<string, unknown>) {
  return dispatchOrgTemplate({
    space_id: "global_legacy", method, params,
  });
}

test("valid payload ok", () => {
  assert.deepEqual(
    call("validate_payload", payloadParams()), { outcome: "ok" });
});

test("payload head order", () => {
  assert.equal(call("validate_payload", payloadParams({
    payload_is_dict: false, kind_ok: false,
  })).code, "payload_not_dict");
  assert.equal(call("validate_payload", payloadParams({
    kind_ok: false,
  })).code, "kind_invalid");
  assert.equal(call("validate_payload", payloadParams({
    schema: { outcome: "caught" },
  })).code, "schema_missing");
  assert.equal(call("validate_payload", payloadParams({
    schema: { outcome: "ok", value: 2 },
  })).code, "schema_version");
});

test("node duplicate key and sibling", () => {
  const dup = nodeFact({ depth: 2, sibling_group: 1 });
  assert.equal(call("validate_payload", payloadParams({
    nodes: [nodeFact(), dup],
  })).code, "key_duplicate");
  const sib = nodeFact({
    depth: 2, key_token: 2, name_token: 1, sibling_group: 1,
  });
  const sib2 = nodeFact({
    depth: 2, key_token: 3, name_token: 1, sibling_group: 1,
  });
  assert.equal(call("validate_payload", payloadParams({
    nodes: [nodeFact(), sib, sib2],
  })).code, "sibling_duplicate");
});

test("name judgement order", () => {
  assert.equal(call("validate_name", {
    fact: nameFact({ first_surrogate: 0, first_control: 2 }),
  }).code, "name_surrogate");
  assert.equal(call("validate_name", {
    fact: nameFact({ has_newline_tab: true, stripped_empty: true }),
  }).code, "name_newline");
  assert.equal(call("validate_name", {
    fact: nameFact({ length: 201 }),
  }).code, "name_too_long");
  assert.deepEqual(call("validate_name", { fact: nameFact() }),
    { outcome: "ok" });
});

test("text judgement order", () => {
  assert.equal(call("validate_text", {
    fact: textFact({ length: 81, first_control: 0 }), limit: 80,
  }).code, "text_too_long");
  assert.equal(call("validate_text", {
    fact: textFact({ first_control: 0 }), limit: 80,
  }).code, "text_control");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(() => dispatchOrgTemplate({
    space_id: "global_legacy", method: "validate_name",
    params: { space_id: "other", fact: nameFact() },
  }));
  assert.throws(() => call("nope", {}));
  assert.throws(() => dispatchOrgTemplate({
    space_id: "", method: "validate_name",
    params: { fact: nameFact() },
  }));
});
