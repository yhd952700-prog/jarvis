// Version change judgement core: given the latest comparable
// snapshot of a tracked repository and the current fetch result,
// judge whether the version really moved (first capture is not a
// change, a failed fetch never creates or poisons a change, a
// release-interface failure compares commits only so a missing tag
// is not faked into a version change, legacy snapshots without a
// stored tag treat version as tag when it differs from the commit)
// with the exact reason texts. Deterministic judgement only: this
// core fetches nothing and stores nothing -- Python keeps GitHub
// fetching, snapshot/change persistence and report assembly as
// single truth and applies the verdict. Version, tag and commit
// strings are public repository metadata and are the judgement
// input; no user content crosses IPC.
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
// deleted Python judgement in src/intel/changes.py):
// - The first-capture / current-unavailable / tag-vs-commit rules
//   and the exact reason texts ("first_capture",
//   "current_unavailable", "version_unchanged",
//   "<previous> -> <current>") are JARVIS's own judgement, moved
//   here verbatim so version-change judgement has ONE authority;
//   the Python copy is deleted.
// - Python value semantics are kept for JSON-crossing values:
//   truthiness (empty string/list/object, 0 and false are falsy),
//   str() conversion of the previous version/commit, raw tag
//   passthrough, and Python equality (True == 1) for the tag and
//   commit comparisons. Integer-valued floats are indistinguishable
//   from ints after JSON parsing and render as ints.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Intel scanning
//   is global, so calls travel under the global_legacy bucket,
//   which grants nothing. Sidecar unavailable fails closed in
//   Python: the scan raises -- no change verdict is fabricated
//   and no snapshot comparison is guessed locally.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class VersionChangeError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "VersionChangeError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new VersionChangeError(reason, message);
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
  if (aNum !== null || bNum !== null) {
    return aNum !== null && bNum !== null && aNum === bNum;
  }
  if (a === null || b === null) return a === b;
  if (typeof a === "string" || typeof b === "string") return a === b;
  if (Array.isArray(a) || Array.isArray(b)) {
    return (
      Array.isArray(a) &&
      Array.isArray(b) &&
      a.length === b.length &&
      a.every((item, index) => pyEqual(item, b[index]))
    );
  }
  if (typeof a === "object" && typeof b === "object") {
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

export function judgeDetect(params: Obj): Record<string, unknown> {
  const previousRaw = params.previous ?? null;
  if (
    previousRaw !== null &&
    (typeof previousRaw !== "object" || Array.isArray(previousRaw))
  ) {
    fail("previous_invalid", "previous snapshot must be an object or null");
  }
  const previous = previousRaw as Obj | null;
  const currentVersion = params.current_version ?? null;
  const currentCommit = params.current_commit ?? null;
  const currentAvailable = params.current_available;

  const previousVersion =
    previous !== null && pyTruthy(previous) && pyTruthy(previous.version)
      ? pyStr(previous.version)
      : null;
  const previousCommit =
    previous !== null && pyTruthy(previous) && pyTruthy(previous.commit_sha)
      ? pyStr(previous.commit_sha)
      : null;
  let previousTag: unknown =
    previous !== null && pyTruthy(previous) ? (previous.tag ?? null) : null;
  if (
    !pyTruthy(previousTag) &&
    previousVersion !== null &&
    previousVersion !== previousCommit
  ) {
    // Legacy snapshot compat: no stored tag, version differing from
    // commit counts as the tag.
    previousTag = previousVersion;
  }

  let decision: Obj;
  if (previous === null) {
    decision = {
      changed: false,
      first_capture: true,
      previous_version: null,
      current_version: currentVersion,
      previous_commit: null,
      current_commit: currentCommit,
      reason: "first_capture",
    };
  } else if (
    !pyTruthy(currentAvailable) ||
    (currentVersion === null && currentCommit === null)
  ) {
    decision = {
      changed: false,
      first_capture: false,
      previous_version: previousVersion,
      current_version: currentVersion,
      previous_commit: previousCommit,
      current_commit: currentCommit,
      reason: "current_unavailable",
    };
  } else {
    // Release interface failure leaves current_version null (commit
    // never impersonates a tag): compare commits only then, so
    // "v1.0.0 -> aaa111" is not faked into a version change.
    const tagChanged =
      pyTruthy(currentVersion) && !pyEqual(previousTag, currentVersion);
    const commitChanged =
      currentCommit !== null && !pyEqual(previousCommit, currentCommit);
    const changed = tagChanged || commitChanged;
    const previousDisplay = pyTruthy(previousTag)
      ? previousTag
      : previousVersion !== null
        ? previousVersion
        : previousCommit;
    const currentDisplay = pyTruthy(currentVersion)
      ? currentVersion
      : currentCommit;
    decision = {
      changed,
      first_capture: false,
      previous_version: previousVersion,
      current_version: currentVersion,
      previous_commit: previousCommit,
      current_commit: currentCommit,
      reason: changed
        ? `${pyStr(previousDisplay)} -> ${pyStr(currentDisplay)}`
        : "version_unchanged",
    };
  }
  return { decision };
}

export interface VersionChangeRequest {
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

export function dispatchVersionChange(
  request: VersionChangeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.change_space_id);
  switch (request.method) {
    case "detect":
      return judgeDetect(params);
    default:
      return fail(
        "unknown_method",
        `unknown version change method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VersionChangeRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchVersionChange(request) }),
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
