// Window-icon judgement core: the deterministic
// verdicts behind src/desktop/window_icon.py --
// ICO root order (explicit root over app_root
// over cwd, None roots skipped) with the
// per-root fallback chain (assets/jarvis.ico
// over packaged mascot ICOs), PNG candidate
// search, splash data-URI missing/OSError
// empty verdict, and apply-window-icon
// iconbitmap success short-circuit with
// Exception fallback to PNG iconphoto and
// failure False. The former Python judgement
// is deleted; this core is the ONE authority.
// It stores nothing and reads nothing --
// Python keeps the probes (app_root/cwd, Path
// construction/joins, is_file, read_bytes/
// base64, iconbitmap, PhotoImage/iconphoto,
// in the old order) as the data plane, passing
// typed facts only: candidate hit, presence
// and outcome booleans/enums. Paths, icon
// bytes, base64 text and exception text never
// cross IPC and are refilled locally. A core
// outage fails closed and no window-icon
// verdict is fabricated. Cold path only:
// desktop window icon resolution.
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
// window-icon contract, moved here verbatim.
// Quirks preserved: app_root and cwd are
// probed up front even when an explicit root
// would hit; root-major candidate order (the
// whole fallback chain under one root before
// the next root); a data-URI OSError warns
// and empties while other errors propagate;
// iconbitmap Exception falls through to the
// PNG while BaseException propagates; PNG
// failure warns and returns False. Narrowing
// registered: evil app_root/cwd/Path/join/
// is_file/bool/read_bytes/base64/str/
// iconbitmap/PhotoImage/iconphoto/setattr
// hooks keep their Python probes locally in
// the old order (probe sequencing
// short-circuits exactly where the old code
// did); only typed facts cross, and this core
// selects the verdict, index and error stage
// for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: window-icon judgement carries
// no Space, so it travels under the
// global_legacy envelope; a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class WindowIconCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "WindowIconCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new WindowIconCoreError(reason, message, params);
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

function firstHit(facts: Facts): number {
  const hits = Array.isArray(facts.hits) ? facts.hits : [];
  for (let index = 0; index < hits.length; index += 1) {
    if (hits[index] === true) return index;
  }
  return -1;
}

function pathVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  const index = firstHit(facts);
  return index >= 0 ? { action: "path", index } : { action: "none" };
}

function dataUriVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  if (!isTrue(facts.present)) return { action: "empty" };
  return facts.outcome === "oserror"
    ? { action: "warn_empty" }
    : { action: "uri" };
}

function applyVerdict(facts: Facts): Verdict {
  const stage = errorStage(facts);
  if (stage) return { action: "raise_probe", stage };
  if (isTrue(facts.icon_present) && facts.icon_outcome === "ok") {
    return { action: "true" };
  }
  if (isTrue(facts.png_present) && facts.png_outcome === "ok") {
    return { action: "true" };
  }
  if (isTrue(facts.png_present) && facts.png_outcome === "exception") {
    return { action: "warn_false" };
  }
  return { action: "false" };
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "icon":
    case "png":
      return pathVerdict(params);
    case "data_uri":
      return dataUriVerdict(params);
    case "apply":
      return applyVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown window icon op: ${String(params.op)}`,
      );
  }
}

export interface WindowIconRequest {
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

export function dispatchWindowIcon(
  request: WindowIconRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.window_icon_space_id);
  switch (request.method) {
    case "window_icon_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown window icon method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as WindowIconRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchWindowIcon(request),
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
