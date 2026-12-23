// Semver judgement core: the deterministic verdict
// behind src/common/semver.py -- strict
// MAJOR.MINOR.PATCH parsing (canonical-form equality
// gate over PEP 440) and target_is_legacy (is a
// rollback target older than a minimum build, PEP 440
// order, unknown/unparseable conservatively legacy).
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes as the data
// plane, staged in the legacy order (isinstance /
// strip, then truthiness, then str() -- legacy
// short-circuits keep their exact probe sequence) and
// extracting typed facts only: input kind, probe
// outcomes, and a character-class token skeleton
// (digit runs exact, letter runs lower-cased,
// punctuation single, whitespace / other as markers).
// The original text itself never crosses IPC. A core
// outage fails closed: no verdict is fabricated
// either way. Cold path only: upgrade release-record
// / compat / key-format checks, never a render loop.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rule is JARVIS's own contract
// over the PEP 440 grammar the deleted code
// delegated to packaging -- strict three-segment
// canonical equality for parse, full PEP 440 order
// for legacy, unparseable conservatively legacy.
// Quirks preserved: leading/trailing whitespace
// and a v prefix parse but are not strict; epoch /
// pre / post / dev / local parse but are not
// strict; implicit post (1.0-1) and label
// spellings (alpha/a, beta/b, c/pre/preview/rc,
// post/rev/r) normalise as PEP 440; release
// trailing zeros compare equal (1.0 == 1.0.0);
// local segments compare numeric above alpha;
// a digit group longer than the interpreter int
// conversion limit raises that limit error in the
// legacy conversion order (epoch, release, pre,
// post, dev, local) instead of a verdict.
// Narrowing registered: the token skeleton reads
// the underlying string storage, so a str subclass
// lying about strip()/lower() is not reproduced;
// letter runs cross lower-cased (PEP 440 labels
// and local segments are case-insensitive, and
// the strict gate rejects any letter either way).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (product version state
// is owner-global and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SemverCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SemverCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SemverCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "semver error_source is not a string");
  }
  return value;
}

function intLimit(params: Record<string, unknown>): number {
  const value = params.int_limit;
  if (
    typeof value !== "number" ||
    !Number.isInteger(value) ||
    value < 0
  ) {
    return fail("bad_facts", "semver int_limit is not a count");
  }
  return value;
}

// Rebuild the judged string from the token skeleton:
// digit runs exact, letter runs lower-cased,
// punctuation single, a whitespace run as one space
// (PEP 440 allows whitespace only at the ends, so
// run length cannot change the verdict), any other
// character as a marker the grammar rejects.
function rebuild(tokens: unknown, label: string): string {
  if (!Array.isArray(tokens)) {
    return fail("bad_facts", `semver ${label} tokens malformed`);
  }
  let text = "";
  for (const raw of tokens) {
    const token = asObj(raw);
    const value = token.v;
    switch (token.k) {
      case "d":
        if (typeof value !== "string" || !/^[0-9]+$/.test(value)) {
          return fail("bad_facts", `semver ${label} digit run malformed`);
        }
        text += value;
        break;
      case "a":
        if (typeof value !== "string" || !/^[a-z]+$/.test(value)) {
          return fail("bad_facts", `semver ${label} letter run malformed`);
        }
        text += value;
        break;
      case "p":
        if (
          typeof value !== "string" ||
          value.length !== 1 ||
          !".-_+!".includes(value)
        ) {
          return fail("bad_facts", `semver ${label} punct malformed`);
        }
        text += value;
        break;
      case "w":
        text += " ";
        break;
      case "x":
        text += "#";
        break;
      default:
        return fail("bad_facts", `semver ${label} token kind unknown`);
    }
  }
  return text;
}

// PEP 440 grammar, the same shape the deleted
// Python judgement delegated to packaging.
const VERSION_RE =
  /^\s*v?(?:(?:([0-9]+)!)?([0-9]+(?:\.[0-9]+)*)(?:[-_.]?(alpha|a|beta|b|preview|pre|c|rc)[-_.]?([0-9]+)?)?(?:(?:-([0-9]+))|(?:[-_.]?(post|rev|r)[-_.]?([0-9]+)?))?(?:[-_.]?(dev)[-_.]?([0-9]+)?)?(?:\+([a-z0-9]+(?:[-_.][a-z0-9]+)*))?)\s*$/;

