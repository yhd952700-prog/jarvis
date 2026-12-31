// Update policy judgement core: whether an automatic update
// check may run, notify only, download, or must refuse an
// unsigned package, as deterministic verdicts. This core stores
// nothing and fetches nothing -- Python keeps the release
// manifest, signature verification, download and install as
// single truth, and passes typed facts only: the operator policy
// value, the allow-unsigned value, the check status enum,
// whether a release exists and whether its signature verified.
// A version string, a manifest URL, a signature, a file path
// and any credential never cross IPC; user-facing messages are
// refilled locally in Python.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/upgrade/autoupdate.py):
// - The policy rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python copy
//   is deleted. Quirks preserved: a missing/blank policy means
//   notify, an unknown policy is refused (never silently
//   notify), off never checks, notify never downloads, auto
//   downloads then refuses an unsigned package unless the
//   operator explicitly allowed unsigned, and the
//   allow-unsigned truthy table is exactly 1/true/yes/on
//   (case-insensitive, stripped) -- anything else is false.
// - Python value semantics are kept for JSON-crossing values:
//   str()/repr() rendering and Python strip/lower.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (update policy is global).
//   Sidecar unavailable fails closed in Python: the call raises
//   and no policy verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class UpdatePolicyCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "UpdatePolicyCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new UpdatePolicyCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python str.strip() whitespace set (str.isspace), wider than JS trim.
const PY_SPACE = new Set([
  "\t", "\n", "\v", "\f", "\r", " ", "\x1c", "\x1d", "\x1e", "\x1f",
  "\x85", "\xa0", "\u1680", "\u2000", "\u2001", "\u2002", "\u2003",
  "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

function pyStrip(text: string): string {
  let start = 0;
  let end = text.length;
  while (start < end && PY_SPACE.has(text[start])) start += 1;
  while (end > start && PY_SPACE.has(text[end - 1])) end -= 1;
  return text.slice(start, end);
}

interface Encoded {
  kind: string;
  value?: unknown;
  text?: string;
  repr?: string;
}

function asEncoded(value: unknown): Encoded {
  const obj = asObj(value);
  return typeof obj.kind === "string" ? (obj as Encoded) : { kind: "none" };
}

function pyStr(enc: Encoded): string {
  switch (enc.kind) {
    case "none":
      return "None";
    case "bool":
      return enc.value ? "True" : "False";
    case "str":
      return String(enc.value ?? "");
    default:
      return String(enc.text ?? "");
  }
}

function pyReprStr(text: string): string {
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of text) {
    const code = ch.codePointAt(0) ?? 0;
    if (ch === "\\") out += "\\\\";
    else if (ch === quote) out += "\\" + quote;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (code < 0x20 || code === 0x7f) {
      out += "\\x" + code.toString(16).padStart(2, "0");
    } else if (
      code === 0x85 || code === 0xa0 || code === 0xad ||
      (code >= 0x200b && code <= 0x200f) ||
      (code >= 0x202a && code <= 0x202e) ||
      (code >= 0x2060 && code <= 0x2064) || code === 0xfeff
    ) {
      out += "\\u" + code.toString(16).padStart(4, "0");
    } else out += ch;
  }
  return out + quote;
}

function pyRepr(enc: Encoded): string {
  if (enc.kind === "str") return pyReprStr(String(enc.value ?? ""));
  if (enc.kind === "other") return String(enc.repr ?? pyStr(enc));
  return pyStr(enc);
}

const POLICY_OFF = "off";
const POLICY_NOTIFY = "notify";
const POLICY_AUTO = "auto";
const POLICIES = new Set([POLICY_OFF, POLICY_NOTIFY, POLICY_AUTO]);
const TRUTHY = new Set(["1", "true", "yes", "on"]);

function normalizePolicy(enc: Encoded): string {
  if (enc.kind === "none") return POLICY_NOTIFY;
  if (enc.kind === "str" && pyStrip(String(enc.value ?? "")) === "") {
    return POLICY_NOTIFY;
  }
  const policy = pyStrip(pyStr(enc)).toLowerCase();
  if (!POLICIES.has(policy)) {
    return fail(
      "update_policy_invalid",
      `自动更新策略无效：${pyRepr(enc)}（只支持 off / notify / auto）`,
    );
  }
  return policy;
}

function allowUnsigned(enc: Encoded): boolean {
  // Explicit boolean passes through; anything else is judged by
  // the env truthy table over its Python str() form (the env
  // value itself crosses as a string or none).
  if (enc.kind === "bool") return Boolean(enc.value);
  if (enc.kind === "none") return false;
  return TRUTHY.has(pyStrip(pyStr(enc)).toLowerCase());
}

function decide(params: Obj): Record<string, unknown> {
  const policy = normalizePolicy(asEncoded(params.policy));
  const phase = String(params.phase ?? "");
  if (phase === "pre") {
    return { policy, action: policy === POLICY_OFF ? "skipped_off" : "check" };
  }
  if (phase === "post_check") {
    if (policy === POLICY_OFF) return { policy, action: "skipped_off" };
    const status = String(params.check_status ?? "");
    if (status !== "update_available" || params.has_release !== true) {
      return { policy, action: "none" };
    }
    return {
      policy,
      action: policy === POLICY_NOTIFY ? "notify" : "download",
    };
  }
  if (phase === "post_download") {
    if (params.signature_verified === true) {
      return { policy, action: "proceed" };
    }
    return {
      policy,
      action:
        params.allow_unsigned === true
          ? "proceed_unsigned_allowed"
          : "refused_unsigned",
    };
  }
  return fail("update_policy_invalid", `unknown decide phase: ${phase}`);
}

export interface UpdatePolicyRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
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

export function dispatchUpdatePolicy(
  request: UpdatePolicyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.update_policy_space_id);
  switch (request.method) {
    case "normalize":
      return { policy: normalizePolicy(asEncoded(params.value)) };
    case "allow_unsigned":
      return { allowed: allowUnsigned(asEncoded(params.value)) };
    case "decide":
      return decide(params);
    default:
      return fail(
        "unknown_method",
        `unknown update policy method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UpdatePolicyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUpdatePolicy(request),
      }),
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
