// Build-info judgement core: the deterministic
// verdicts behind src/build_info.py -- source
// priority file > environment > git > unknown,
// build-info.json field extraction accepted only
// when commit or build_time is present, environment
// values strip-or-None accepted only when commit or
// build_time survives, git HEAD branch parsing
// (gitdir: file form, ref: refs/heads/ prefix),
// git log output accepted only as exactly two
// parts with a 40-character hex commit, the
// cache/refresh gate, the version_mismatch verdict
// (stamped version present and different), and the
// build_info_line unknown fallbacks, in old
// short-circuit order. The former Python judgement
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python probes
// staged in the old order (environment reads and
// strips, file read/JSON parse, field gets, git
// path/head reads, git subprocess, output split,
// hex parse, cache and source truthiness, stamped
// version compare, line field gets), extracting
// typed facts only: truthiness / equality /
// exception-class booleans and probe error sources.
// Paths, version/commit/branch text, exception
// text/reprs and display strings never cross IPC
// and are refilled locally; file/environment/git
// subprocess execution stays Python probe work. A
// core outage fails closed: no verdict fabricated.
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
// Python probes stay Python; only their typed
// facts enter IPC. Quirks preserved: a file or
// environment source with neither commit nor
// build_time is rejected whole (branch/version
// alone never suffices), a stamped version equal
// to APP_VERSION or absent yields no mismatch, and
// the git source is rejected on any malformed log
// output rather than partially trusted.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: build-info calls carry no Space of their
// own and travel under the global_legacy envelope;
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BuildInfoCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BuildInfoCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BuildInfoCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "build_info error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>, name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `build_info ${name} is not boolean`);
  }
  return value;
}

// Probe-error phases: a swallowed class yields the
// legacy fallback action, anything else raises.
function judgeSwallowed(
  params: Record<string, unknown>, fallback: string,
): Verdict | null {
  const source = errorSource(params);
  if (!source) return null;
  return boolFact(params, "is_swallowed_error")
    ? { action: fallback }
    : raiseVerdict(source);
}

function judgeFileOverride(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy Path(override) if override else root/name.
  return boolFact(params, "override_truthy")
    ? { action: "use_override" }
    : { action: "use_default" };
}

function judgeFilePayload(
  params: Record<string, unknown>,
): Verdict {
  // Legacy except (OSError, ValueError): return None;
  // a non-dict payload is likewise rejected.
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  return boolFact(params, "payload_is_dict")
    ? { action: "fields" }
    : { action: "none" };
}

function judgePresenceCommit(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy not commit and not build_time, staged so
  // build_time is untouched when commit is present.
  return boolFact(params, "commit_truthy")
    ? { action: "accept" }
    : { action: "check_build_time" };
}

function judgePresenceBuildTime(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "build_time_truthy")
    ? { action: "accept" }
    : { action: "none" };
}

function judgeContinue(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  return source
    ? raiseVerdict(source)
    : { action: "continue" };
}

function judgeGitBranchFile(
  params: Record<string, unknown>,
): Verdict {
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  return boolFact(params, "is_file")
    ? { action: "git_file" }
    : { action: "git_dir" };
}

function judgeGitdirText(
  params: Record<string, unknown>,
): Verdict {
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  // Legacy if not text.startswith("gitdir:"): None.
  return boolFact(params, "startswith_gitdir")
    ? { action: "resolve_path" }
    : { action: "none" };
}

function judgeGitdirPath(
  params: Record<string, unknown>,
): Verdict {
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  // Legacy if not git_dir.is_absolute(): resolve.
  return boolFact(params, "is_absolute")
    ? { action: "use_as_is" }
    : { action: "resolve" };
}

function judgeGitHead(
  params: Record<string, unknown>,
): Verdict {
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  // Legacy head[len(prefix):] if startswith else None.
  return boolFact(params, "startswith_ref")
    ? { action: "branch" }
    : { action: "none" };
}

