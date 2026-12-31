// Signal coalesce judgement core: the deterministic
// verdicts behind the gateway kind-only notification
// signals (signal_kind / coalesce_signals in
// src/gateway/events.py, production caller the
// GET /v1/signals/stream batch coalesce) -- prefix
// first-hit kind selection, first-segment fallback
// validity, and consecutive same kind+space merge
// vs append. The former Python judgement in
// src/gateway/events.py is deleted; this core is
// the ONE authority. It stores nothing and reads
// nothing -- Python probes in the old order (str/or,
// prefix startswith in table order stopping at the
// first hit, split/strip/all for the fallback head,
// kind then space equality) and extracts typed
// facts only (matched prefix index, booleans). The
// event type, head text, space id and seq never
// cross IPC; they stay Python data-plane values,
// refilled locally per this verdict. A core outage
// fails closed: no signal verdict is fabricated.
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
// Python probe execution stays Python; only typed
// facts enter IPC. Quirks preserved: the prefix
// table order decides overlapping prefixes (the
// approval-specific prefixes precede the generic
// push prefix), an unmatched type falls back to
// its first segment only when that segment is
// non-empty and all alnum/underscore/hyphen, else
// the generic events kind, and merging is strictly
// consecutive (a later same kind+space after a
// different signal appends anew). Unknown methods,
// phases and non-boolean facts are refused, never
// faked as a kind or a merge.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: signals span Spaces, so calls travel under
// the global_legacy envelope; a payload claiming a
// Space must claim the envelope Space. The event's
// own space id never crosses IPC.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SignalCoalesceCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SignalCoalesceCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SignalCoalesceCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

// Kind per probed prefix index, in the Python probe
// order: approval. / workflow.approval. /
// push.approval. / task. / chat. / message. /
// skill. / memory. / reminder. / push. /
// notification. / employee. / bot. / space. /
// company. / model. / preferences. / settings.
const PREFIX_KINDS: readonly string[] = [
  "approvals", "approvals", "approvals", "tasks",
  "chat", "chat", "skills", "memory", "reminders",
  "notifications", "notifications", "roster",
  "roster", "spaces", "spaces", "models",
  "preferences", "preferences",
];

function badFacts(fact: string): never {
  return fail(
    "bad_facts",
    `signal coalesce fact ${fact} is not valid`);
}

function judgeKind(params: Record<string, unknown>): Verdict {
  if (params.phase === "prefix") {
    const index = params.matched_index;
    if (typeof index !== "number" || !Number.isInteger(index)
        || index < -1 || index >= PREFIX_KINDS.length) {
      return badFacts("matched_index");
    }
    if (index >= 0) {
      return { outcome: "mapped", kind: PREFIX_KINDS[index] };
    }
    return { outcome: "probe_head" };
  }
  if (params.phase === "head") {
    if (typeof params.head_present !== "boolean") {
      return badFacts("head_present");
    }
    if (typeof params.head_valid !== "boolean") {
      return badFacts("head_valid");
    }
    if (params.head_present && params.head_valid) {
      return { outcome: "head" };
    }
    return { outcome: "generic", kind: "events" };
  }
  return fail(
    "unknown_phase",
    `unknown signal coalesce kind phase: ${String(params.phase)}`);
}

function judgeMerge(params: Record<string, unknown>): Verdict {
  if (params.phase === "kind") {
    if (typeof params.has_prev !== "boolean") {
      return badFacts("has_prev");
    }
    if (typeof params.kind_eq !== "boolean") {
      return badFacts("kind_eq");
    }
    if (params.has_prev && params.kind_eq) {
      return { outcome: "probe_space" };
    }
    return { outcome: "append" };
  }
  if (params.phase === "space") {
    if (typeof params.space_eq !== "boolean") {
      return badFacts("space_eq");
    }
    return { outcome: params.space_eq ? "merge" : "append" };
  }
  return fail(
    "unknown_phase",
    `unknown signal coalesce merge phase: ${String(params.phase)}`);
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "kind") return judgeKind(params);
  if (method === "merge") return judgeMerge(params);
  return fail(
    "unknown_method",
    `unknown signal coalesce method: ${method}`);
}

export interface SignalCoalesceRequest {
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

export function dispatchSignalCoalesce(
  request: SignalCoalesceRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.signal_coalesce_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SignalCoalesceRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSignalCoalesce(request),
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
