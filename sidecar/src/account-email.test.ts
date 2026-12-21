// Account email core tests. Judgement cases are the upstream Rakazo
// email-typo.test.ts / organization-domains.test.ts tables (Apache-2.0
// @1cf4ae3349e602973d8212eb30edb941a26698b3), plus the JARVIS
// aggregation and Space guard seam.
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  AccountEmailError,
  checkMemberEmail,
  dispatchAccountEmail,
  emailMatchesAllowedDomains,
  MAX_ORGANIZATION_ALLOWED_DOMAINS,
  normalizeAllowedDomain,
  suggestEmailCorrection,
  validateAllowedDomains,
} from "./account-email.ts";

test("suggestEmailCorrection suggests a fix (upstream table)", () => {
  const cases: Array<[string, string]> = [
    ["sam@gmail.con", "sam@gmail.com"],
    ["sam@gamil.com", "sam@gmail.com"],
    ["sam@gmial.com", "sam@gmail.com"],
    ["sam@gmailc.om", "sam@gmail.com"],
    ["sam@gmail.come", "sam@gmail.com"],
    ["sam@gmai.com", "sam@gmail.com"],
    ["sam@gmail.vom", "sam@gmail.com"],
    ["sam@outloook.com", "sam@outlook.com"],
    ["sam@hotmial.com", "sam@hotmail.com"],
    ["sam@qq.con", "sam@qq.com"],
    ["Sam@GMAIL.CON ", "Sam@gmail.com"],
    ["sam@example.con", "sam@example.com"],
    ["sam@gmial.con", "sam@gmail.com"],
    ["sam@gmail.om", "sam@gmail.com"],
    ["sam@gmailcom", "sam@gmail.com"],
  ];
  for (const [email, expected] of cases) {
    assert.equal(suggestEmailCorrection(email), expected, email);
  }
});

test("suggestEmailCorrection leaves real domains alone (upstream table)", () => {
  const cases = [
    "sam@gmail.com",
    "sam@126.com",
    "sam@gmx.com",
    "sam@gmx.de",
    "sam@ymail.com",
    "sam@hey.com",
    "sam@web.de",
    "sam@hotmail.co.uk",
    "sam@outlook.de",
    "sam@company.co",
    "sam@company.io",
    "sam@protonmail.ch",
    "sam@hotmail.ca",
    "sam@yahoo.ca",
    "sam@gm.com",
    "sam@ge.com",
    "sam@aon.com",
    "sam@cloud.com",
    "sam@qq.co",
    `sam@${"x".repeat(100_000)}.com`,
    "sam",
    "@gmail.con",
  ];
  for (const email of cases) {
    assert.equal(suggestEmailCorrection(email), null, email);
  }
});

test("normalizeAllowedDomain lowercases, trims, drops one leading @", () => {
  assert.equal(normalizeAllowedDomain("  @Example.COM "), "example.com");
  assert.equal(
    normalizeAllowedDomain("mail.example.co.uk"),
    "mail.example.co.uk",
  );
});

test("normalizeAllowedDomain refuses non-hostnames (upstream table)", () => {
  const cases = [
    "",
    "   ",
    "@@example.com",
    "user@example.com",
    "*.example.com",
    "https://example.com",
    "example.com/path",
    "exa mple.com",
    "localhost",
    "-example.com",
    "example-.com",
    ".example.com",
    "example.com.",
    "example..com",
    "messaging.invalid",
    `${"a".repeat(63)}.${"b".repeat(63)}.${"c".repeat(63)}.${"d".repeat(9)}`,
    `${"a".repeat(64)}.com`,
  ];
  for (const raw of cases) {
    assert.equal(normalizeAllowedDomain(raw), null, raw);
  }
});

test("emailMatchesAllowedDomains: empty list lets anyone in", () => {
  assert.equal(
    emailMatchesAllowedDomains("anyone@anywhere.test", []),
    true,
  );
});

