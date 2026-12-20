// License assessment judgement core: given a LICENSE text, judge
// which licence it is (restrictive-first detection order, evidence
// phrase, raw SHA-256) and, for a use category (runtime / build /
// tool), whether it may enter the adoptable list (runtime blacklist,
// non-OSI refusal, copyleft note obligation, unknown refusal) with
// the exact reason texts. Deterministic judgement only: this core
// fetches nothing and stores nothing -- Python keeps GitHub fetching,
// candidate/proposal assembly and persistence as single truth and
// applies the verdict. The LICENSE text itself is public licence
// text and is the judgement input; no user content crosses IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/intel/licenses.py):
// - The detection order (non-OSI phrases, AGPL, LGPL, GPL, MPL,
//   permissive phrases, SPDX-abbreviation fallback, MIT grant
//   fallback), the runtime blacklist, the non-OSI set, the three
//   category rules and the exact reason texts are JARVIS's own
//   judgement, moved here verbatim so licence judgement has ONE
//   authority; the Python copy is deleted.
// - Normalisation keeps Python semantics: str.upper() then
//   whitespace split with the Python whitespace set, joined by one
//   space; the \b abbreviation checks keep Python Unicode word
//   boundaries (JS \b is ASCII-only and would misjudge).
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Intel scanning
//   is global, so calls travel under the global_legacy bucket,
//   which grants nothing. Sidecar unavailable fails closed in
//   Python: the scan raises -- no allowed verdict is fabricated
//   and no licence is guessed from a repository label.

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class LicenseAssessmentError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "LicenseAssessmentError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new LicenseAssessmentError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python str.split() whitespace: ASCII whitespace plus \x1c-\x1f,
// \x85 and the Unicode space separators Python treats as whitespace.
const PY_WHITESPACE =
  /[\t\n\v\f\r \x1c\x1d\x1e\x1f\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/u;

export function normaliseLicenseText(text: unknown): string {
  const raw = typeof text === "string" ? text : "";
  return raw
    .toUpperCase()
    .split(PY_WHITESPACE)
    .filter((part) => part.length > 0)
    .join(" ");
}

// Python re \b with Unicode \w: word chars are letters, marks,
// decimal digits, connector punctuation and underscore.
const PY_WORD_CHAR = /[\p{L}\p{M}\p{Nd}\p{Pc}_]/u;

function hasWordPrefix(text: string, prefix: string): boolean {
  let from = 0;
  for (;;) {
    const at = text.indexOf(prefix, from);
    if (at < 0) return false;
    const before = at === 0 ? "" : [...text.slice(0, at)].pop() ?? "";
    if (!before || !PY_WORD_CHAR.test(before)) return true;
    from = at + 1;
  }
}

export interface LicenseAssessmentResult {
  license_id: string;
  verdict: string;
  raw_sha256: string;
  matched_evidence: string;
}

function detect(
  text: string,
): { license_id: string; verdict: string; evidence: string } {
  const up = normaliseLicenseText(text);
  if (!up) return { license_id: "unknown", verdict: "unknown", evidence: "" };

  const nonOsiChecks: Array<[string, string]> = [
    ["SSPL-1.0", "SERVER SIDE PUBLIC LICENSE"],
    ["BUSL-1.1", "BUSINESS SOURCE LICENSE"],
    ["CC-BY-NC-4.0", "NONCOMMERCIAL"],
    ["Elastic-2.0", "ELASTIC LICENSE"],
    ["Commons-Clause", "COMMONS CLAUSE"],
  ];
  for (const [licenseId, phrase] of nonOsiChecks) {
    if (up.includes(phrase)) {
      return { license_id: licenseId, verdict: "non-osi", evidence: phrase };
    }
  }

  if (up.includes("AFFERO GENERAL PUBLIC LICENSE") || hasWordPrefix(up, "AGPL")) {
    return { license_id: "AGPL-3.0", verdict: "copyleft", evidence: "AGPL" };
  }
  if (up.includes("LESSER GENERAL PUBLIC LICENSE") || hasWordPrefix(up, "LGPL")) {
    return {
      license_id: up.includes("VERSION 3") ? "LGPL-3.0" : "LGPL-2.1",
      verdict: "copyleft",
      evidence: "LGPL",
    };
  }
  if (up.includes("GNU GENERAL PUBLIC LICENSE") || hasWordPrefix(up, "GPL")) {
    return {
      license_id: up.includes("VERSION 2") ? "GPL-2.0" : "GPL-3.0",
      verdict: "copyleft",
      evidence: "GPL",
    };
  }
  if (up.includes("MOZILLA PUBLIC LICENSE")) {
    return {
      license_id: up.includes("VERSION 2") ? "MPL-2.0" : "MPL-1.1",
      verdict: "copyleft",
      evidence: "MOZILLA PUBLIC LICENSE",
    };
  }

  const permissiveChecks: Array<[string, string]> = [
    ["Apache-2.0", "APACHE LICENSE"],
    ["MIT", "MIT LICENSE"],
    ["BSD-3-Clause", "REDISTRIBUTION AND USE IN SOURCE AND BINARY FORMS"],
    ["ISC", "PERMISSION TO USE, COPY, MODIFY, AND/OR DISTRIBUTE"],
    ["PSF-2.0", "PYTHON SOFTWARE FOUNDATION LICENSE"],
    ["Unlicense", "FREE AND UNENCUMBERED SOFTWARE"],
    ["Zlib", "ZLIB LICENSE"],
  ];
  for (const [licenseId, phrase] of permissiveChecks) {
    if (up.includes(phrase)) {
      return { license_id: licenseId, verdict: "permissive", evidence: phrase };
    }
  }

  if (hasWordPrefix(up, "SSPL")) {
    return { license_id: "SSPL-1.0", verdict: "non-osi", evidence: "SSPL" };
  }
  if (hasWordPrefix(up, "BUSL")) {
    return { license_id: "BUSL-1.1", verdict: "non-osi", evidence: "BUSL" };
  }
  if (up.includes("CC-BY-NC") || up.includes("CC BY-NC")) {
    return { license_id: "CC-BY-NC-4.0", verdict: "non-osi", evidence: "CC-BY-NC" };
  }
  if (
    up.includes("PERMISSION IS HEREBY GRANTED, FREE OF CHARGE") &&
    up.includes("THE SOFTWARE IS PROVIDED")
  ) {
    return { license_id: "MIT", verdict: "permissive", evidence: "MIT permission grant" };
  }

  return { license_id: "unknown", verdict: "unknown", evidence: "" };
}

export function judgeAssess(params: Obj): Record<string, unknown> {
  const raw = typeof params.text === "string" ? params.text : "";
  const found = detect(raw);
  return {
    assessment: {
      license_id: found.license_id,
      verdict: found.verdict,
      raw_sha256: createHash("sha256").update(raw, "utf8").digest("hex"),
      matched_evidence: found.evidence,
    },
  };
}

export function judgeUnknown(params: Obj): Record<string, unknown> {
  return {
    assessment: {
      license_id: "unknown",
      verdict: "unknown",
      raw_sha256: "",
      matched_evidence: typeof params.reason === "string" ? params.reason : "",
    },
  };
}

const BLACKLIST_RUNTIME = new Set([
  "GPL-2.0",
  "GPL-3.0",
  "AGPL-3.0",
  "SSPL-1.0",
  "BUSL-1.1",
  "CC-BY-NC-4.0",
]);

const NON_OSI_IDS = new Set([
  "SSPL-1.0",
  "BUSL-1.1",
  "CC-BY-NC-4.0",
  "Elastic-2.0",
  "Commons-Clause",
]);

const CATEGORIES = new Set(["runtime", "build", "tool"]);

export function judgeDecide(params: Obj): Record<string, unknown> {
  const assessment = asObj(params.assessment);
  const licenseId =
    typeof assessment.license_id === "string" ? assessment.license_id : "";
  const verdict =
    typeof assessment.verdict === "string" ? assessment.verdict : "";
  const category =
    typeof params.category === "string" ? params.category : "";
  if (!CATEGORIES.has(category)) {
    fail("invalid_category", `'${category}' is not a valid LicenseCategory`);
  }
  const decision = (
    allowed: boolean,
    reason: string,
    requiresNote: boolean,
  ): Record<string, unknown> => ({
    decision: {
      allowed,
      category,
      reason,
      requires_note: requiresNote,
      license_id: licenseId,
      verdict,
    },
  });

  if (verdict === "unknown") {
    return decision(
      false,
      "许可证未识别（unknown），拒绝进入建议采用列表",
      false,
    );
  }

  if (category === "runtime") {
    if (BLACKLIST_RUNTIME.has(licenseId) || verdict !== "permissive") {
      return decision(
        false,
        `runtime 只接受宽松许可证；${licenseId} 判定为 ${verdict}`,
        false,
      );
    }
    return decision(
      true,
      `${licenseId} 为宽松许可证，可用于 runtime`,
      false,
    );
  }

  if (verdict === "non-osi" || NON_OSI_IDS.has(licenseId)) {
    return decision(
      false,
      `${licenseId} 属非 OSI 许可证（SSPL/BUSL/CC-BY-NC 类），拒绝进入建议采用列表`,
      false,
    );
  }

  if (verdict === "copyleft") {
    const note =
      category === "tool" && licenseId.startsWith("LGPL")
        ? "LGPL 类许可证在独立进程调用下可接受，需注明动态链接与修改义务"
        : "copyleft 许可证仅可作为独立构建/工具进程使用，需注明约束";
    return decision(true, note, true);
  }

  return decision(
    true,
    `${licenseId} 为宽松许可证，可在 ${category} 落点使用`,
    false,
  );
}

export interface LicenseAssessmentRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchLicenseAssessment(
  request: LicenseAssessmentRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.license_space_id);
  switch (request.method) {
    case "assess":
      return judgeAssess(params);
    case "decide":
      return judgeDecide(params);
    case "assess_and_decide": {
      const assessed = judgeAssess(params).assessment as Obj;
      const decided = judgeDecide({
        assessment: assessed,
        category: params.category,
      }).decision;
      return { assessment: assessed, decision: decided };
    }
    case "unknown":
      return judgeUnknown(params);
    case "unknown_and_decide": {
      const assessed = judgeUnknown(params).assessment as Obj;
      const decided = judgeDecide({
        assessment: assessed,
        category: params.category,
      }).decision;
      return { assessment: assessed, decision: decided };
    }
    default:
      return fail(
        "unknown_method",
        `unknown license assessment method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LicenseAssessmentRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchLicenseAssessment(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
