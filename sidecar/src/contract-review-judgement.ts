// Contract review judgement core: the deterministic
// verdicts behind src/ai/contract_review.py -- the
// too-short text gate, the twelve-category
// CUAD-subset checklist with first-matching-needle
// selection per category, evidence window offsets,
// high-risk grading, not-found categories with the
// high-risk count, and the title truncation length,
// all in the old check order. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes staged in the old order, extracting
// typed facts only: the stripped-text length,
// per-needle hit offsets with needle lengths, and
// the title length. Contract text, title text and
// evidence excerpts never cross IPC and are
// refilled locally; sha256 and needle search stay
// Python probe work. Output stays review
// assistance, not legal advice. A core outage fails
// closed: no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Checklist
// category names follow the CUAD subset (CC-BY-4.0,
// The Atticus Project) already credited in the
// Python module; needle text stays a Python probe
// table and never crosses IPC.
//
// JARVIS adaptations, registered not hidden:
// Python str/strip/lower/find probes stay Python;
// only their typed facts enter IPC. Narrowing
// registered: bounded plain records with integer
// lengths/offsets. Quirks preserved: the first
// needle in table order that hits wins its
// category (not the earliest offset), the evidence
// window is 60 chars either side of the needle,
// and the title truncates to 120 chars.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the legacy API carries no Space
// claim, so calls travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ContractReviewCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ContractReviewCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ContractReviewCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Fact = Record<string, unknown>;

function asObj(value: unknown): Fact {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Fact)
    : {};
}

function intFact(fact: Fact, key: string): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `contract review fact ${key} is not an integer`);
  }
  return value;
}

function intArrayFact(value: unknown, key: string): number[] {
  if (!Array.isArray(value)
      || value.some(
        (item) => typeof item !== "number"
          || !Number.isInteger(item))) {
    return fail(
      "bad_facts", `contract review fact ${key} is not integers`);
  }
  return value as number[];
}

// Category order, needle counts and high-risk
// grading are the judgement; needle text itself is
// a Python probe table and never crosses IPC.
const CATEGORIES: ReadonlyArray<{
  name: string;
  needles: number;
  high: boolean;
}> = [
  { name: "Governing Law", needles: 3, high: false },
  { name: "Termination For Convenience", needles: 3, high: true },
  { name: "Renewal Term", needles: 3, high: false },
  { name: "Non-Compete", needles: 4, high: true },
  { name: "Exclusivity", needles: 4, high: true },
  { name: "Uncapped Liability", needles: 4, high: true },
  { name: "Liquidated Damages", needles: 2, high: false },
  { name: "IP Ownership Assignment", needles: 3, high: true },
  { name: "Confidentiality", needles: 2, high: false },
  { name: "Payment Terms", needles: 4, high: false },
  { name: "Warranty Duration", needles: 3, high: false },
  { name: "Arbitration", needles: 2, high: false },
];
const MIN_STRIPPED_LEN = 20;
const TITLE_LIMIT = 120;
const EVIDENCE_WINDOW = 60;

function judgeGate(params: Fact): Verdict {
  return intFact(params, "stripped_len") < MIN_STRIPPED_LEN
    ? { action: "raise_short" } : { action: "ok" };
}

function judgeReview(params: Fact): Verdict {
  const rows = params.categories;
  if (!Array.isArray(rows) || rows.length !== CATEGORIES.length) {
    return fail(
      "bad_facts", "contract review categories shape mismatch");
  }
  const findings: Verdict[] = [];
  const missing: string[] = [];
  let highRiskCount = 0;
  CATEGORIES.forEach((category, index) => {
    const row = asObj(rows[index]);
    const hits = intArrayFact(row.hits, "hits");
    const lens = intArrayFact(row.needle_lens, "needle_lens");
    if (hits.length !== category.needles
        || lens.length !== category.needles
        || hits.some((hit) => hit < -1)
        || lens.some((len) => len <= 0)) {
      fail(
        "bad_facts",
        `contract review category ${index} facts mismatch`);
    }
    const needleIndex = hits.findIndex((hit) => hit >= 0);
    if (needleIndex < 0) {
      missing.push(category.name);
      return;
    }
    const offset = hits[needleIndex];
    if (category.high) highRiskCount += 1;
    findings.push({
      category: category.name,
      risk: category.high ? "high" : "review",
      offset,
      excerpt_start: Math.max(0, offset - EVIDENCE_WINDOW),
      excerpt_end: offset + lens[needleIndex] + EVIDENCE_WINDOW,
    });
  });
  return {
    action: "ok",
    title_len: Math.min(intFact(params, "title_len"), TITLE_LIMIT),
    findings,
    not_found_categories: missing,
    high_risk_count: highRiskCount,
  };
}

function judge(method: string, params: Fact): Verdict {
  if (method !== "contract_review") {
    return fail(
      "unknown_method",
      `unknown contract review method: ${method}`);
  }
  switch (params.phase) {
    case "gate": return judgeGate(params);
    case "review": return judgeReview(params);
    default:
      return fail(
        "unknown_phase",
        `unknown contract review phase: ${String(params.phase)}`);
  }
}

export interface ContractReviewRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchContractReview(
  request: ContractReviewRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.contract_review_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ContractReviewRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchContractReview(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
