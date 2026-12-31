// Avatar-id judgement core: the deterministic
// verdicts behind src/avatar_state_adapters.py --
// validate_avatar_id returns "" for None, raises
// ValueError for a non-str, strips, returns the
// cleaned value for "" / "custom" /
// jarvis-family-01..14, rejects
// jarvis-family-00 as the Jarvis master itself
// and everything else with the cleaned value in
// the message; is_valid_avatar_id swallows only
// ValueError and propagates every other probe
// exception. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// keeps the probes (is-None, isinstance str,
// strip, equality with "" / "custom" /
// "jarvis-family-00", the jarvis-family
// two-digit regex match, then whitelist
// membership, each only on the branch the old
// short-circuit reached) as the data plane,
// passing typed facts only: outcome enums,
// equality/truthiness booleans and probe error
// stages. The avatar_id value, the cleaned
// value and exception text never cross IPC and
// are refilled locally. A core outage fails
// closed and no avatar-id verdict is
// fabricated. Cold path only: avatar asset URL
// lookup in the avatar-state API. This is a
// different contract from registry.fields
// (workbench store avatar_id with the
// allow_chief gate and str() coercion); the
// two are not merged.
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
// avatar-id contract, moved here verbatim.
// Quirks preserved: None reads as unbound "",
// a non-str (bool/int included) is rejected
// rather than coerced, strip runs before every
// comparison, "" and "custom" return the
// cleaned value as-is, jarvis-family-00 is
// rejected with its own message before the
// regex, the regex is ^jarvis-family-(\d{2})$
// and membership in jarvis-family-01..14 is
// still required (00/15..99 match the regex
// shape but are not members), the rejection
// message embeds the cleaned value, and
// is_valid_avatar_id swallows only ValueError.
// Narrowing registered: evil isinstance /
// strip / equality / truthiness / regex-match /
// membership hooks keep their Python probes
// locally in the old order (probe sequencing
// short-circuits exactly where the old code
// did, with one IPC verdict between stages so
// later probes only run on the branch the old
// code reached); only typed facts cross, and
// this core selects the verdict and error
// stage for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: avatar-id judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AvatarIdCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AvatarIdCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AvatarIdCoreError(reason, message, params);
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
  return fail("invalid_facts", "avatar-id facts carry no verdict");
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

function inputVerdict(facts: Facts): Verdict {
  const error = probeError(facts);
  if (error) return error;
  if (facts.is_none === true) return { action: "return_empty" };
  if (facts.is_none === false && facts.is_str === true) {
    return { action: "probe_strip" };
  }
  if (facts.is_none === false && facts.is_str === false) {
    return { action: "raise_not_string" };
  }
  return invalid();
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "input":
      return inputVerdict(params);
    case "empty":
      return boolFact(params, "is_empty", "return_clean", "probe_custom");
    case "custom":
      return boolFact(params, "is_custom", "return_clean", "probe_master");
    case "master":
      return boolFact(params, "is_master", "raise_master", "probe_match");
    case "match":
      return boolFact(params, "has_match", "probe_member", "raise_invalid");
    case "member":
      return boolFact(params, "is_member", "return_clean", "raise_invalid");
    default:
      return fail(
        "unknown_op",
        `unknown avatar-id op: ${String(params.op)}`,
      );
  }
}

export interface AvatarIdRequest {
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

export function dispatchAvatarId(
  request: AvatarIdRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.avatar_id_space_id);
  switch (request.method) {
    case "avatar_id_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown avatar-id method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AvatarIdRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAvatarId(request),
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
