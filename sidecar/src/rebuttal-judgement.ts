// Rebuttal judgement core: the deterministic
// verdicts behind the reasoned-reply rebuttal
// mechanism -- risk flags (delete-important,
// overspend first money match over budget,
// known-wrong-path hits), structured fact
// conflict (numeric disjointness before negation,
// first matching fact wins), rebuttal triggering
// (fact conflict priority over risk), rebuttal
// presentation section selection, and group
// discussion conflict judgement (sourced side
// wins, equal sourcing stays unresolved). This
// core stores nothing and reads nothing -- Python
// keeps the user text, fact subjects/values/
// sources, wrong-path patterns and reasons, bot
// names and statement values, and passes typed
// facts only: regex hit booleans, money amounts
// with unit class, the budget value, digit
// sequences, per-entry hit/presence booleans,
// opaque subject/value group indices, and
// conversion error outcomes replayed in the
// deleted Python order. Raw text never crosses
// IPC.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/reasoned_reply.py assess_risk /
// check_fact_conflict / evaluate_rebuttal /
// format_rebuttal / summarize_group_discussion):
// the rules are JARVIS's own judgement, moved
// here verbatim so rebuttal judgement has ONE
// authority; the Python copy is deleted. Quirks
// preserved: the budget float conversion error
// replays only when a money match exists and the
// budget format error only on the first overspend
// match; a fact whose subject is absent still
// replays its conversion error; numeric conflict
// is checked before negation per fact; group
// pairs are judged in i<j order with subject
// conversion errors replaying at their loop turn;
// presentation errors replay only for a triggered
// decision. Sidecar unavailable fails closed in
// Python: no rebuttal verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: rebuttal judgement is owner-global and
// travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RebuttalCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RebuttalCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RebuttalCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : -1;
}

// Numeric fact: finite value, NaN, or signed
// infinity, so Python float semantics survive
// JSON transport exactly.
function asNumber(value: unknown): number {
  const fact = asObj(value);
  if (fact.kind === "nan") return Number.NaN;
  if (fact.kind === "inf") return fact.sign === -1 ? -Infinity : Infinity;
  return typeof fact.value === "number" ? fact.value : Number.NaN;
}

function asDigits(value: unknown): string[] {
  return asList(value).filter(
    (item): item is string => typeof item === "string",
  );
}

type Verdict = Record<string, unknown>;

function errorVerdict(fact: string, index = -1): Verdict {
  return { source: "error", fact, index };
}

// -- risk ---------------------------------------------------------------

function riskPlan(params: Obj): Verdict {
  if (asBool(params.text_error)) return errorVerdict("text");
  const flags: Obj[] = [];
  if (
    asBool(params.delete_scope_hit) ||
    (asBool(params.delete_hit) && asBool(params.scope_word_hit))
  ) {
    flags.push({ kind: "delete_important" });
  }
  if (asBool(params.budget_present)) {
    const money = asList(params.money).map(asObj);
    if (money.length > 0 && asBool(params.budget_float_error)) {
      return errorVerdict("budget_float");
    }
    const budget = asNumber(params.budget_value);
    for (let i = 0; i < money.length; i += 1) {
      let amount = asNumber(money[i].amount);
      if (asBool(money[i].wan)) amount *= 10000;
      if (amount > budget) {
        if (asBool(params.budget_format_error)) {
          return errorVerdict("budget_format");
        }
        flags.push({ kind: "overspend", match_index: i });
        break;
      }
    }
  }
  const known = asList(params.known).map(asObj);
  const iterErrorIndex = asInt(params.known_iter_error_index);
  for (let i = 0; ; i += 1) {
    if (i === iterErrorIndex) return errorVerdict("known_iter", i);
    if (i >= known.length) break;
    const entry = known[i];
    if (asBool(entry.error)) return errorVerdict("known_entry", i);
    if (asBool(entry.pattern_present) && asBool(entry.pattern_hit)) {
      if (asBool(entry.why_error)) return errorVerdict("known_why", i);
      if (asBool(entry.alt_error)) return errorVerdict("known_alt", i);
      flags.push({
        kind: "known_wrong_path",
        entry_index: i,
        detail_source: asBool(entry.why_present) ? "why" : "default",
        alternative_source: asBool(entry.alt_present)
          ? "alternative"
          : "default",
      });
    }
  }
  return { source: "judged", flags };
}

// -- fact conflict --------------------------------------------------------

function conflictPlan(params: Obj): Verdict {
  if (asBool(params.text_error)) return errorVerdict("text");
  const numbersInText = asDigits(params.numbers_in_text);
  const facts = asList(params.facts).map(asObj);
  const iterErrorIndex = asInt(params.facts_iter_error_index);
  for (let i = 0; ; i += 1) {
    if (i === iterErrorIndex) return errorVerdict("facts_iter", i);
    if (i >= facts.length) break;
    const fact = facts[i];
    if (asBool(fact.error)) return errorVerdict("fact_entry", i);
    if (!asBool(fact.subject_present) || !asBool(fact.subject_in_text)) {
      continue;
    }
    const numbersInValue = asDigits(fact.numbers_in_value);
    if (numbersInValue.length > 0 && numbersInText.length > 0) {
      const textSet = new Set(numbersInText);
      if (numbersInValue.every((n) => !textSet.has(n))) {
        return {
          source: "judged",
          conflict: {
            fact_index: i,
            kind: "numeric",
            source_present: asBool(fact.source_present),
          },
        };
      }
    }
    if (asBool(fact.negation_hit)) {
      return {
        source: "judged",
        conflict: {
          fact_index: i,
          kind: "negation",
          source_present: asBool(fact.source_present),
        },
      };
    }
  }
  return { source: "judged", conflict: null };
}

