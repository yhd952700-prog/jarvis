// Push notification dedup and result-classification core:
// the once-only gate (no id, in-process attempted set,
// on-disk ledger entries, blank-account no-broadcast), the
// sender-result status classification (reason precedence
// over the sent count, Python int() conversion quirks for
// sent/failed) and the ledger shape normalisation as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps the kind, item id, title,
// body, url, tag and account, the actual sending, the
// ledger file IO and the entry assembly as single truth,
// and passes typed facts only: presence booleans, value
// kinds, numeric values and the sender's system reason
// string. Item ids, notification text, urls, tags,
// accounts and credentials never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/tasks/push_ledger.py):
// - The push rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: a ledger hit marks
//   the in-process attempted set, an attempted hit does
//   not consult the ledger; a blank account never
//   broadcasts (raw reason no_account); reason
//   disabled/no_account/no_subscriptions outranks a
//   positive sent count; sent/failed go through Python
//   int(value or 0) (falsy becomes 0, bool counts as 1,
//   float rounds toward zero, numeric strings parse with
//   sign/single underscores/Unicode decimal digits and
//   the 4300-digit limit, int(float infinity) is
//   OverflowError, int(float nan) and unparseable strings
//   are ValueError, truthy list/dict/other is TypeError, int(bytes)
//   parses ASCII-only,
//   sent converts before failed); a non-dict sender
//   result is AttributeError; a corrupt or non-dict
//   ledger file normalises to empty entries, a dict
//   without entries gains them.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (the
//   notification is for the local owner). Sidecar
//   unavailable fails closed in Python: nothing is sent
//   and the dedup slot is not burned, so a later retry
//   stays possible; no verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class PushLedgerCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PushLedgerCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PushLedgerCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface Fact {
  kind: string;
  value: unknown;
  truthy: boolean;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
    truthy: obj.truthy === true,
  };
}

const PY_WHITESPACE = new Set([
  " ", "\t", "\n", "\v", "\f", "\r", "\u001c", "\u001d", "\u001e",
  "\u001f", "\u0085", "\u00a0", "\u1680", "\u2000", "\u2001", "\u2002",
  "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

const ND_ZERO_STARTS: ReadonlyArray<number> = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6,
  0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040, 0x1090,
  0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50, 0x1bb0,
  0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0, 0xaa50,
  0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0, 0x11136,
  0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0, 0x11730,
  0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50, 0x16a60,
  0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec, 0x1d7f6,
  0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0,
];

function ndDigit(ch: string): number | null {
  const cp = ch.codePointAt(0);
  if (cp === undefined) return null;
  for (const start of ND_ZERO_STARTS) {
    if (cp >= start && cp <= start + 9) return cp - start;
  }
  return null;
}

// Python int(str), exact: strip, optional sign, decimal
// digits with single underscores strictly between digits,
// 4300-digit conversion limit.
function parsePythonIntExact(raw: string): bigint | null {
  const chars = Array.from(raw);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  if (lo >= hi) return null;
  let sign = 1n;
  if (chars[lo] === "+" || chars[lo] === "-") {
    sign = chars[lo] === "-" ? -1n : 1n;
    lo += 1;
  }
  if (lo >= hi) return null;
  let digits = 0;
  let value = 0n;
  let prevDigit = false;
  for (let i = lo; i < hi; i += 1) {
    const ch = chars[i];
    if (ch === "_") {
      if (!prevDigit || i + 1 >= hi || ndDigit(chars[i + 1]) === null) {
        return null;
      }
      prevDigit = false;
      continue;
    }
    const digit = ndDigit(ch);
    if (digit === null) return null;
    digits += 1;
    if (digits > 4300) return null;
    value = value * 10n + BigInt(digit);
    prevDigit = true;
  }
  if (!prevDigit) return null;
  return sign * value;
}

function gate(params: Obj): Record<string, unknown> {
  if (params.has_item_id !== true) {
    return { action: "skip_no_id", mark_attempted: false, send_mode: null };
  }
  if (params.in_attempted === true) {
    return { action: "skip_duplicate", mark_attempted: false, send_mode: null };
  }
  if (params.ledger_checked !== true) {
    return { action: "check_ledger", mark_attempted: false, send_mode: null };
  }
  if (params.in_ledger === true) {
    return { action: "skip_duplicate", mark_attempted: true, send_mode: null };
  }
  return {
    action: "proceed",
    mark_attempted: true,
    send_mode: params.account_blank === true ? "no_account" : "send",
  };
}

// Python int(value or 0): falsy short-circuits to 0 before
// any conversion; the error name is what the old outer
// except recorded as error:<name>.
function pyIntOrZero(fact: Fact): bigint | string {
  if (!fact.truthy) return 0n;
  if (fact.kind === "bool") return 1n;
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      return BigInt(fact.value);
    } catch {
      return "ValueError";
    }
  }
  if (fact.kind === "float") {
    if (fact.value === "inf" || fact.value === "-inf") return "OverflowError";
    if (fact.value === "nan") return "ValueError";
    if (typeof fact.value === "number") return BigInt(Math.trunc(fact.value));
    return "ValueError";
  }
  if (fact.kind === "string" && typeof fact.value === "string") {
    return parsePythonIntExact(fact.value) ?? "ValueError";
  }
  if (fact.kind === "bytes" && typeof fact.value === "string") {
    // Python int(bytes): ASCII digits/whitespace only --
    // the Unicode whitespace/digit acceptance of int(str)
    // does not apply (latin-1 carrier from the adapter).
    if (/[^\x00-\x7f]/.test(fact.value)) return "ValueError";
    const ascii = fact.value.replace(/[\u0085\u00a0]/g, "\u0000");
    return parsePythonIntExact(ascii) ?? "ValueError";
  }
  return "TypeError";
}

