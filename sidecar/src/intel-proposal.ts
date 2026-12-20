// Intel proposal judgement core: given a tracked candidate, the
// licence decision for it and the capability-gap findings, judge
// the integration proposal (a licence that may not be adopted is
// never adoptable and only ever "borrow the design"; missing/fake
// gaps propose adopt, partial gaps propose adapt, no gap proposes
// borrow; effort/risk/summary/license-conclusion texts exact).
// Deterministic judgement only: this core fetches nothing and
// stores nothing -- Python keeps GitHub fetching, gap analysis,
// proposal persistence and report assembly as single truth and
// applies the verdict. Candidate name/repo, licence conclusion
// and gap statuses are public repository metadata and are the
// judgement input; no user content crosses IPC.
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
// deleted Python judgement in src/intel/proposals.py):
// - The adopt/adapt/borrow rules, the adoptable fence and the
//   exact Chinese strategy/effort/risk/summary texts are JARVIS's
//   own judgement, moved here verbatim so proposal judgement has
//   ONE authority; the Python copy is deleted.
// - Python value semantics are kept for JSON-crossing values:
//   truthiness for allowed/requires_note/adoptable flags, str()
//   conversion of interpolated fields, and Python equality
//   (True == 1) for gap-status membership. Integer-valued floats
//   are indistinguishable from ints after JSON parsing and render
//   as ints.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Intel scanning
//   is global, so calls travel under the global_legacy bucket,
//   which grants nothing. Sidecar unavailable fails closed in
//   Python: the scan raises -- no proposal is fabricated and no
//   adoptable verdict is guessed locally.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class IntelProposalError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "IntelProposalError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new IntelProposalError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python truthiness for JSON values.
function pyTruthy(value: unknown): boolean {
  if (value === null || value === undefined) return false;
  if (typeof value === "boolean") return value;
  if (typeof value === "number") return value !== 0 && !Number.isNaN(value);
  if (typeof value === "string") return value.length > 0;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "object") return Object.keys(value).length > 0;
  return true;
}

// Python == for JSON values (True == 1, 1.0 == 1, deep list/dict).
function pyEqual(a: unknown, b: unknown): boolean {
  const aNum =
    typeof a === "number" ? a : typeof a === "boolean" ? (a ? 1 : 0) : null;
  const bNum =
    typeof b === "number" ? b : typeof b === "boolean" ? (b ? 1 : 0) : null;
  if (aNum !== null || bNum !== null) return aNum !== null && aNum === bNum;
  if (Array.isArray(a) || Array.isArray(b)) {
    return (
      Array.isArray(a) &&
      Array.isArray(b) &&
      a.length === b.length &&
      a.every((item, index) => pyEqual(item, b[index]))
    );
  }
  if (typeof a === "object" && a !== null &&
      typeof b === "object" && b !== null) {
    const aKeys = Object.keys(a as Obj);
    const bKeys = Object.keys(b as Obj);
    return (
      aKeys.length === bKeys.length &&
      aKeys.every(
        (key) =>
          Object.prototype.hasOwnProperty.call(b, key) &&
          pyEqual((a as Obj)[key], (b as Obj)[key]),
      )
    );
  }
  return a === b;
}

// Python repr(float): shortest round-trip digits, scientific when
// the decimal exponent is < -4 or >= 16, exponent at least two
// digits with sign.
function pyFloatStr(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (!Number.isFinite(value)) return value > 0 ? "inf" : "-inf";
  if (value === 0) return Object.is(value, -0) ? "-0.0" : "0.0";
  const sign = value < 0 ? "-" : "";
  const expForm = Math.abs(value).toExponential();
  const [mantissaRaw, expRaw] = expForm.split("e");
  const exponent = Number.parseInt(expRaw, 10);
  const digits = mantissaRaw.replace(".", "").replace(/0+$/, "") || "0";
  if (exponent < -4 || exponent >= 16) {
    const mantissa =
      digits.length > 1 ? `${digits[0]}.${digits.slice(1)}` : digits;
    const expSign = exponent < 0 ? "-" : "+";
    const expText = String(Math.abs(exponent)).padStart(2, "0");
    return `${sign}${mantissa}e${expSign}${expText}`;
  }
  if (exponent >= 0) {
    const intPart = digits.padEnd(exponent + 1, "0").slice(0, exponent + 1);
    const fracPart = digits.slice(exponent + 1);
    return `${sign}${intPart}.${fracPart || "0"}`;
  }
  return `${sign}0.${"0".repeat(-exponent - 1)}${digits}`;
}