// -- evaluate -------------------------------------------------------------

function evaluatePlan(params: Obj): Verdict {
  if (asBool(params.text_error)) {
    return { source: "error", phase: "conflict", fact: "text", index: -1 };
  }
  const conflict = conflictPlan({
    ...asObj(params.conflict),
    text_error: false,
  });
  if (conflict.source === "error") {
    return { ...conflict, phase: "conflict" };
  }
  if (conflict.conflict !== null) {
    return {
      source: "judged",
      triggered: true,
      condition: "fact_conflict",
      conflict: conflict.conflict,
      flags: [],
    };
  }
  const risk = riskPlan({ ...asObj(params.risk), text_error: false });
  if (risk.source === "error") {
    return { ...risk, phase: "risk" };
  }
  const flags = asList(risk.flags);
  if (flags.length > 0) {
    return {
      source: "judged",
      triggered: true,
      condition: "risk",
      conflict: null,
      flags,
    };
  }
  return {
    source: "judged",
    triggered: false,
    condition: "",
    conflict: null,
    flags: [],
  };
}

// -- format ---------------------------------------------------------------

function formatPlan(params: Obj): Verdict {
  if (asBool(params.triggered_error)) return errorVerdict("triggered");
  if (!asBool(params.triggered)) {
    return {
      source: "judged",
      empty: true,
      show_reasons: false,
      show_evidence: false,
      show_alternative: false,
    };
  }
  if (asBool(params.explanation_error)) return errorVerdict("explanation");
  if (asBool(params.reasons_error)) return errorVerdict("reasons");
  if (asBool(params.evidence_error)) return errorVerdict("evidence");
  if (asBool(params.alternative_error)) return errorVerdict("alternative");
  return {
    source: "judged",
    empty: false,
    show_reasons: asBool(params.reasons_present),
    show_evidence:
      asBool(params.evidence_present) &&
      !asBool(params.evidence_is_no_evidence),
    show_alternative: asBool(params.alternative_present),
  };
}

// -- group discussion -----------------------------------------------------

function groupPlan(params: Obj): Verdict {
  if (asBool(params.construction_error)) {
    return errorVerdict("construction");
  }
  const items = asList(params.items).map(asObj);
  const rebuttals: Obj[] = [];
  const unresolved: Obj[] = [];
  for (let i = 0; i < items.length; i += 1) {
    const first = items[i];
    if (asBool(first.subject_error)) return errorVerdict("subject", i);
    if (!asBool(first.subject_present)) continue;
    for (let j = i + 1; j < items.length; j += 1) {
      const second = items[j];
      if (asBool(second.subject_error)) return errorVerdict("subject", j);
      if (asInt(second.subject_group) !== asInt(first.subject_group)) {
        continue;
      }
      if (asBool(first.value_error)) return errorVerdict("value", i);
      if (asBool(second.value_error)) return errorVerdict("value", j);
      if (
        !asBool(first.value_present) ||
        !asBool(second.value_present) ||
        asInt(first.value_group) === asInt(second.value_group)
      ) {
        continue;
      }
      if (asBool(first.sources_error)) return errorVerdict("sources", i);
      if (asBool(second.sources_error)) return errorVerdict("sources", j);
      if (asBool(first.bot_error)) return errorVerdict("bot", i);
      if (asBool(second.bot_error)) return errorVerdict("bot", j);
      const firstSourced = asBool(first.sources_present);
      const secondSourced = asBool(second.sources_present);
      if (firstSourced !== secondSourced) {
        const winner = firstSourced ? i : j;
        const loser = firstSourced ? j : i;
        if (asBool(items[winner].winner_value_error)) {
          return errorVerdict("winner_value", winner);
        }
        rebuttals.push({ winner, loser });
      } else {
        unresolved.push({ first: i, second: j });
      }
    }
  }
  return {
    source: "judged",
    rebuttals,
    unresolved,
    conclusion_kind:
      rebuttals.length > 0
        ? "rebuttals"
        : unresolved.length > 0
          ? "unresolved"
          : "none",
  };
}

export interface RebuttalRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchRebuttal(
  request: RebuttalRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.rebuttal_space_id);
  switch (request.method) {
    case "risk":
      return riskPlan(params);
    case "conflict":
      return conflictPlan(params);
    case "evaluate":
      return evaluatePlan(params);
    case "format":
      return formatPlan(params);
    case "group":
      return groupPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown rebuttal method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RebuttalRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRebuttal(request),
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