const PRE_LABELS: Record<string, string> = {
  alpha: "a",
  a: "a",
  beta: "b",
  b: "b",
  c: "rc",
  rc: "rc",
  pre: "rc",
  preview: "rc",
};

interface Parsed {
  epoch: bigint;
  release: bigint[];
  pre: [string, bigint] | null;
  post: bigint | null;
  dev: bigint | null;
  local: string | null;
  canonical: string;
  // First digit group over the int conversion
  // limit, in legacy conversion order; null if none.
  overLimitDigits: number | null;
}

function parsePep440(text: string, limit: number): Parsed | null {
  const match = VERSION_RE.exec(text);
  if (!match) return null;
  const [
    ,
    epochText,
    releaseText,
    preLabel,
    preNum,
    postNum1,
    postLabel,
    postNum2,
    devLabel,
    devNum,
    localText,
  ] = match;
  const groups: Array<string | undefined> = [
    epochText,
    ...releaseText.split("."),
    preNum,
    postNum1 ?? postNum2,
    devNum,
    ...(localText
      ? localText
          .split(/[-_.]/)
          .filter((part) => /^[0-9]+$/.test(part))
      : []),
  ];
  let overLimitDigits: number | null = null;
  if (limit > 0) {
    for (const group of groups) {
      if (group !== undefined && group.length > limit) {
        overLimitDigits = group.length;
        break;
      }
    }
  }
  const epoch = epochText ? BigInt(epochText) : 0n;
  const release = releaseText.split(".").map((part) => BigInt(part));
  const pre: [string, bigint] | null = preLabel
    ? [PRE_LABELS[preLabel], preNum ? BigInt(preNum) : 0n]
    : null;
  const postText = postNum1 ?? postNum2;
  const post: bigint | null =
    postLabel || postNum1 !== undefined
      ? postText
        ? BigInt(postText)
        : 0n
      : null;
  const dev: bigint | null = devLabel
    ? devNum
      ? BigInt(devNum)
      : 0n
    : null;
  const local = localText
    ? localText
        .split(/[-_.]/)
        .map((part) =>
          /^[0-9]+$/.test(part) ? BigInt(part).toString() : part,
        )
        .join(".")
    : null;
  let canonical = "";
  if (epoch !== 0n) canonical += `${epoch.toString()}!`;
  canonical += release.map((part) => part.toString()).join(".");
  if (pre) canonical += `${pre[0]}${pre[1].toString()}`;
  if (post !== null) canonical += `.post${post.toString()}`;
  if (dev !== null) canonical += `.dev${dev.toString()}`;
  if (local !== null) canonical += `+${local}`;
  return {
    epoch,
    release,
    pre,
    post,
    dev,
    local,
    canonical,
    overLimitDigits,
  };
}

// PEP 440 comparison key order: epoch, release
// (trailing zeros insignificant), pre (a bare dev
// release sorts before any pre, no pre sorts after
// every pre), post (absent sorts first), dev
// (absent sorts last), local (absent sorts first,
// numeric segments above alpha segments, shorter
// prefix first).
type KeyPart =
  | { rank: -1 }
  | { rank: 1 }
  | { rank: 0; label: string; num: bigint };

function preKey(parsed: Parsed): KeyPart {
  if (parsed.pre === null && parsed.post === null && parsed.dev !== null) {
    return { rank: -1 };
  }
  if (parsed.pre === null) return { rank: 1 };
  return { rank: 0, label: parsed.pre[0], num: parsed.pre[1] };
}

function compareBigint(left: bigint, right: bigint): number {
  return left < right ? -1 : left > right ? 1 : 0;
}

