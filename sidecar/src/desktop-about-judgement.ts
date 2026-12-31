// Desktop about-page judgement core: the
// deterministic verdicts behind the local about
// surface (collect_about / APP_NAME in
// src/desktop/about.py, read by the desktop CLI,
// diagnostics bundle and gateway diagnostic
// bundle) -- package version source selection
// (installed metadata vs pyproject fallback),
// git-fields cache gate and stdout parse
// selection, build-info acceptance, the
// build-time five-level fallback chain, stamped
// build identity acceptance and gate, and the
// final build_time / commit / backend_version /
// data+log directory picks. The former Python
// judgement in src/desktop/about.py is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python probes only
// (importlib.metadata, pathlib, subprocess git,
// json, stat mtime, platform/sys values) and
// extracts typed facts. Paths, versions, commit
// ids, build stamps and error message text never
// cross IPC; the Python adapter refills the exact
// old values locally per this verdict. A core
// outage fails closed: no verdict is fabricated.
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
// Python probe execution stays Python (pathlib,
// importlib.metadata, subprocess, json -- mature
// stdlib, no second parser here); only typed
// facts enter IPC. Quirks preserved: a stamped
// build-info identity (commit / build_time /
// build_time_utc, any truthy) wins over the
// fallback chain and reports source
// build_info_file even when only build_time_utc
// is present; the chain head build_info source
// requires a non-empty string build_time_utc;
// missing values stay None with source unknown,
// never fabricated; the git cache gate is
// strictly younger than the TTL. Unknown methods
// and malformed facts are refused, never faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: the about page is not bound to a Space,
// so calls travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DesktopAboutCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DesktopAboutCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DesktopAboutCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts", `desktop about fact ${fact} is not valid`);
}

