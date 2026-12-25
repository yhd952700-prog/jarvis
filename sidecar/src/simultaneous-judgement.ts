// Simultaneous interpretation judgement core: the
// deterministic verdicts behind
// src/ai/simultaneous.py -- the translate-engine
// and target-language init gates (old order), the
// partial display-only verdict, the commit gates
// (empty sentence, segment-bound order), the
// empty-translation gate with the spoken verdict,
// the dual-subtitle row inclusion and the stats
// counts/mode. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order, extracting
// typed facts only: presence booleans,
// stripped-text lengths, the segment-bound
// comparison outcome and committed/spoken counts.
// Source, translation, target language and tier
// text never cross IPC and are refilled locally;
// translate/speak callables and the committed
// ledger stay Python executor work. A core outage
// fails closed: no verdict is fabricated.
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
// Python strip/comparison probes stay Python; only
// their typed facts enter IPC. Narrowing
// registered: bounded plain records with integer
// lengths/counts and boolean presence/comparison
// facts. Quirks preserved: init refuses a missing
// translate engine before an empty target, a
// partial never commits, end == start is a legal
// segment (only end < start refuses), an
// unorderable bound pair keeps the old TypeError
// (executor refill), and spoken is true only when
// a speak callable was injected.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: interpretation carries no Space
// (the module binds no account/Space), so calls
// travel under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SimultaneousCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SimultaneousCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SimultaneousCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Fact = Record<string, unknown>;

function asObj(value: unknown): Fact {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Fact)
    : {};
}

function boolFact(fact: Fact, key: string): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `simultaneous fact ${key} is not boolean`);
  }
  return value;
}

function intFact(fact: Fact, key: string): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `simultaneous fact ${key} is not an integer`);
  }
  return value;
}

function judgeInit(params: Fact): Verdict {
  if (!boolFact(params, "translate_present")) {
    return { action: "raise_no_translate" };
  }
  if (intFact(params, "target_len") === 0) {
    return { action: "raise_target" };
  }
  return { action: "ok" };
}

function judgePartial(_params: Fact): Verdict {
  return { action: "display", committed: false };
}

function judgeCommitGate(params: Fact): Verdict {
  if (intFact(params, "src_len") === 0) {
    return { action: "raise_empty_sentence" };
  }
  // bound_state: 0 ordered (end >= start, incl. NaN
  // unordered in Python), 1 end < start, 2 the pair
  // is unorderable (old TypeError refill).
  const bound = intFact(params, "bound_state");
  if (bound === 1) return { action: "raise_bounds" };
  if (bound === 2) return { action: "raise_bound_type" };
  if (bound !== 0) {
    return fail("bad_facts", "simultaneous bound_state out of range");
  }
  return { action: "translate" };
}

function judgeTranslated(params: Fact): Verdict {
  if (intFact(params, "translated_len") === 0) {
    return { action: "raise_empty_translation" };
  }
  return {
    action: "commit",
    spoken: boolFact(params, "speak_present"),
  };
}

function judgeSubtitles(params: Fact): Verdict {
  const count = intFact(params, "committed_count");
  if (count < 0) {
    return fail(
      "bad_facts", "simultaneous committed_count is negative");
  }
  const indices: number[] = [];
  for (let index = 0; index < count; index += 1) {
    indices.push(index);
  }
  return { action: "ok", indices };
}

function judgeStats(params: Fact): Verdict {
  const sentences = intFact(params, "committed_count");
  const spoken = intFact(params, "spoken_count");
  if (sentences < 0 || spoken < 0 || spoken > sentences) {
    return fail("bad_facts", "simultaneous stats counts inconsistent");
  }
  return {
    action: "ok",
    sentences,
    spoken,
    mode: "sentence-level",
  };
}

function judge(method: string, params: Fact): Verdict {
  if (method !== "simultaneous") {
    return fail(
      "unknown_method",
      `unknown simultaneous method: ${method}`);
  }
  switch (params.phase) {
    case "init": return judgeInit(params);
    case "partial": return judgePartial(params);
    case "commit_gate": return judgeCommitGate(params);
    case "translated": return judgeTranslated(params);
    case "subtitles": return judgeSubtitles(params);
    case "stats": return judgeStats(params);
    default:
      return fail(
        "unknown_phase",
        `unknown simultaneous phase: ${String(params.phase)}`);
  }
}

export interface SimultaneousRequest {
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

export function dispatchSimultaneous(
  request: SimultaneousRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.simultaneous_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SimultaneousRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSimultaneous(request),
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