function classify(params: Obj): Record<string, unknown> {
  if (params.raw_kind !== "dict") {
    return { status: null, sent: null, failed: null, reason: null, error: "AttributeError" };
  }
  const sent = pyIntOrZero(asFact(params.sent));
  if (typeof sent === "string") {
    return { status: null, sent: null, failed: null, reason: null, error: sent };
  }
  const failed = pyIntOrZero(asFact(params.failed));
  if (typeof failed === "string") {
    return { status: null, sent: null, failed: null, reason: null, error: failed };
  }
  const reasonFact = asFact(params.reason);
  // Python: str(raw.get("reason") or ""). A truthy
  // non-string's str() form can only equal a known reason
  // through a custom __str__, which JSON-origin sender
  // results cannot carry; the adapter refills the original
  // string locally when reason comes back null.
  const reason =
    reasonFact.kind === "string" && typeof reasonFact.value === "string"
      ? reasonFact.value
      : reasonFact.truthy
        ? null
        : "";
  let status: string;
  if (reason === "disabled") status = "skipped_disabled";
  else if (reason === "no_account") status = "skipped_no_account";
  else if (reason === "no_subscriptions") status = "skipped_no_subscriptions";
  else if (sent > 0n) status = "sent";
  else status = "failed";
  return {
    status,
    sent: sent.toString(),
    failed: failed.toString(),
    reason,
    error: null,
  };
}

function ledgerShape(params: Obj): Record<string, unknown> {
  if (params.parse_ok !== true || params.is_dict !== true) {
    return { shape: "empty" };
  }
  return { shape: params.has_entries === true ? "keep" : "keep_add_entries" };
}

export interface PushLedgerRequest {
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

export function dispatchPushLedger(
  request: PushLedgerRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.push_ledger_space_id);
  switch (request.method) {
    case "gate":
      return gate(params);
    case "classify":
      return classify(params);
    case "ledger_shape":
      return ledgerShape(params);
    default:
      return fail(
        "unknown_method",
        `unknown push ledger method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PushLedgerRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPushLedger(request),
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
