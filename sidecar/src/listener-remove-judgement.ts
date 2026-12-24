// Listener-remove judgement core: the deterministic
// verdicts behind src/common/listeners.py --
// remove_listener returns True when the callback
// was present and removed, False when the remove
// probe raises ValueError (including subclasses,
// the not-found case), and any other exception
// or BaseException propagates unchanged. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (_listeners attribute, remove attribute, and
// the remove call itself including equality
// probes inside list.remove, in the old order)
// as the data plane, passing typed facts only:
// outcome enums, the ValueError classification
// boolean and probe error stages. The callback,
// list contents and exception text never cross
// IPC and are refilled locally. A core outage
// fails closed and no listener-remove verdict
// is fabricated (the remove probe may already
// have run; the caller sees the outage instead
// of a fabricated True/False).
// Cold path only: listener unregistration.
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
// listener-remove contract, moved here verbatim.
// Quirks preserved: only ValueError (including
// subclasses) reads as not-found False; every
// other exception and BaseException propagates;
// the old except-ValueError covered the whole
// probe, so a ValueError raised by the
// _listeners/remove attribute probes also reads
// False, while a missing attribute
// (AttributeError) propagates; duplicate
// callbacks remove only the first occurrence
// (list.remove probe semantics, kept Python).
// Narrowing registered: evil _listeners/remove
// attributes and evil equality hooks keep their
// Python probes locally in the old order
// (probe sequencing short-circuits exactly
// where the old code did); only typed facts
// cross, and this core selects the verdict
// and error stage for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: listener-remove judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ListenerRemoveCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ListenerRemoveCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ListenerRemoveCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function isTrue(value: unknown): boolean {
  return value === true;
}

function errorStage(facts: Facts): string | null {
  return typeof facts.error_stage === "string" && facts.error_stage
    ? facts.error_stage
    : null;
}

function removeVerdict(facts: Facts): Verdict {
  if (facts.outcome === "removed") {
    return { action: "return_true" };
  }
  if (facts.outcome === "error" && isTrue(facts.error_is_value_error)) {
    return { action: "return_false" };
  }
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return fail(
    "invalid_facts",
    "listener remove facts carry no verdict",
  );
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "remove":
      return removeVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown listener remove op: ${String(params.op)}`,
      );
  }
}

export interface ListenerRemoveRequest {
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

export function dispatchListenerRemove(
  request: ListenerRemoveRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.listener_remove_space_id);
  switch (request.method) {
    case "listener_remove_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown listener remove method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ListenerRemoveRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchListenerRemove(request),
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
