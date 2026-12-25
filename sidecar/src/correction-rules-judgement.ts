// Correction rules judgement core: the
// deterministic verdicts behind
// src/ai/correction_rules.py -- scope alias
// normalisation with the bot-name limit, the
// content non-empty/limit gate, source/reason
// truncation limits, disk-row normalisation
// (blank id/content drop, status fallback,
// over-long scope drop, history shape), list
// selection (effective global-first stable
// order, per-scope filter, revoked filter),
// get first-match, revoke existence gate with
// idempotent already-revoked and history
// trimming, and rules-block tag selection. The
// former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python probes staged in
// the old order, extracting typed facts only:
// equality/truthiness booleans and text
// lengths. Bot, content, source, reason, by
// and rule id text never cross IPC and are
// refilled locally; JSON storage, locks,
// clocks, uuid and audit stay Python executor
// work. A core outage fails closed: no verdict
// is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python coercion/equality/truthiness probes
// stay Python; only their typed facts enter
// IPC. Narrowing registered: gateway/tool
// bounded plain str inputs and JSON-shaped
// store rows written by add_rule/revoke_rule
// (or hand-edited JSON of the same shape).
// Quirks preserved: the content gate precedes
// the scope gate in add; global aliases match
// case-insensitively for ASCII and exactly
// for the Chinese aliases; effective listing
// puts global rules first with stable order
// and ignores the bot argument; revoking an
// already-revoked rule is an idempotent no-op
// returning the row; revoke_reason truncates
// to 500 while the history reason does not;
// disk rows with an unknown status fall back
// to active and a non-list history to empty.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: correction rules are not bound
// to a Space, so calls travel under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CorrectionRulesCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CorrectionRulesCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CorrectionRulesCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `correction rules fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `correction rules fact ${key} is not a count`);
  }
  return value;
}

function boolArr(value: unknown, key: string): boolean[] {
  return asArr(value).map((item) => {
    if (typeof item !== "boolean") {
      return fail(
        "bad_facts", `correction rules fact ${key} is not boolean`);
    }
    return item;
  });
}

function raiseIfError(
  params: Record<string, unknown>,
): Verdict | null {
  const source = params.error_source;
  if (source === null || source === undefined) return null;
  if (typeof source !== "string" || !source) {
    return fail(
      "bad_facts", "correction rules error source is not a name");
  }
  return { action: "raise", source };
}

// Legacy normalise_scope: a global alias (seven
// equality probes, lower-cased and raw) wins
// before the 128-character bot-name limit.
function scopeKind(
  fact: Record<string, unknown>,
): "global" | "bot" | "too_long" {
  const lower = boolArr(fact.eq_lower, "eq_lower");
  const raw = boolArr(fact.eq_raw, "eq_raw");
  if (lower.length !== 7 || raw.length !== 7) {
    return fail(
      "bad_facts", "correction rules scope facts incomplete");
  }
  if (lower.some(Boolean) || raw.some(Boolean)) return "global";
  return intFact(fact, "length") > 128 ? "too_long" : "bot";
}

function judgeScope(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const kind = scopeKind(params);
  if (kind === "too_long") return { action: "refuse_bot_long" };
  return { action: "ok", scope_kind: kind };
}

function judgeContent(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (boolFact(params, "empty")) {
    return { action: "refuse_content_empty" };
  }
  if (intFact(params, "length") > 2000) {
    return { action: "refuse_content_long" };
  }
  return { action: "ok" };
}

function judgeAddTail(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return {
    action: "ok",
    source_keep: Math.min(intFact(params, "source_length"), 500),
  };
}

function judgeNormaliseRows(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const rows = asArr(params.rows).map(asObj).map((row) => {
    if (!boolFact(row, "is_dict")
        || boolFact(row, "id_empty")
        || boolFact(row, "content_empty")) {
      return { keep: false };
    }
    const kind = scopeKind(row);
    if (kind === "too_long") return { keep: false };
    const statusEq = boolArr(row.status_eq, "status_eq");
    if (statusEq.length !== 2) {
      return fail(
        "bad_facts", "correction rules status facts incomplete");
    }
    return {
      keep: true,
      scope_kind: kind,
      // Unknown status falls back to active;
      // only an exact revoked stays revoked.
      status: statusEq[1] ? "revoked" : "active",
      source_keep: Math.min(intFact(row, "source_length"), 500),
      history_list: boolFact(row, "history_list"),
    };
  });
  return { action: "ok", rows };
}

