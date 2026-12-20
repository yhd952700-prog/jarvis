import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchLicenseAssessment,
  judgeAssess,
  judgeDecide,
  LicenseAssessmentError,
  normaliseLicenseText,
} from "./license-assessment.ts";

function assess(text: string): Record<string, unknown> {
  return judgeAssess({ text }).assessment as Record<string, unknown>;
}

function decide(
  assessment: Record<string, unknown>,
  category: string,
): Record<string, unknown> {
  return judgeDecide({ assessment, category }).decision as Record<
    string,
    unknown
  >;
}

test("detection keeps old judgement and restrictive-first order", () => {
  assert.equal(assess("MIT License").license_id, "MIT");
  assert.equal(assess("Apache License\nVersion 2.0").license_id, "Apache-2.0");
  assert.equal(
    assess("GNU GENERAL PUBLIC LICENSE\nVersion 3").license_id,
    "GPL-3.0",
  );
  assert.equal(
    assess("GNU GENERAL PUBLIC LICENSE\nVersion 2").license_id,
    "GPL-2.0",
  );
  assert.equal(
    assess("GNU AFFERO GENERAL PUBLIC LICENSE").license_id,
    "AGPL-3.0",
  );
  assert.equal(assess("Server Side Public License").verdict, "non-osi");
  // Dual-licence splice: the stricter licence wins.
  assert.equal(
    assess("MIT License + GNU GENERAL PUBLIC LICENSE Version 3").license_id,
    "GPL-3.0",
  );
  assert.equal(assess("MIT License NONCOMMERCIAL").license_id, "CC-BY-NC-4.0");
  assert.equal(assess("").license_id, "unknown");
  assert.equal(assess("All rights reserved.").verdict, "unknown");
  assert.equal(String(assess("MIT License").raw_sha256).length, 64);
});

test("abbreviation fallback keeps Python word boundaries", () => {
  assert.equal(assess("SPDX: AGPL-3.0").license_id, "AGPL-3.0");
  assert.equal(assess("xGPL").license_id, "unknown");
  assert.equal(assess("éGPL").license_id, "unknown");
  assert.equal(assess("(GPL)").license_id, "GPL-3.0");
  assert.equal(assess("SSPL-1.0").license_id, "SSPL-1.0");
});

test("normalisation keeps Python whitespace semantics", () => {
  assert.equal(normaliseLicenseText("mit\x1clicense"), "MIT LICENSE");
  assert.equal(normaliseLicenseText("mit\u2003license"), "MIT LICENSE");
  assert.equal(assess("mit\x85license").license_id, "MIT");
});

test("category decisions keep old rules and reason texts", () => {
  const mit = decide(assess("MIT License"), "runtime");
  assert.equal(mit.allowed, true);
  assert.equal(mit.reason, "MIT 为宽松许可证，可用于 runtime");

  const gplRuntime = decide(assess("GNU GENERAL PUBLIC LICENSE Version 3"), "runtime");
  assert.equal(gplRuntime.allowed, false);
  assert.equal(
    gplRuntime.reason,
    "runtime 只接受宽松许可证；GPL-3.0 判定为 copyleft",
  );

  const lgplTool = decide(
    assess("GNU LESSER GENERAL PUBLIC LICENSE Version 3"),
    "tool",
  );
  assert.equal(lgplTool.allowed, true);
  assert.equal(lgplTool.requires_note, true);
  assert.match(String(lgplTool.reason), /动态链接/);

  const ssplBuild = decide(assess("Server Side Public License"), "build");
  assert.equal(ssplBuild.allowed, false);
  assert.match(String(ssplBuild.reason), /非 OSI/);

  const unknown = decide(assess("proprietary"), "tool");
  assert.equal(unknown.allowed, false);
  assert.match(String(unknown.reason), /unknown/);
});

test("dispatch guards Space and refuses bad category/method", () => {
  const out = dispatchLicenseAssessment({
    space_id: "global_legacy",
    method: "assess_and_decide",
    params: { text: "MIT License", category: "runtime" },
  });
  assert.equal(
    (out.decision as Record<string, unknown>).allowed,
    true,
  );
  assert.throws(
    () =>
      dispatchLicenseAssessment({
        space_id: "space-a",
        method: "assess",
        params: { text: "MIT License", license_space_id: "space-b" },
      }),
    (error: unknown) =>
      error instanceof LicenseAssessmentError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchLicenseAssessment({
        space_id: "global_legacy",
        method: "decide",
        params: {
          assessment: { license_id: "MIT", verdict: "permissive" },
          category: "bogus",
        },
      }),
    (error: unknown) =>
      error instanceof LicenseAssessmentError &&
      error.reason === "invalid_category",
  );
  assert.throws(
    () =>
      dispatchLicenseAssessment({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    LicenseAssessmentError,
  );
});
