// Android TWA / PWA readiness judgement core: manifest
// display and required-icon matching (512x512 any +
// maskable, first matching entry wins, purpose substring
// match with "any" default), host/assetlinks placeholder
// verdicts, next-step selection order and ready_to_build
// as a deterministic verdict. This core stores nothing and
// reads nothing -- Python keeps file reads, JSON parsing
// and user-facing texts as single truth, and passes
// presence/marker booleans plus icon sizes/purpose only.
// Host values, fingerprint values, package ids, file paths
// and keystore material never cross IPC; missing/step
// texts are refilled locally in Python from verdict kinds.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in src/twa/status.py):
// - The readiness rules are JARVIS's own judgement, moved
//   here verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: an absent
//   dir/manifest or a parse error short-circuits with
//   icons_ok false, the display complaint precedes icon
//   complaints, icons_ok ignores the display complaint,
//   purpose matching is a substring test (so "company"
//   satisfies "any"), a missing kit reports every flag
//   false, and ready_to_build ignores both the keystore
//   warning and unfilled assetlinks.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (the TWA
//   kit and PWA assets are global). Sidecar unavailable
//   fails closed in Python: the call raises and no
//   readiness verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class TwaStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TwaStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TwaStatusCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const REQUIRED_ICONS: ReadonlyArray<readonly [string, string]> = [
  ["512x512", "any"],
  ["512x512", "maskable"],
];

function inspectPwa(params: Obj): Record<string, unknown> {
  const state = typeof params.manifest_state === "string"
    ? params.manifest_state
    : "";
  if (state !== "ok") {
    const kind = state === "no_dir"
      ? "no_dir"
      : state === "no_manifest"
        ? "no_manifest"
        : "parse_error";
    return {
      ready: false,
      icons_ok: false,
      missing: [{ kind }],
    };
  }
  const missing: Record<string, unknown>[] = [];
  if (params.display !== "standalone") {
    missing.push({ kind: "display_not_standalone" });
  }
  const icons = Array.isArray(params.icons) ? params.icons : [];
  let iconsOk = true;
  for (const [sizes, purpose] of REQUIRED_ICONS) {
    const index = icons.findIndex((raw) => {
      const icon = asObj(raw);
      const purposeText = typeof icon.purpose === "string" && icon.purpose
        ? icon.purpose
        : "any";
      return icon.sizes === sizes && purposeText.includes(purpose);
    });
    if (index < 0) {
      iconsOk = false;
      missing.push({ kind: "icon_entry_missing", sizes, purpose });
      continue;
    }
    if (asObj(icons[index]).file_present !== true) {
      iconsOk = false;
      missing.push({ kind: "icon_file_missing", icon_index: index });
    }
  }
  return {
    ready: iconsOk && missing.length === 0,
    icons_ok: iconsOk,
    missing,
  };
}

function inspectKit(params: Obj): Record<string, unknown> {
  if (params.present !== true) {
    return {
      present: false,
      host_configured: false,
      assetlinks_filled: false,
      build_script_present: false,
      guide_present: false,
      keystore_present: false,
    };
  }
  const fingerprintCount = typeof params.fingerprint_count === "number"
    ? params.fingerprint_count
    : 0;
  const placeholderCount =
    typeof params.fingerprint_placeholder_count === "number"
      ? params.fingerprint_placeholder_count
      : 0;
  return {
    present: true,
    host_configured: params.host_nonempty === true &&
      params.host_has_example_marker !== true &&
      params.host_has_replace_marker !== true,
    assetlinks_filled: fingerprintCount > 0 && placeholderCount === 0,
    build_script_present: params.build_script_present === true,
    guide_present: params.guide_present === true,
    keystore_present: params.keystore_present === true,
  };
}

function summarize(params: Obj): Record<string, unknown> {
  const stepKinds: string[] = [];
  if (params.pwa_ready !== true) stepKinds.push("pwa_not_ready");
  if (params.kit_present !== true) stepKinds.push("kit_absent");
  if (params.kit_present === true && params.host_configured !== true) {
    stepKinds.push("host_unconfigured");
  }
  if (params.keystore_present === true) {
    stepKinds.push("keystore_warning");
  }
  if (params.kit_present === true && params.assetlinks_filled !== true) {
    stepKinds.push("assetlinks_unfilled");
  }
  if (stepKinds.length === 0) stepKinds.push("ready");
  return {
    ready_to_build: params.pwa_ready === true &&
      params.kit_present === true &&
      params.host_configured === true,
    step_kinds: stepKinds,
  };
}

export interface TwaStatusRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchTwaStatus(
  request: TwaStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.twa_status_space_id);
  switch (request.method) {
    case "inspect_pwa":
      return inspectPwa(params);
    case "inspect_kit":
      return inspectKit(params);
    case "summarize":
      return summarize(params);
    default:
      return fail(
        "unknown_method",
        `unknown TWA status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TwaStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTwaStatus(request),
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
