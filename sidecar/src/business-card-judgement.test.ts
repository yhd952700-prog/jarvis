import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchBusinessCard,
} from "./business-card-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchBusinessCard({
    space_id: "global_legacy", method: "business_card", params,
  });
}

function line(overrides: Record<string, unknown> = {}) {
  return {
    value_index: 0,
    len: 2,
    has_fullwidth_colon: false,
    has_colon: false,
    has_digit: false,
    has_at: false,
    has_email: false,
    org_hint: false,
    title_hint: false,
    labels: [
      { candidates: [{ starts: false, value_index: -1 }] },
      { candidates: [
        { starts: false, value_index: -1 },
        { starts: false, value_index: -1 }] },
      { candidates: [
        { starts: false, value_index: -1 },
        { starts: false, value_index: -1 }] },
      { candidates: [{ starts: false, value_index: -1 }] },
    ],
    emails: [],
    website_index: -1,
    phones: [],
    ...overrides,
  };
}

test("empty text refuses", () => {
  assert.equal(call({
    phase: "parse_text", raw_nonempty: false, lines: [],
  }).action, "refuse_empty");
});

test("name selection, warnings, email line dedup quirk", () => {
  const verdict = call({
    phase: "parse_text",
    raw_nonempty: true,
    lines: [
      line({ value_index: 0, emails: [0, 0] }),
      line({ value_index: 1, emails: [0, 1] }),
    ],
  });
  assert.equal(verdict.action, "ok");
  assert.equal(verdict.name, 0);
  // Duplicates within one line survive; the second
  // line's repeat of an earlier email does not.
  assert.deepEqual(verdict.emails, [0, 0, 1]);
  assert.deepEqual(verdict.warnings, []);
  const bare = call({
    phase: "parse_text",
    raw_nonempty: true,
    lines: [line({
      value_index: 0, len: 11, has_digit: true,
      phones: [{
        digits_len: 11, has_space: false,
        has_hyphen: false, has_plus: false, index: 0,
      }],
    })],
  });
  assert.equal(bare.name, -1);
  assert.deepEqual(bare.phones, [0]);
  assert.deepEqual(bare.warnings, ["name_missing"]);
});

test("phone shape gates and label overwrite", () => {
  const labelled = line({
    value_index: 0, has_fullwidth_colon: true, len: 6,
    labels: [
      { candidates: [{ starts: true, value_index: 5 }] },
      { candidates: [
        { starts: false, value_index: -1 },
        { starts: false, value_index: -1 }] },
      { candidates: [
        { starts: false, value_index: -1 },
        { starts: false, value_index: -1 }] },
      { candidates: [{ starts: false, value_index: -1 }] },
    ],
    phones: [
      // 7 digits, no separator: rejected.
      { digits_len: 7, has_space: false,
        has_hyphen: false, has_plus: false, index: 0 },
      // 7 digits with hyphen: kept.
      { digits_len: 7, has_space: false,
        has_hyphen: true, has_plus: false, index: 1 },
      // 16 digits: rejected.
      { digits_len: 16, has_space: true,
        has_hyphen: false, has_plus: false, index: 2 },
    ],
  });
  const verdict = call({
    phase: "parse_text", raw_nonempty: true, lines: [labelled],
  });
  assert.equal(verdict.name, 5);
  assert.deepEqual(verdict.phones, [1]);
});

test("vcard row plan and fn gates", () => {
  assert.equal(call({
    phase: "to_vcard", name_nonempty: false,
    org_present: null, title_present: null,
    phone_count: 0, email_count: 0,
    website_present: null, address_present: null,
  }).action, "refuse_name");
  const verdict = call({
    phase: "to_vcard", name_nonempty: true,
    org_present: true, title_present: false,
    phone_count: 2, email_count: 1,
    website_present: true, address_present: false,
  });
  assert.deepEqual(verdict.rows, [
    "begin", "version", "fn", "org", "tel", "tel",
    "email", "url", "end",
  ]);
  assert.equal(call({
    phase: "parse_vcard", has_begin: true, has_end: false,
    lines: [],
  }).action, "refuse_not_vcard");
  assert.equal(call({
    phase: "parse_vcard", has_begin: true, has_end: true,
    lines: [{
      has_colon: true, key_code: 0, value_index: 0,
      value_nonempty: false, adr_part_count: 0,
      adr_joined_index: -1,
    }],
  }).action, "refuse_missing_fn");
  const parsed = call({
    phase: "parse_vcard", has_begin: true, has_end: true,
    lines: [
      { has_colon: true, key_code: 0, value_index: 0,
        value_nonempty: true, adr_part_count: 0,
        adr_joined_index: -1 },
      { has_colon: true, key_code: 3, value_index: 1,
        value_nonempty: true, adr_part_count: 0,
        adr_joined_index: -1 },
      { has_colon: false, key_code: 7, value_index: -1,
        value_nonempty: false, adr_part_count: 0,
        adr_joined_index: -1 },
    ],
  });
  assert.equal(parsed.action, "ok");
  assert.equal(parsed.name, 0);
  assert.deepEqual(parsed.phones, [1]);
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(() => call({
    phase: "parse_text", raw_nonempty: true, lines: [],
    space_id: "other-space",
  }), /space/);
  assert.throws(() => call({ phase: "bogus" }), /phase/);
});
