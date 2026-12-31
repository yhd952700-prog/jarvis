// Deductive reasoning judgement core: the
// deterministic verdicts behind Reasoner in
// src/ai/reasoning/deductive.py (exported as
// Reasoner via src/ai/reasoning/__init__.py) --
// forward-chaining closure (known set, rule
// order per pass, already-known conclusion
// skip, premise-subset firing, firing order,
// confidence/justification picks) and the
// reason branch (provider present with a
// generate attribute vs no-provider fallback,
// confidence/justification picks). The former
// Python judgement in deductive.py is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python probes
// only (container/element shape, equality-id
// assignment, sorted premise order, context
// list copy, provider presence, hasattr
// generate, the generate call itself) and
// extracts typed facts. Premise, rule,
// conclusion, question, context and answer
// text never cross IPC; the Python adapter
// refills the exact old values locally per
// this verdict. A core outage fails closed:
// no verdict is fabricated.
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
// Python probe execution stays Python (equality
// and sorted-order probes -- Python code-point
// ordering is not reimplemented here); only
// typed facts (equality ids, sorted id order,
// probe outcomes, branch booleans) enter IPC.
// Narrowing registered: deduce accepts only
// list/tuple containers of exact str elements
// (the annotated shape; the old code also
// accepted arbitrary iterables/hashables with
// evil eq/hash/lt probe order, which no
// production caller passes). Quirks preserved:
// rules are re-scanned in input order each
// pass, a conclusion already known is skipped
// even when its premises hold, an empty
// premise rule always fires, duplicate
// premises keep their duplicates in the step,
// and reason falls back whenever the provider
// is absent or has no generate attribute.
// Unknown methods and malformed facts are
// refused, never faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: deductive reasoning is not bound to a
// Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ReasoningDeductiveCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ReasoningDeductiveCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ReasoningDeductiveCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts", `reasoning deductive fact ${fact} is not valid`);
}

// A staged probe fact: boolean when the old code
// reached that probe, null when it short-circuited
// before it. Anything else is malformed.
function stagedBool(
  params: Record<string, unknown>,
  name: string,
): boolean | null {
  const value = params[name];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function idArray(
  value: unknown,
  name: string,
  distinct: number,
): number[] {
  if (!Array.isArray(value)) return badFacts(name);
  for (const item of value) {
    if (typeof item !== "number" || !Number.isInteger(item)
        || item < 0 || item >= distinct) {
      return badFacts(name);
    }
  }
  return value as number[];
}

function judgeDeduce(
  params: Record<string, unknown>,
): Verdict {
  const outcome = params.probe_outcome;
  if (outcome !== "error" && outcome !== "value") {
    return badFacts("probe_outcome");
  }
  if (outcome === "error") {
    if (params.premise_ids !== undefined
        || params.rules !== undefined
        || params.distinct_count !== undefined) {
      return badFacts("premise_ids");
    }
    return { pick: "raise_probe" };
  }
  const distinct = params.distinct_count;
  if (typeof distinct !== "number"
      || !Number.isInteger(distinct) || distinct < 0) {
    return badFacts("distinct_count");
  }
  const premiseIds = idArray(
    params.premise_ids, "premise_ids", distinct);
  if (!Array.isArray(params.rules)) return badFacts("rules");
  const rules: { conds: number[]; conclusion: number }[] = [];
  for (const raw of params.rules) {
    const rule = asObj(raw);
    const conds = idArray(rule.cond_ids, "cond_ids", distinct);
    const conclusion = rule.conclusion_id;
    if (typeof conclusion !== "number"
        || !Number.isInteger(conclusion)
        || conclusion < 0 || conclusion >= distinct) {
      return badFacts("conclusion_id");
    }
    rules.push({ conds, conclusion });
  }
  // Forward-chaining closure: known set seeded
  // from premises, rules re-scanned in input
  // order each pass until a pass fires nothing.
  const known = new Set<number>(premiseIds);
  const fired: number[] = [];
  let changed = true;
  while (changed) {
    changed = false;
    for (let index = 0; index < rules.length; index += 1) {
      const rule = rules[index];
      if (known.has(rule.conclusion)) continue;
      if (rule.conds.every((cond) => known.has(cond))) {
        fired.push(index);
        known.add(rule.conclusion);
        changed = true;
      }
    }
  }
  return {
    pick: "steps",
    steps: fired.map((rule) => ({
      rule,
      confidence: 1.0,
      justification: "deduction",
    })),
  };
}

function judgeReason(
  params: Record<string, unknown>,
): Verdict {
  const outcome = params.ctx_outcome;
  if (outcome !== "error" && outcome !== "value") {
    return badFacts("ctx_outcome");
  }
  const providerPresent = stagedBool(params, "provider_present");
  const hasGenerate = stagedBool(params, "has_generate");
  if (outcome === "error") {
    if (providerPresent !== null || hasGenerate !== null) {
      return badFacts("provider_present");
    }
    return { pick: "raise_probe" };
  }
  if (providerPresent === null) {
    return badFacts("provider_present");
  }
  if (!providerPresent) {
    if (hasGenerate !== null) return badFacts("has_generate");
    return {
      pick: "fallback",
      confidence: 0.0,
      justification: "no-provider-fallback",
    };
  }
  if (hasGenerate === null) return badFacts("has_generate");
  if (!hasGenerate) {
    return {
      pick: "fallback",
      confidence: 0.0,
      justification: "no-provider-fallback",
    };
  }
  return {
    pick: "generate",
    confidence: 0.5,
    justification: "generative",
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "deduce") return judgeDeduce(params);
  if (method === "reason") return judgeReason(params);
  return fail(
    "unknown_method",
    `unknown reasoning deductive method: ${method}`);
}

export interface ReasoningDeductiveRequest {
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

export function dispatchReasoningDeductive(
  request: ReasoningDeductiveRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.reasoning_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ReasoningDeductiveRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchReasoningDeductive(request),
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