// A staged probe fact: boolean when the old code
// reached that probe, null when it short-circuited
// before it. Anything else is malformed.
function stagedBool(
  params: Record<string, unknown>,
  name: string,
): boolean | null {
  const value = params[name];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function reqBool(
  params: Record<string, unknown>,
  name: string,
): boolean {
  const value = stagedBool(params, name);
  if (value === null) return badFacts(name);
  return value;
}

function judgePackageVersion(
  params: Record<string, unknown>,
): Verdict {
  const metadataFound = reqBool(params, "metadata_found");
  const isFile = stagedBool(params, "pyproject_is_file");
  const matchFound = stagedBool(params, "match_found");
  if (metadataFound) {
    if (isFile !== null || matchFound !== null) {
      return badFacts("pyproject_is_file");
    }
    return { source: "metadata" };
  }
  if (isFile === null) return badFacts("pyproject_is_file");
  if (!isFile) {
    if (matchFound !== null) return badFacts("match_found");
    return { source: "none" };
  }
  if (matchFound === null) return badFacts("match_found");
  return { source: matchFound ? "pyproject" : "none" };
}

function judgeGitCache(
  params: Record<string, unknown>,
): Verdict {
  const cached = reqBool(params, "cached");
  const ageLtTtl = stagedBool(params, "age_lt_ttl");
  if (!cached) {
    if (ageLtTtl !== null) return badFacts("age_lt_ttl");
    return { action: "probe" };
  }
  if (ageLtTtl === null) return badFacts("age_lt_ttl");
  return { action: ageLtTtl ? "hit" : "probe" };
}

function judgeGitParse(
  params: Record<string, unknown>,
): Verdict {
  const gitExists = reqBool(params, "git_exists");
  const outcome = params.run_outcome;
  if (outcome !== "not_run" && outcome !== "error"
      && outcome !== "ok") {
    return badFacts("run_outcome");
  }
  const valueTruthy = stagedBool(params, "value_truthy");
  const part0Truthy = stagedBool(params, "part0_truthy");
  const part1Present = stagedBool(params, "part1_present");
  const part1Truthy = stagedBool(params, "part1_truthy");
  const none = { commit_pick: "none", commit_time_pick: "none" };
  if (!gitExists) {
    if (outcome !== "not_run" || valueTruthy !== null
        || part0Truthy !== null || part1Present !== null
        || part1Truthy !== null) {
      return badFacts("run_outcome");
    }
    return none;
  }
  if (outcome === "not_run") return badFacts("run_outcome");
  if (outcome === "error") {
    if (valueTruthy !== null || part0Truthy !== null
        || part1Present !== null || part1Truthy !== null) {
      return badFacts("value_truthy");
    }
    return none;
  }
  if (valueTruthy === null) return badFacts("value_truthy");
  if (!valueTruthy) {
    if (part0Truthy !== null || part1Present !== null
        || part1Truthy !== null) {
      return badFacts("part0_truthy");
    }
    return none;
  }
  if (part0Truthy === null) return badFacts("part0_truthy");
  if (part1Present === null) return badFacts("part1_present");
  if (!part1Present && part1Truthy !== null) {
    return badFacts("part1_truthy");
  }
  if (part1Present && part1Truthy === null) {
    return badFacts("part1_truthy");
  }
  return {
    commit_pick: part0Truthy ? "part0" : "none",
    commit_time_pick:
      part1Present && part1Truthy ? "part1" : "none",
  };
}

function judgeBuildTime(
  params: Record<string, unknown>,
): Verdict {
  // Staged chain facts in old probe order; a stage
  // that wins ends the chain, so every later fact
  // must be null.
  const stages: Array<[string, string]> = [
    ["build_info", "build_info"],
    ["ui2_workbench", "ui2"],
    ["console_dist", "console"],
    ["git_commit", "git"],
    ["pyproject_mtime", "pyproject"],
  ];
  const facts: Record<string, boolean | null> = {};
  for (const name of [
    "build_info_is_dict", "build_info_value_is_str",
    "build_info_value_truthy", "ui2_is_file",
    "ui2_mtime_truthy", "console_is_file",
    "console_mtime_truthy", "git_commit_time_truthy",
    "pyproject_mtime_truthy",
  ]) {
    facts[name] = stagedBool(params, name);
  }
  const laterNull = (names: string[]): void => {
    for (const name of names) {
      if (facts[name] !== null) badFacts(name);
    }
  };
  const chainNames = [
    "ui2_is_file", "ui2_mtime_truthy", "console_is_file",
    "console_mtime_truthy", "git_commit_time_truthy",
    "pyproject_mtime_truthy",
  ];
  if (facts.build_info_is_dict === null) {
    return badFacts("build_info_is_dict");
  }
  if (!facts.build_info_is_dict) {
    // _build_info returned {}; .get yields None, so
    // the value probes still ran and read falsy.
    if (facts.build_info_value_is_str !== false
        || facts.build_info_value_truthy !== null) {
      return badFacts("build_info_value_is_str");
    }
  } else {
    if (facts.build_info_value_is_str === null) {
      return badFacts("build_info_value_is_str");
    }
    if (!facts.build_info_value_is_str) {
      if (facts.build_info_value_truthy !== null) {
        return badFacts("build_info_value_truthy");
      }
    } else {
      if (facts.build_info_value_truthy === null) {
        return badFacts("build_info_value_truthy");
      }
      if (facts.build_info_value_truthy) {
        laterNull(chainNames);
        return { source: stages[0][0] };
      }
    }
  }
  const fileStage = (
    source: string,
    isFileName: string,
    mtimeName: string,
    later: string[],
  ): Verdict | null => {
    if (facts[isFileName] === null) badFacts(isFileName);
    if (!facts[isFileName]) {
      if (facts[mtimeName] !== null) badFacts(mtimeName);
      return null;
    }
    if (facts[mtimeName] === null) badFacts(mtimeName);
    if (!facts[mtimeName]) return null;
    laterNull(later);
    return { source };
  };
  const ui2 = fileStage(
    "ui2_workbench", "ui2_is_file", "ui2_mtime_truthy",
    chainNames.slice(2));
  if (ui2) return ui2;
  const consoleStage = fileStage(
    "console_dist", "console_is_file",
    "console_mtime_truthy", chainNames.slice(4));
  if (consoleStage) return consoleStage;
  if (facts.git_commit_time_truthy === null) {
    return badFacts("git_commit_time_truthy");
  }
  if (facts.git_commit_time_truthy) {
    laterNull(["pyproject_mtime_truthy"]);
    return { source: "git_commit" };
  }
  if (facts.pyproject_mtime_truthy === null) {
    return badFacts("pyproject_mtime_truthy");
  }
  return {
    source: facts.pyproject_mtime_truthy
      ? "pyproject_mtime" : "unknown",
  };
}

function judgeCollectStamped(
  params: Record<string, unknown>,
): Verdict {
  const rootIsNone = reqBool(params, "root_is_none");
  const outcome = params.payload_outcome;
  if (outcome !== "not_read" && outcome !== "error"
      && outcome !== "value") {
    return badFacts("payload_outcome");
  }
  const isDict = stagedBool(params, "payload_is_dict");
  const identity = [
    stagedBool(params, "commit_truthy"),
    stagedBool(params, "build_time_truthy"),
    stagedBool(params, "build_time_utc_truthy"),
  ];
  if (rootIsNone) {
    if (outcome !== "not_read" || isDict !== null
        || identity.some((v) => v !== null)) {
      return badFacts("payload_outcome");
    }
    return { stamped_source: "runtime" };
  }
  if (outcome === "not_read") return badFacts("payload_outcome");
  if (outcome === "error") {
    if (isDict !== null || identity.some((v) => v !== null)) {
      return badFacts("payload_is_dict");
    }
    return { stamped_source: "empty" };
  }
  if (isDict === null) return badFacts("payload_is_dict");
  if (!isDict) {
    if (identity.some((v) => v !== null)) {
      return badFacts("commit_truthy");
    }
    return { stamped_source: "empty" };
  }
  // Identity probes short-circuit in old order:
  // commit, then build_time, then build_time_utc,
  // stopping at the first truthy.
  let seenTruthy = false;
  for (const value of identity) {
    if (seenTruthy) {
      if (value !== null) return badFacts("identity");
    } else {
      if (value === null) return badFacts("identity");
      if (value) seenTruthy = true;
    }
  }
  return {
    stamped_source: seenTruthy ? "payload" : "empty",
  };
}

function judgeCollectIdentity(
  params: Record<string, unknown>,
): Verdict {
  const identity = [
    reqBool(params, "commit_truthy"),
    stagedBool(params, "build_time_truthy"),
    stagedBool(params, "build_time_utc_truthy"),
  ];
  let seenTruthy = false;
  for (const value of identity) {
    if (seenTruthy) {
      if (value !== null) return badFacts("identity");
    } else {
      if (value === null) return badFacts("identity");
      if (value) seenTruthy = true;
    }
  }
  return { identity: seenTruthy };
}

function judgeCollectFinal(
  params: Record<string, unknown>,
): Verdict {
  const identity = reqBool(params, "identity");
  const stampedBuildTimeTruthy = stagedBool(
    params, "stamped_build_time_truthy");
  const backendTruthy = reqBool(
    params, "backend_version_truthy");
  const rootIsNone = reqBool(params, "root_is_none");
  if (!identity && stampedBuildTimeTruthy !== null) {
    return badFacts("stamped_build_time_truthy");
  }
  if (identity && stampedBuildTimeTruthy === null) {
    return badFacts("stamped_build_time_truthy");
  }
  return {
    build_time_pick: !identity
      ? "chain"
      : stampedBuildTimeTruthy
        ? "stamped_build_time"
        : "stamped_build_time_utc",
    build_source_pick: identity ? "build_info_file" : "chain",
    commit_pick: identity ? "stamped" : "git",
    backend_pick: backendTruthy ? "stamped" : "version",
    dirs_pick: rootIsNone ? "global" : "base",
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "package_version") {
    return judgePackageVersion(params);
  }
  if (method === "git_cache") return judgeGitCache(params);
  if (method === "git_parse") return judgeGitParse(params);
  if (method === "build_time") return judgeBuildTime(params);
  if (method === "collect_stamped") {
    return judgeCollectStamped(params);
  }
  if (method === "collect_identity") {
    return judgeCollectIdentity(params);
  }
  if (method === "collect_final") {
    return judgeCollectFinal(params);
  }
  return fail(
    "unknown_method", `unknown desktop about method: ${method}`);
}

export interface DesktopAboutRequest {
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

export function dispatchDesktopAbout(
  request: DesktopAboutRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.about_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DesktopAboutRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchDesktopAbout(request),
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