function judgeGitNoGit(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy NO_GIT strip == "1": return None at once.
  return boolFact(params, "no_git_equals")
    ? { action: "none" }
    : { action: "check_exists" };
}

function judgeGitExists(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "git_exists_truthy")
    ? { action: "run" }
    : { action: "none" };
}

function judgeGitRun(
  params: Record<string, unknown>,
): Verdict {
  // Legacy except (OSError, TimeoutExpired): None.
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  return { action: "check_returncode" };
}

function judgeGitReturncode(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy if proc.returncode != 0: None.
  return boolFact(params, "returncode_nonzero")
    ? { action: "none" }
    : { action: "parse" };
}

function judgeGitParts(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy len(parts) != 2 short-circuits the
  // commit-length access entirely.
  return boolFact(params, "parts_len_is_two")
    ? { action: "commit_len" }
    : { action: "none" };
}

function judgeGitCommitLen(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "commit_len_is_40")
    ? { action: "hex" }
    : { action: "none" };
}

function judgeGitHex(
  params: Record<string, unknown>,
): Verdict {
  // Legacy int(commit, 16) ValueError: None.
  const swallowed = judgeSwallowed(params, "none");
  if (swallowed) return swallowed;
  return { action: "accept" };
}

function judgeCache(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy cache is not None and not refresh.
  return boolFact(params, "cache_present")
      && !boolFact(params, "refresh_truthy")
    ? { action: "cached" }
    : { action: "compute" };
}

function judgeSelect(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy file or env or git or unknown, staged.
  return boolFact(params, "result_truthy")
    ? { action: "use" }
    : { action: "next" };
}

function judgeMismatchTruthy(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy stamped and stamped != APP_VERSION.
  return boolFact(params, "stamped_truthy")
    ? { action: "compare" }
    : { action: "none" };
}

function judgeMismatchCompare(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "stamped_ne_app")
    ? { action: "mismatch" }
    : { action: "none" };
}

function judgeLineField(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy value or "unknown" per line field.
  return boolFact(params, "value_truthy")
    ? { action: "use_value" }
    : { action: "use_unknown" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "build_info") {
    return fail(
      "unknown_method",
      `unknown build_info method: ${method}`);
  }
  switch (params.phase) {
    case "file_override":
      return judgeFileOverride(params);
    case "file_payload":
      return judgeFilePayload(params);
    case "file_fields_commit":
    case "env_main_commit":
      return judgePresenceCommit(params);
    case "file_fields_build_time":
    case "env_main_build_time":
      return judgePresenceBuildTime(params);
    case "gitdir_resolve":
      return judgeSwallowed(params, "none")
        ?? { action: "continue" };
    case "env_extra":
    case "git_final":
    case "line_version":
      return judgeContinue(params);
    case "git_branch_file":
      return judgeGitBranchFile(params);
    case "gitdir_text":
      return judgeGitdirText(params);
    case "gitdir_path":
      return judgeGitdirPath(params);
    case "git_head":
      return judgeGitHead(params);
    case "git_no_git":
      return judgeGitNoGit(params);
    case "git_exists":
      return judgeGitExists(params);
    case "git_run":
      return judgeGitRun(params);
    case "git_returncode":
      return judgeGitReturncode(params);
    case "git_parts":
      return judgeGitParts(params);
    case "git_commit_len":
      return judgeGitCommitLen(params);
    case "git_hex":
      return judgeGitHex(params);
    case "cache":
      return judgeCache(params);
    case "select_file":
    case "select_env":
    case "select_git":
      return judgeSelect(params);
    case "mismatch_truthy":
      return judgeMismatchTruthy(params);
    case "mismatch_compare":
      return judgeMismatchCompare(params);
    case "line_field":
      return judgeLineField(params);
    default:
      return fail(
        "unknown_phase",
        `unknown build_info phase: ${String(params.phase)}`);
  }
}

export interface BuildInfoRequest {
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

export function dispatchBuildInfo(
  request: BuildInfoRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.build_info_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BuildInfoRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBuildInfo(request),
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
