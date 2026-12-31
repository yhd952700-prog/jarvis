// No-window-flags judgement core: the deterministic
// verdicts behind src/desktop/_platform.py --
// no_window_flags returns the probed
// subprocess.CREATE_NO_WINDOW value (or the 0
// default when the attribute is missing) only
// when os.name equals "nt"; on any other
// platform it returns 0 and subprocess is never
// probed; the flag value is returned as-is and
// probe exceptions propagate unchanged. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (os.name attribute, equality with "nt",
// truthiness, then the CREATE_NO_WINDOW getattr
// probe only on the nt branch, in the old order)
// as the data plane, passing typed facts only:
// the is_nt boolean, outcome enums and probe
// error stages. The flag value and exception
// text never cross IPC and are refilled locally.
// A core outage fails closed and no
// no-window-flags verdict is fabricated.
// Cold path only: desktop subprocess launches
// (about / shortcut / firewall / service).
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
// no-window-flags contract, moved here verbatim.
// Quirks preserved: the platform comparison is
// os.name == "nt" exactly (not sys.platform);
// a missing CREATE_NO_WINDOW reads as the 0
// getattr default (AttributeError suppressed by
// the probe), while any other probe exception
// or BaseException propagates; the flag value
// is returned as-is, never coerced to int; on
// non-nt platforms subprocess is not probed.
// Narrowing registered: evil os.name / equality
// / truthiness / descriptor hooks keep their
// Python probes locally in the old order (probe
// sequencing short-circuits exactly where the
// old code did, with one IPC verdict between
// the platform probe and the flag probe so the
// flag is only probed on the nt branch); only
// typed facts cross, and this core selects the
// verdict and error stage for the extracted
// facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: no-window-flags judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class NoWindowFlagsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "NoWindowFlagsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new NoWindowFlagsCoreError(reason, message, params);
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

function platformVerdict(facts: Facts): Verdict {
  if (facts.outcome === "error") {
    const stage = errorStage(facts);
    if (stage) return { action: "raise_probe", stage };
  } else if (isTrue(facts.is_nt)) {
    return { action: "probe_flag" };
  } else if (facts.is_nt === false) {
    return { action: "return_zero" };
  }
  return fail(
    "invalid_facts",
    "no-window flags facts carry no verdict",
  );
}

function flagVerdict(facts: Facts): Verdict {
  if (facts.outcome === "flag") {
    return { action: "return_flag" };
  }
  if (facts.outcome === "error") {
    const stage = errorStage(facts);
    if (stage) return { action: "raise_probe", stage };
  }
  return fail(
    "invalid_facts",
    "no-window flags facts carry no verdict",
  );
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "platform":
      return platformVerdict(params);
    case "flag":
      return flagVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown no-window flags op: ${String(params.op)}`,
      );
  }
}

export interface NoWindowFlagsRequest {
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

export function dispatchNoWindowFlags(
  request: NoWindowFlagsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.no_window_flags_space_id);
  switch (request.method) {
    case "no_window_flags_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown no-window flags method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as NoWindowFlagsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchNoWindowFlags(request),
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
