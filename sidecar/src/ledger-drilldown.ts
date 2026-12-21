// Ledger drilldown core: the ops-console usage-ledger
// drilldown judgement (bot / task / model / key filter
// precedence, created-at string window, total-tokens
// fallback int(total or (int(in or 0) + int(out or 0))),
// kept-row limit with max(1, int(limit)) evaluated only
// after a kept row, and the kept total) as deterministic
// verdicts. This core stores nothing and reads nothing
// -- Python keeps the usage rows as single truth and
// passes typed facts only: identity-encoded actor /
// session / correlation / model / key codes, a
// lexicographic rank for the created-at string, and
// int-conversion outcome facts for the token fields and
// the limit. Actor names, session / correlation / key
// ids, model names, timestamps and credentials never
// cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/ops_console.py drilldown):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: filters
//   apply in bot, task (session OR correlation), model,
//   key, since, until order and a filtered-out row never
//   converts its token fields; a truthy non-string
//   equality filter matches nothing (the old str(...) !=
//   filter), while a truthy non-string since/until
//   raises TypeError when reached (the old str <
//   non-str comparison); total_tokens is int(total) when
//   total is truthy, else int(in or 0) + int(out or 0)
//   with in converted before out and falsy in/out never
//   converted; the limit is max(1, int(limit)) checked
//   after each kept row, so a bad limit with nothing
//   kept never errors and rows after the limit break
//   are never judged (including non-dict rows, which
//   raise AttributeError only when reached). Conversion
//   failures report the Python error name. Token values
//   and the kept total return as decimal strings so
//   exact big integers survive.
// - Fact encoding is Python-side shape conversion only:
//   identity strings become codes, created-at strings
//   become ranks, and int(value) outcomes (value or
//   error name) are captured per field; which outcome
//   applies, in which order, is judged only here.
//   Custom objects with side-effecting __bool__/__int__/
//   __str__, non-mapping rows with a .get method, and
//   generator row sources (consumed by the adapter's
//   encoding pass) are outside the typed surface.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing (the ops console is for the local
//   owner). Sidecar unavailable fails closed in Python:
//   the call raises, no drilldown is fabricated. CSV /
//   JSON export rendering stays Python over this
//   verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class LedgerDrilldownCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LedgerDrilldownCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LedgerDrilldownCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface IntFact {
  truthy: boolean;
  value: string | null;
  error: string | null;
}

function asIntFact(raw: unknown): IntFact {
  const obj = asObj(raw);
  return {
    truthy: obj.truthy === true,
    value: typeof obj.value === "string" ? obj.value : null,
    error: typeof obj.error === "string" ? obj.error : null,
  };
}

interface FilterFact {
  truthy: boolean;
  kind: string;
  code: number | null;
}

function asFilter(raw: unknown): FilterFact {
  const obj = asObj(raw);
  return {
    truthy: obj.truthy === true,
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    code: typeof obj.code === "number" ? obj.code : null,
  };
}

function codeOf(raw: unknown): number {
  return typeof raw === "number" ? raw : -1;
}

// int(fact) when the old code would convert it: the
// captured error name, else the exact integer.
function convert(fact: IntFact): bigint | string {
  if (fact.error !== null) return fact.error;
  if (fact.value === null) return "TypeError";
  try {
    return BigInt(fact.value);
  } catch {
    return "ValueError";
  }
}

function judge(params: Obj): Record<string, unknown> {
  const bot = asFilter(params.bot);
  const task = asFilter(params.task);
  const model = asFilter(params.model);
  const keyId = asFilter(params.key_id);
  const since = asFilter(params.since);
  const until = asFilter(params.until);
  const limit = asIntFact(params.limit);
  const rows = Array.isArray(params.rows) ? params.rows : [];
  const items: Record<string, unknown>[] = [];
  let totalTokens = 0n;
  for (let index = 0; index < rows.length; index += 1) {
    const row = asObj(rows[index]);
    if (typeof row.bad === "string") return { error: "AttributeError" };
    if (bot.truthy &&
        (bot.kind !== "str" || codeOf(row.actor_code) !== bot.code)) {
      continue;
    }
    if (task.truthy &&
        (task.kind !== "str" ||
         (codeOf(row.session_code) !== task.code &&
          codeOf(row.correlation_code) !== task.code))) {
      continue;
    }
    if (model.truthy &&
        (model.kind !== "str" || codeOf(row.model_code) !== model.code)) {
      continue;
    }
    if (keyId.truthy &&
        (keyId.kind !== "str" || codeOf(row.key_code) !== keyId.code)) {
      continue;
    }
    const createdRank = codeOf(row.created_rank);
    if (since.truthy) {
      if (since.kind !== "str" || since.code === null) {
        return { error: "TypeError" };
      }
      if (createdRank < since.code) continue;
    }
    if (until.truthy) {
      if (until.kind !== "str" || until.code === null) {
        return { error: "TypeError" };
      }
      if (createdRank > until.code) continue;
    }
    const total = asIntFact(row.total);
    let tokens: bigint;
    if (total.truthy) {
      const converted = convert(total);
      if (typeof converted === "string") return { error: converted };
      tokens = converted;
    } else {
      const tokensIn = asIntFact(row.tokens_in);
      const tokensOut = asIntFact(row.tokens_out);
      let inValue = 0n;
      let outValue = 0n;
      if (tokensIn.truthy) {
        const converted = convert(tokensIn);
        if (typeof converted === "string") return { error: converted };
        inValue = converted;
      }
      if (tokensOut.truthy) {
        const converted = convert(tokensOut);
        if (typeof converted === "string") return { error: converted };
        outValue = converted;
      }
      tokens = inValue + outValue;
    }
    items.push({ index, total_tokens: tokens.toString() });
    totalTokens += tokens;
    const limitValue = convert(limit);
    if (typeof limitValue === "string") return { error: limitValue };
    const cap = limitValue > 1n ? limitValue : 1n;
    if (BigInt(items.length) >= cap) break;
  }
  return {
    items,
    count: items.length,
    total_tokens: totalTokens.toString(),
    error: null,
  };
}

export interface LedgerDrilldownRequest {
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

export function dispatchLedgerDrilldown(
  request: LedgerDrilldownRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ledger_drilldown_space_id);
  switch (request.method) {
    case "judge":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown ledger drilldown method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LedgerDrilldownRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLedgerDrilldown(request),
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