function judgeList(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const effective = boolFact(params, "effective_present");
  const botGiven = boolFact(params, "bot_present");
  let kind: "global" | "bot" | "too_long" | null = null;
  if (effective || botGiven) {
    kind = scopeKind(asObj(params.scope));
    if (kind === "too_long") return { action: "refuse_bot_long" };
  }
  const includeRevoked = boolFact(params, "include_revoked");
  const rows = asArr(params.rows).map(asObj);
  let indices = rows.map((_, index) => index);
  if (effective) {
    // Global first, then the target bot; stable
    // within each group (legacy sort key).
    const rank = (index: number): number => {
      const row = rows[index];
      if (boolFact(row, "bot_global")) return 0;
      if (boolFact(row, "bot_eq_target")) return 1;
      return 2;
    };
    indices = indices
      .filter((index) => rank(index) < 2)
      .sort((a, b) => rank(a) - rank(b) || a - b);
  } else if (botGiven) {
    indices = indices.filter((index) => {
      const row = rows[index];
      return kind === "global"
        ? boolFact(row, "bot_global")
        : boolFact(row, "bot_eq_target");
    });
  }
  if (!includeRevoked) {
    indices = indices.filter(
      (index) => boolFact(rows[index], "status_active"));
  }
  return { action: "ok", indices, scope_kind: kind };
}

function judgeFind(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const matches = boolArr(params.matches, "matches");
  const index = matches.indexOf(true);
  return index >= 0
    ? { action: "found", index }
    : { action: "missing" };
}

function judgeRevokeGate(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return boolFact(params, "empty")
    ? { action: "refuse_missing_id" }
    : { action: "ok" };
}

function judgeRevokeFind(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const matches = boolArr(params.matches, "matches");
  const revoked = boolArr(params.revoked, "revoked");
  const historyLens = asArr(params.history_lens).map((value) => {
    if (typeof value !== "number" || !Number.isInteger(value)
        || value < 0) {
      return fail(
        "bad_facts", "correction rules history length invalid");
    }
    return value;
  });
  if (revoked.length !== matches.length
      || historyLens.length !== matches.length) {
    return fail(
      "bad_facts", "correction rules revoke facts incomplete");
  }
  const index = matches.indexOf(true);
  if (index < 0) return { action: "refuse_missing" };
  if (revoked[index]) return { action: "idempotent", index };
  // Legacy appends then trims history to the
  // last 50 entries.
  const total = historyLens[index] + 1;
  return {
    action: "ok",
    index,
    history_drop: Math.max(0, total - 50),
  };
}

function judgeRevokeTail(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return {
    action: "ok",
    reason_keep: Math.min(intFact(params, "reason_length"), 500),
  };
}

function judgeBlock(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const globals = boolArr(params.globals, "globals");
  return {
    action: "ok",
    empty: globals.length === 0,
    tags: globals.map((g) => (g ? "global" : "bot")),
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "correction_rules") {
    return fail(
      "unknown_method",
      `unknown correction rules method: ${method}`);
  }
  switch (params.phase) {
    case "scope": return judgeScope(params);
    case "content": return judgeContent(params);
    case "add_tail": return judgeAddTail(params);
    case "normalise_rows": return judgeNormaliseRows(params);
    case "list": return judgeList(params);
    case "find": return judgeFind(params);
    case "revoke_gate": return judgeRevokeGate(params);
    case "revoke_find": return judgeRevokeFind(params);
    case "revoke_tail": return judgeRevokeTail(params);
    case "block": return judgeBlock(params);
    default:
      return fail(
        "unknown_phase",
        `unknown correction rules phase: ${String(params.phase)}`);
  }
}

export interface CorrectionRulesRequest {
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

export function dispatchCorrectionRules(
  request: CorrectionRulesRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.correction_rules_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CorrectionRulesRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCorrectionRules(request),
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
