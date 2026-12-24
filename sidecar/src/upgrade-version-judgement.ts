// Upgrade-version judgement core: the
// deterministic verdicts behind
// src/upgrade/versioning.py -- invalid-version
// refusal selection, the version-source
// priority (src/version.py over
// pyproject.toml over JARVIS_RELEASE.json
// over installed metadata) with per-source
// validation and no fall-through on an
// invalid declared version, the per-source
// shape gates, and the is-newer comparison
// selection. The former Python judgement is
// deleted; this core is the ONE authority.
// It stores nothing and reads nothing --
// Python keeps the probes (Path joins,
// is_file, read_text, the APP_VERSION regex
// extraction, tomllib/json parsing,
// packaging Version parsing/comparison and
// importlib metadata lookup, in the old
// order) as the data plane, passing typed
// facts only: existence, shape and
// parse-success/error-kind booleans. Version
// strings, file contents, paths and
// exception text never cross IPC and are
// refilled locally. A core outage fails
// closed and no upgrade-version verdict is
// fabricated. Cold path only: upgrade
// checking.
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
// upgrade-version contract, moved here
// verbatim. Quirks preserved: a declared
// but invalid version refuses instead of
// falling through to the next source; a
// missing/unreadable/misshapen source is
// skipped; pyproject.toml is only read
// when the file exists, while the release
// marker reader checks existence itself;
// installed metadata is the last resort and
// its absence refuses; is-newer parses the
// candidate before the current version.
// Narrowing registered: evil str/strip/
// bool/get hooks, the regex extraction and
// the packaging/tomllib/json/metadata
// probes keep their Python probes locally
// in the old order (probe sequencing
// short-circuits exactly where the old
// code did); only typed facts cross, and
// this core selects the verdict, source
// and error for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: upgrade-version judgement
// carries no Space, so it travels under
// the global_legacy envelope; a payload
// claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class UpgradeVersionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "UpgradeVersionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new UpgradeVersionCoreError(reason, message, params);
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

function parseVerdict(facts: Facts): Verdict {
  if (isTrue(facts.probe_error)) return { action: "raise_probe" };
  if (isTrue(facts.invalid)) return { action: "error_invalid" };
  return { action: "ok" };
}

function readSrcVerdict(facts: Facts): Verdict {
  if (isTrue(facts.probe_error)) return { action: "raise_probe" };
  if (!isTrue(facts.is_file)) return { action: "none" };
  if (isTrue(facts.read_caught)) return { action: "none" };
  if (!isTrue(facts.match)) return { action: "none" };
  return isTrue(facts.value_truthy)
    ? { action: "value" }
    : { action: "none" };
}

function readPyprojectVerdict(facts: Facts): Verdict {
  if (isTrue(facts.probe_error)) return { action: "raise_probe" };
  if (isTrue(facts.caught)) return { action: "none" };
  if (!isTrue(facts.project_is_dict)) return { action: "none" };
  if (!isTrue(facts.value_is_str)) return { action: "none" };
  return isTrue(facts.strip_truthy)
    ? { action: "value" }
    : { action: "none" };
}

function readReleaseVerdict(facts: Facts): Verdict {
  if (isTrue(facts.probe_error)) return { action: "raise_probe" };
  if (!isTrue(facts.is_file)) return { action: "none" };
  if (isTrue(facts.caught)) return { action: "none" };
  if (!isTrue(facts.data_is_dict)) return { action: "none" };
  if (!isTrue(facts.value_is_str)) return { action: "none" };
  return isTrue(facts.strip_truthy)
    ? { action: "value" }
    : { action: "none" };
}

function isNewerVerdict(params: Facts): Verdict {
  const candidate = parseVerdict(asObj(params.candidate));
  if (candidate.action !== "ok") {
    return { ...candidate, stage: "candidate" };
  }
  const current = parseVerdict(asObj(params.current));
  if (current.action !== "ok") {
    return { ...current, stage: "current" };
  }
  if (isTrue(params.comparison_probe_error)) {
    return { action: "raise_probe", stage: "comparison" };
  }
  return { action: "ok" };
}

function checkedSource(
  params: Facts,
  stage: string,
  source: string,
): Verdict {
  const parse = parseVerdict(asObj(params.parse));
  if (parse.action !== "ok") return { ...parse, stage };
  return { action: "source", stage, source };
}

function readCurrentVerdict(params: Facts): Verdict {
  if (isTrue(params.root_probe_error)) {
    return { action: "raise_probe", stage: "root" };
  }
  const src = readSrcVerdict(asObj(params.src));
  if (src.action === "raise_probe") {
    return { ...src, stage: "src" };
  }
  if (src.action === "value") {
    return checkedSource(params, "src", "src/version.py");
  }
  const pyprojectFile = asObj(params.pyproject_file);
  if (isTrue(pyprojectFile.probe_error)) {
    return { action: "raise_probe", stage: "pyproject_file" };
  }
  if (isTrue(pyprojectFile.is_file)) {
    const pyproject = readPyprojectVerdict(
      asObj(params.pyproject),
    );
    if (pyproject.action === "raise_probe") {
      return { ...pyproject, stage: "pyproject" };
    }
    if (pyproject.action === "value") {
      return checkedSource(params, "pyproject", "pyproject.toml");
    }
  }
  const release = readReleaseVerdict(asObj(params.release));
  if (release.action === "raise_probe") {
    return { ...release, stage: "release" };
  }
  if (release.action === "value") {
    return checkedSource(
      params,
      "release",
      "JARVIS_RELEASE.json",
    );
  }
  const metadata = asObj(params.metadata);
  if (isTrue(metadata.probe_error)) {
    return { action: "raise_probe", stage: "metadata" };
  }
  if (isTrue(metadata.missing)) {
    return { action: "error_metadata", stage: "metadata" };
  }
  return checkedSource(params, "metadata", "installed-metadata");
}

function gate(params: Facts): Verdict {
  switch (params.op) {
    case "parse":
      return parseVerdict(params);
    case "read_src":
      return readSrcVerdict(params);
    case "read_pyproject":
      return readPyprojectVerdict(params);
    case "read_release":
      return readReleaseVerdict(params);
    case "is_newer":
      return isNewerVerdict(params);
    case "read_current":
      return readCurrentVerdict(params);
    default:
      return fail(
        "unknown_op",
        `unknown upgrade version op: ${String(params.op)}`,
      );
  }
}

export interface UpgradeVersionRequest {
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

export function dispatchUpgradeVersion(
  request: UpgradeVersionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.upgrade_version_space_id);
  switch (request.method) {
    case "upgrade_version_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown upgrade version method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UpgradeVersionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUpgradeVersion(request),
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