test("emailMatchesAllowedDomains: whole domain only", () => {
  const allowed = ["example.com"];
  assert.equal(
    emailMatchesAllowedDomains(" Ada@EXAMPLE.com ", allowed),
    true,
  );
  for (const email of [
    "ada@mail.example.com",
    "ada@notexample.com",
    "ada@example.com.evil.test",
    "ada@example.co",
    "ada@evil.test@example.com",
    "@example.com",
    "example.com",
  ]) {
    assert.equal(emailMatchesAllowedDomains(email, allowed), false, email);
  }
});

test("validateAllowedDomains dedupes, reports invalid, caps", () => {
  const verdict = validateAllowedDomains([
    "@Example.COM",
    "example.com",
    "*.example.com",
    "https://x.com",
  ]);
  assert.deepEqual(verdict.allowed_domains, ["example.com"]);
  assert.deepEqual(verdict.invalid_domains, ["*.example.com", "https://x.com"]);
  assert.equal(verdict.max_allowed_domains, MAX_ORGANIZATION_ALLOWED_DOMAINS);
  assert.equal(verdict.max_allowed_domains, 20);
  assert.equal(verdict.exceeds_max, false);
  assert.equal(verdict.valid, false);

  const many = validateAllowedDomains(
    Array.from({ length: 21 }, (_, i) => `d${i}.example.com`),
  );
  assert.equal(many.exceeds_max, true);
  assert.equal(many.valid, false);

  const ok = validateAllowedDomains(["example.com"]);
  assert.equal(ok.valid, true);
  assert.equal(ok.exceeds_max, false);
});

test("checkMemberEmail aggregates suggestion and match verdict", () => {
  const typo = checkMemberEmail("ada@gmial.com", ["@Example.COM"]);
  assert.equal(typo.suggestion, "ada@gmail.com");
  assert.deepEqual(typo.allowed_domains, ["example.com"]);
  assert.equal(typo.matches_allowed_domains, false);

  const ok = checkMemberEmail("ada@example.com", ["example.com"]);
  assert.equal(ok.suggestion, null);
  assert.equal(ok.matches_allowed_domains, true);

  const sub = checkMemberEmail("ada@mail.example.com", ["example.com"]);
  assert.equal(sub.matches_allowed_domains, false);

  const open = checkMemberEmail("ada@anywhere.test", []);
  assert.equal(open.matches_allowed_domains, true);

  // Unusable allowlist: unknown, never a silent pass or fail.
  const unknown = checkMemberEmail("ada@example.com", ["not a domain"]);
  assert.deepEqual(unknown.invalid_domains, ["not a domain"]);
  assert.equal(unknown.matches_allowed_domains, null);
});

test("dispatch requires a Space and refuses cross-Space claims", () => {
  assert.throws(
    () =>
      dispatchAccountEmail({
        method: "suggest_correction",
        params: { email: "ada@gmial.com" },
      }),
    (error: unknown) =>
      error instanceof AccountEmailError && error.reason === "space_missing",
  );
  assert.throws(
    () =>
      dispatchAccountEmail({
        space_id: "space-a",
        method: "check_member_email",
        params: {
          space_id: "space-b",
          email: "ada@example.com",
          allowed_domains: [],
        },
      }),
    (error: unknown) =>
      error instanceof AccountEmailError && error.reason === "space_mismatch",
  );
  const same = dispatchAccountEmail({
    space_id: "space-a",
    method: "check_member_email",
    params: {
      space_id: "space-a",
      email: "ada@gmial.com",
      allowed_domains: ["example.com"],
    },
  });
  assert.equal(same.suggestion, "ada@gmail.com");
  // Unbound call under the global_legacy bucket.
  const unbound = dispatchAccountEmail({
    space_id: "global_legacy",
    method: "normalize_allowed_domain",
    params: { domain: "@Example.COM" },
  });
  assert.equal(unbound.domain, "example.com");
});

test("dispatch refuses unknown methods and bad params", () => {
  assert.throws(
    () =>
      dispatchAccountEmail({
        space_id: "space-a",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof AccountEmailError && error.reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchAccountEmail({
        space_id: "space-a",
        method: "suggest_correction",
        params: { email: 42 },
      }),
    (error: unknown) =>
      error instanceof AccountEmailError && error.reason === "invalid_params",
  );
});