function pyReprString(value: string): string {
  const quote = value.includes("'") && !value.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of value) {
    const code = ch.codePointAt(0) ?? 0;
    if (ch === "\\") out += "\\\\";
    else if (ch === quote) out += `\\${quote}`;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (code < 0x20 || code === 0x7f)
      out += `\\x${code.toString(16).padStart(2, "0")}`;
    else out += ch;
  }
  return out + quote;
}

function pyRepr(value: unknown): string {
  if (typeof value === "string") return pyReprString(value);
  return pyStr(value);
}

// Python str() for JSON values.
function pyStr(value: unknown): string {
  if (value === null || value === undefined) return "None";
  if (typeof value === "boolean") return value ? "True" : "False";
  if (typeof value === "string") return value;
  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : pyFloatStr(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => pyRepr(item)).join(", ")}]`;
  }
  if (typeof value === "object") {
    const entries = Object.entries(value as Obj).map(
      ([key, item]) => `${pyReprString(key)}: ${pyRepr(item)}`,
    );
    return `{${entries.join(", ")}}`;
  }
  return String(value);
}

const DISCLAIMER = "由 AI 生成，未经人工复核";
const STRATEGY_ADOPT = "采用";
const STRATEGY_ADAPT = "改造";
const STRATEGY_BORROW = "仅借鉴设计";

function effortOf(statuses: unknown[]): string {
  const has = (want: string) => statuses.some((s) => pyEqual(s, want));
  if (has("missing") || has("fake")) return "高";
  if (has("partial")) return "中";
  return "低";
}

export function judgeBuild(params: Obj): Record<string, unknown> {
  const candidate = asObj(params.candidate);
  const decision = asObj(params.decision);
  const findingsRaw = params.findings;
  if (!Array.isArray(findingsRaw)) {
    fail("findings_invalid", "findings must be a list");
  }
  const statuses = findingsRaw.map((finding) => asObj(finding).status ?? null);
  const effort = effortOf(statuses);

  let proposal: Obj;
  if (!pyTruthy(decision.allowed)) {
    // Licence may not be adopted (or is unidentified): never
    // adoptable, never on the adopt list, borrow-design only.
    proposal = {
      repo_url: candidate.repo_url ?? null,
      strategy: STRATEGY_BORROW,
      effort,
      risk: "高：许可证不可采用",
      license_conclusion: decision.reason ?? null,
      adoptable: false,
      summary:
        `${pyStr(candidate.name ?? null)} 不进入建议采用列表；` +
        `许可证结论：${pyStr(decision.license_id ?? null)} / ` +
        `${pyStr(decision.verdict ?? null)}`,
      created_at: params.created_at ?? null,
      disclaimer: DISCLAIMER,
    };
  } else {
    const has = (want: string) => statuses.some((s) => pyEqual(s, want));
    const missing = has("missing") || has("fake");
    const partial = has("partial");
    const strategy = missing
      ? STRATEGY_ADOPT
      : partial
        ? STRATEGY_ADAPT
        : STRATEGY_BORROW;
    const risk = pyTruthy(decision.requires_note)
      ? "中：许可证需要注明约束"
      : "低";
    proposal = {
      repo_url: candidate.repo_url ?? null,
      strategy,
      effort,
      risk,
      license_conclusion:
        `${pyStr(decision.license_id ?? null)} / ` +
        `${pyStr(decision.verdict ?? null)} / ` +
        `${pyStr(decision.category ?? null)}：` +
        `${pyStr(decision.reason ?? null)}`,
      adoptable: true,
      summary:
        `${pyStr(candidate.name ?? null)} 建议策略为「${strategy}」；` +
        `对照能力 ${statuses.length} 项（缺失/半成品由缺口分析给出）`,
      created_at: params.created_at ?? null,
      disclaimer: DISCLAIMER,
    };
  }
  return { proposal };
}

export function judgeAdoptable(params: Obj): Record<string, unknown> {
  const flags = params.adoptable;
  if (!Array.isArray(flags)) {
    fail("adoptable_invalid", "adoptable must be a list");
  }
  const indices: number[] = [];
  flags.forEach((flag, index) => {
    if (pyTruthy(flag)) indices.push(index);
  });
  return { indices };
}

export interface IntelProposalRequest {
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

export function dispatchIntelProposal(
  request: IntelProposalRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.proposal_space_id);
  switch (request.method) {
    case "build":
      return judgeBuild(params);
    case "adoptable":
      return judgeAdoptable(params);
    default:
      return fail(
        "unknown_method",
        `unknown intel proposal method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelProposalRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchIntelProposal(request) }),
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
