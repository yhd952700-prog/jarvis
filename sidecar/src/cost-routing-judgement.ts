// Cost-routing grade judgement core: the
// deterministic verdicts behind
// src/ai/cost_routing.py -- looks_light
// normalises str(message or "").strip().lower(),
// empty is False, a greeting hit within 12
// chars is True, else a light-intent keyword
// hit decides; grade_turn returns pinned for
// an explicit model, hard for member-task /
// previous-tools / over-4000-token context
// (G3 before G4), estimates tokens only when
// context_tokens is None, light only at <=800
// tokens with looks_light, hard otherwise.
// The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python keeps
// the probes (flag truthiness, context
// is-None, token estimate, threshold
// comparisons, string normalisation / length /
// greeting / keyword probes, each only on the
// branch the old short-circuit reached) as
// the data plane, passing typed facts only:
// outcome enums, truthiness/comparison
// booleans and probe error stages. The
// message text, cleaned text and exception
// text never cross IPC and are refilled
// locally. A core outage fails closed and no
// grade verdict is fabricated. Production
// callers: gateway chat, ai auto_pick and
// model_hub service.
//
// Upstream provenance: validator judgement
// form after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*.
// Directory-level licence:
// packages/shared/package.json declares
// "license": "MIT", covered by the
// repository root LICENSE (MIT); no
// upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in
// these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
// Upstream source was not checked out or
// copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// cost-routing contract, moved here verbatim.
// Quirks preserved: grading only ever lets a
// clearly-light turn through (the fallback is
// always hard), G3 scale runs before G4 light
// shape, token estimation runs only when
// context_tokens is None and only after the
// pinned/member/previous-tools gates, the
// greeting shortcut needs len <= 12 while the
// keyword scan has no length cap, and
// looks_light coerces via str(message or "").
// Narrowing registered: evil truthiness /
// comparison / string hooks and the token
// estimator keep their Python probes locally
// in the old order (probe sequencing
// short-circuits exactly where the old code
// did, with one IPC verdict between stages so
// later probes only run on the branch the old
// code reached); only typed facts cross, and
// this core selects the verdict and error
// stage for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: cost-routing judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CostRoutingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CostRoutingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CostRoutingCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function errorStage(facts: Facts): string | null {
  return typeof facts.error_stage === "string" && facts.error_stage
    ? facts.error_stage
    : null;
}

function invalid(): never {
  return fail("invalid_facts", "cost-routing facts carry no verdict");
}

function probeError(facts: Facts): Verdict | null {
  if (facts.outcome !== "error") return null;
  const stage = errorStage(facts);
  return stage ? { action: "raise_probe", stage } : invalid();
}

function boolFact(
  facts: Facts,
  key: string,
  whenTrue: string,
  whenFalse: string,
): Verdict {
  const error = probeError(facts);
  if (error) return error;
  if (facts[key] === true) return { action: whenTrue };
  if (facts[key] === false) return { action: whenFalse };
  return invalid();
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "grade_explicit":
      return boolFact(params, "is_explicit", "return_pinned", "probe_member");
    case "grade_member":
      return boolFact(params, "is_member", "return_hard", "probe_prev");
    case "grade_prev":
      return boolFact(params, "used_tools", "return_hard", "probe_context");
    case "grade_context":
      return boolFact(params, "is_none", "probe_estimate", "probe_hard_limit");
    case "grade_estimate": {
      const error = probeError(params);
      return error ?? { action: "probe_hard_limit" };
    }
    case "grade_hard_limit":
      return boolFact(params, "over_hard", "return_hard", "probe_light_limit");
    case "grade_light_limit":
      return boolFact(params, "within_light", "probe_looks_light", "return_hard");
    case "grade_light_result":
      return boolFact(params, "is_light", "return_light", "return_hard");
    case "light_text":
      return boolFact(params, "is_empty", "return_false", "probe_len");
    case "light_len":
      return boolFact(params, "within_len", "probe_greeting", "probe_keyword");
    case "light_greeting":
      return boolFact(params, "has_greeting", "return_true", "probe_keyword");
    case "light_keyword":
      return boolFact(params, "has_keyword", "return_true", "return_false");
    default:
      return fail(
        "unknown_op",
        `unknown cost-routing op: ${String(params.op)}`,
      );
  }
}

export interface CostRoutingRequest {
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

export function dispatchCostRouting(
  request: CostRoutingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.cost_routing_space_id);
  switch (request.method) {
    case "cost_routing_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown cost-routing method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CostRoutingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCostRouting(request),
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
