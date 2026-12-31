// Tray-icons judgement core: the deterministic
// verdicts behind src/desktop/tray_icons.py --
// candidate-directory priority (env override
// over packaged assets/tray over data-dir
// desktop/tray-icons), per-directory name order
// (<state>.ico over tray-<state>.ico), the
// placeholder fallback when no asset wins (or
// the winning asset is falsy), and placeholder
// write-only-when-absent. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes (environ
// lookup/strip, Path construction/expanduser/
// resolve/joins, is_file, dir-create and
// write_state_icon, in the old order) as the
// data plane, passing typed facts only:
// override presence, candidate existence and
// placeholder existence booleans. Paths, state
// text, environment values and exception text
// never cross IPC and are refilled locally. A
// core outage fails closed and no tray-icons
// verdict is fabricated (the tray caller falls
// back to a stock icon). Cold path only: tray
// icon resolution.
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
// tray-icons contract, moved here verbatim.
// Quirks preserved: a whitespace-only override
// is absent; packaged assets beat the data
// directory (stale data-dir icons must not
// shadow the shipped mascot); directory-major
// candidate order (both names in one directory
// before the next directory); a falsy winning
// asset still falls through to the placeholder
// in resolve; an existing placeholder is never
// rewritten. Narrowing registered: evil
// environ/strip/bool/Path/join/is_file/dir-create/
// format hooks and the write_state_icon probe
// keep their Python probes locally in the old
// order (probe sequencing short-circuits
// exactly where the old code did); only typed
// facts cross, and this core selects the
// verdict, index and error stage for the
// extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: tray-icons judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TrayIconsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TrayIconsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TrayIconsCoreError(reason, message, params);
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

function candidateDirsVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return {
    action: "ok",
    include_override: isTrue(facts.override_present),
  };
}

function firstHit(facts: Facts): number {
  const hits = Array.isArray(facts.hits) ? facts.hits : [];
  for (let index = 0; index < hits.length; index += 1) {
    if (hits[index] === true) return index;
  }
  return -1;
}

function assetVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  const index = firstHit(facts);
  return index >= 0 ? { action: "asset", index } : { action: "none" };
}

function resolveVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  const index = firstHit(facts);
  if (index >= 0 && isTrue(facts.asset_truthy)) {
    return { action: "asset", index };
  }
  return { action: "placeholder" };
}

function placeholderVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  return isTrue(facts.exists) ? { action: "keep" } : { action: "write" };
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "candidate_dirs":
      return candidateDirsVerdict(params);
    case "asset":
      return assetVerdict(params);
    case "resolve":
      return resolveVerdict(params);
    case "placeholder":
      return placeholderVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown tray icons op: ${String(params.op)}`,
      );
  }
}

export interface TrayIconsRequest {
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

export function dispatchTrayIcons(
  request: TrayIconsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.tray_icons_space_id);
  switch (request.method) {
    case "tray_icons_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown tray icons method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TrayIconsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTrayIcons(request),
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
