// Skill frontmatter judgement core: the
// deterministic verdicts behind
// src/common/skill_frontmatter.py -- the
// first-line boundary decision (exactly three
// dashes, then spaces/tabs only), the
// split-failure mapping, the load-error
// classification, the none/empty/error/ok
// status and error-text selection, and the
// body-source selection. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the python-frontmatter
// / PyYAML hardened parsing (SafeLoader without
// YAML 1.1 bool resolution, anchor-alias
// rejection) as the mature-library data plane,
// passing typed facts only (first-line
// character-class runs, probe error-kind codes,
// data-shape booleans); skill text, YAML data,
// body and error text never cross, they are
// refilled locally from the verdicts returned
// here. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order. A core outage fails closed
// and no frontmatter verdict is fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own skill
// frontmatter contract, moved here verbatim.
// Quirks preserved: only a first line of exactly
// three dashes plus optional spaces/tabs opens a
// block (four dashes, a leading blank line, or a
// "..." ending never count; BOMs are stripped by
// the adapter probe before the first line is
// read, trailing carriage returns likewise); a
// split ValueError (including an unpack arity
// ValueError) maps to none with the original
// text as body, any other split failure
// propagates; a load ValueError surfaces its own
// message, a YAML error surfaces the fixed
// not-valid-YAML text, any other load failure
// propagates; a None document is empty, a
// non-mapping document is the fixed mapping
// error; key stringification runs only on the ok
// path and its failure propagates. Narrowing
// registered: non-standard operands (evil
// lstrip/split/rstrip/strip probes, str
// subclasses) keep their Python probes locally
// in the old order and this core selects the
// error source / verdict for the extracted
// facts; probe side-effect interleaving for such
// operands may differ because facts are probed
// before the verdict call; the first-line runs
// fact is runs_capped after four runs (a passing
// line has at most two runs, so capping can
// never turn a pass into a fail or the reverse);
// the module-global _FIRST_LINE monkeypatch
// surface is gone with the judgement it held,
// while _HANDLER stays the Python data-plane
// probe surface.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (skill frontmatter
// syntax is owner-global; Space binding lives in
// the gateway/import layer and no Space data
// crosses); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillFrontmatterCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillFrontmatterCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillFrontmatterCoreError(reason, message, params);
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

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function boundaryOp(params: Record<string, unknown>): Verdict {
  if (params.is_str !== true) return { action: "not_text" };
  if (params.error_source) return raiseSource(params.error_source);
  // Runs of first-line character classes:
  // 1 = dash, 2 = space/tab, 0 = other. A passing
  // line is exactly [dash x3] or [dash x3][blank+]
  // and nothing else; a runs_capped run list has
  // more than four runs and can never pass.
  if (params.runs_capped === true) return { action: "none" };
  const runs = asArr(params.runs).map((run) => {
    const pair = asArr(run);
    return [Number(pair[0]), Number(pair[1])] as [number, number];
  });
  if (runs.length === 1 && runs[0][0] === 1 && runs[0][1] === 3) {
    return { action: "proceed" };
  }
  if (
    runs.length === 2 &&
    runs[0][0] === 1 &&
    runs[0][1] === 3 &&
    runs[1][0] === 2 &&
    runs[1][1] >= 1
  ) {
    return { action: "proceed" };
  }
  return { action: "none" };
}

function classifyOp(params: Record<string, unknown>): Verdict {
  const splitKind = Number(params.split_error_kind ?? 0);
  if (splitKind === 1) return { action: "none" };
  if (splitKind !== 0) return raiseSource("split_probe");
  if (params.strip_error) return raiseSource(params.strip_error);
  const loadKind = Number(params.load_error_kind ?? 0);
  if (loadKind === 1) {
    return { action: "error", error_source: "load_value_error" };
  }
  if (loadKind === 2) {
    return { action: "error", error_source: "yaml_error" };
  }
  if (loadKind !== 0) return raiseSource("load_probe");
  if (params.data_is_none === true) return { action: "empty" };
  if (params.data_is_dict !== true) {
    return { action: "error", error_source: "not_mapping" };
  }
  if (params.convert_error) return raiseSource(params.convert_error);
  return { action: "ok" };
}

export interface SkillFrontmatterRequest {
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

export function dispatchSkillFrontmatter(
  request: SkillFrontmatterRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_frontmatter_space_id);
  switch (request.method) {
    case "skill_frontmatter_judgement":
      switch (params.phase) {
        case "boundary":
          return boundaryOp(params);
        case "classify":
          return classifyOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown skill frontmatter phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown skill frontmatter method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillFrontmatterRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchSkillFrontmatter(request) }),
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