function compareParsed(left: Parsed, right: Parsed): number {
  let order = compareBigint(left.epoch, right.epoch);
  if (order) return order;
  const length = Math.max(left.release.length, right.release.length);
  for (let i = 0; i < length; i++) {
    order = compareBigint(left.release[i] ?? 0n, right.release[i] ?? 0n);
    if (order) return order;
  }
  const leftPre = preKey(left);
  const rightPre = preKey(right);
  if (leftPre.rank !== rightPre.rank) {
    return leftPre.rank < rightPre.rank ? -1 : 1;
  }
  if (leftPre.rank === 0 && rightPre.rank === 0) {
    if (leftPre.label !== rightPre.label) {
      return leftPre.label < rightPre.label ? -1 : 1;
    }
    order = compareBigint(leftPre.num, rightPre.num);
    if (order) return order;
  }
  // post: absent is -infinity.
  if (left.post === null && right.post !== null) return -1;
  if (left.post !== null && right.post === null) return 1;
  if (left.post !== null && right.post !== null) {
    order = compareBigint(left.post, right.post);
    if (order) return order;
  }
  // dev: absent is +infinity.
  if (left.dev === null && right.dev !== null) return 1;
  if (left.dev !== null && right.dev === null) return -1;
  if (left.dev !== null && right.dev !== null) {
    order = compareBigint(left.dev, right.dev);
    if (order) return order;
  }
  // local: absent is -infinity.
  if (left.local === null && right.local !== null) return -1;
  if (left.local !== null && right.local === null) return 1;
  if (left.local !== null && right.local !== null) {
    const leftParts = left.local.split(".");
    const rightParts = right.local.split(".");
    const shared = Math.min(leftParts.length, rightParts.length);
    for (let i = 0; i < shared; i++) {
      const a = leftParts[i];
      const b = rightParts[i];
      const aNum = /^[0-9]+$/.test(a);
      const bNum = /^[0-9]+$/.test(b);
      if (aNum && bNum) {
        order = compareBigint(BigInt(a), BigInt(b));
        if (order) return order;
      } else if (aNum !== bNum) {
        // Numeric segments sort above alpha segments.
        return aNum ? 1 : -1;
      } else if (a !== b) {
        return a < b ? -1 : 1;
      }
    }
    if (leftParts.length !== rightParts.length) {
      return leftParts.length < rightParts.length ? -1 : 1;
    }
  }
  return 0;
}

function parseOp(params: Record<string, unknown>): Verdict {
  const limit = intLimit(params);
  if (params.kind === "other") {
    return { action: "refuse", reason: "not_semver" };
  }
  if (params.kind !== "str") {
    return fail("bad_facts", "semver parse kind malformed");
  }
  const text = rebuild(params.tokens, "parse");
  const parsed = parsePep440(text, limit);
  if (parsed === null) return { action: "refuse", reason: "invalid" };
  if (parsed.overLimitDigits !== null) {
    return {
      action: "raise_int_limit",
      digits: parsed.overLimitDigits,
    };
  }
  if (
    parsed.canonical !== text ||
    parsed.release.length !== 3 ||
    parsed.epoch !== 0n ||
    parsed.pre !== null ||
    parsed.post !== null ||
    parsed.dev !== null ||
    parsed.local !== null
  ) {
    return { action: "refuse", reason: "not_semver" };
  }
  return {
    action: "verdict",
    major: parsed.release[0].toString(),
    minor: parsed.release[1].toString(),
    patch: parsed.release[2].toString(),
  };
}

function legacyOp(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return { action: "raise", source };
  const limit = intLimit(params);
  if (params.truthy === false) {
    return { action: "verdict", value: true };
  }
  if (params.truthy !== true) {
    return fail("bad_facts", "semver truthy malformed");
  }
  const targetText = rebuild(params.target_tokens, "target");
  const target = parsePep440(targetText, limit);
  if (target === null) return { action: "verdict", value: true };
  if (target.overLimitDigits !== null) {
    return {
      action: "raise_int_limit",
      digits: target.overLimitDigits,
    };
  }
  // A non-string minimum is unparseable in the
  // locked packaging contract: conservatively
  // legacy, exactly like an invalid string.
  if (params.min_kind === "bytes_like" || params.min_kind === "other") {
    return { action: "verdict", value: true };
  }
  if (params.min_kind !== "str") {
    return fail("bad_facts", "semver min_kind malformed");
  }
  const minText = rebuild(params.min_tokens, "min");
  const min = parsePep440(minText, limit);
  if (min === null) return { action: "verdict", value: true };
  if (min.overLimitDigits !== null) {
    return { action: "raise_int_limit", digits: min.overLimitDigits };
  }
  return {
    action: "verdict",
    value: compareParsed(target, min) < 0,
  };
}

function semver(params: Record<string, unknown>): Verdict {
  switch (params.op) {
    case "parse":
      return parseOp(params);
    case "legacy":
      return legacyOp(params);
    default:
      return fail(
        "bad_facts",
        `unknown semver op: ${String(params.op)}`,
      );
  }
}

export interface SemverRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchSemver(
  request: SemverRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.semver_space_id);
  switch (request.method) {
    case "semver_judgement":
      return semver(params);
    default:
      return fail(
        "unknown_method",
        `unknown semver method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SemverRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSemver(request),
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
