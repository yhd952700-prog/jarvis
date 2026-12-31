// Upgrade file manifest judgement core: the
// deterministic verdicts behind release-manifest
// file-list parsing and pre-apply verification --
// entry shape, path presence, safe-relpath outcome,
// sha256 hex shape, size validity, empty/duplicate
// manifest, missing / extra / size / hash problems
// in the deleted Python order with short-list (5)
// and problem (8) capping, and the checked-bytes
// summary. This core stores nothing and reads
// nothing -- Python keeps paths and sha values and
// passes typed facts only (entry shape, path state,
// equality tokens, sort ranks, sha regex probe, size
// type/value, conversion-error outcomes); original
// paths/sha never cross IPC, messages are refilled
// locally. Release-manifest parsing and upgrade
// pre-apply verification are a cold path (sources /
// manager callers).
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/upgrade/filemanifest.py normalize_entry /
// normalize_entries / verify_file_manifest): the
// rules are JARVIS's own judgement, moved here
// verbatim so file-manifest verification has ONE
// authority; the Python copy is deleted. Quirks
// preserved: bool size is invalid, sha is stripped
// and lowercased before the hex probe, duplicate
// detection runs after each entry validates, actual
// duplicate members overwrite earlier ones, size
// mismatch skips hashing that file, checked_bytes
// only counts hashed payloads, problems cap
// at 8 with an ellipsis marker, and conversion
// errors captured by the Python adapter replay in
// the old evaluation order. Narrowing registered:
// safe_relpath path safety stays in
// src/upgrade/archive.py (shared security surface,
// many callers) and manifest digest / zip reading
// stay Python data plane; only normalize + verify
// judgement moved. Sidecar unavailable fails
// closed in Python: no manifest verdict is
// fabricated and the upgrade is refused.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: upgrade file manifest judgement is
// owner-global at this seam and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class UpgradeFileManifestCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "UpgradeFileManifestCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new UpgradeFileManifestCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

function replay(step: string, index: number): Obj {
  return { outcome: "replay", step, index };
}

function err(kind: string, index: number): Obj {
  return { outcome: "error", kind, index };
}

// --- normalize ------------------------------------------------------

function normalizeOp(params: Obj): Obj {
  const single = params.single === true;
  if (!single) {
    if (params.list_error === true) return replay("list_truthy", -1);
    if (params.is_list !== true || params.is_empty === true) {
      return err("not_list", -1);
    }
  }
  const entries = asList(params.entries);
  const iterErrorAt = intOr(params.iter_error_at);
  const seen = new Set<number>();
  for (let i = 0; i < entries.length; i++) {
    const e = entries[i];
    const step = typeof e.error_step === "string" ? e.error_step : "";
    if (e.is_dict !== true) return err("not_dict", i);
    if (step === "path_get" || step === "path_strip") {
      return replay(step, i);
    }
    if (e.path_state === "missing") return err("missing_path", i);
    if (step === "path_strip2" || step === "safe_relpath") {
      return replay(step, i);
    }
    if (e.path_state === "unsafe") return err("unsafe_path", i);
    if (step === "sha") return replay(step, i);
    if (e.sha_hex !== true) return err("sha", i);
    if (step === "size_get") return replay(step, i);
    const sizeOk = e.size_kind === "int"
      && typeof e.size_value === "string"
      && (() => {
        try {
          return BigInt(e.size_value as string) >= 0n;
        } catch {
          return false;
        }
      })();
    if (!sizeOk) return err("size", i);
    if (!single) {
      const token = intOr(e.path_token);
      if (seen.has(token)) return err("duplicate", i);
      seen.add(token);
    }
  }
  if (!single && iterErrorAt >= 0 && iterErrorAt <= entries.length) {
    return replay("iter", iterErrorAt);
  }
  return { outcome: "ok" };
}

// --- verify ---------------------------------------------------------

interface TokenInfo {
  token: number;
  kind: string;
  rank: number;
  num: string;
}

function tokenInfo(e: Obj): TokenInfo {
  return {
    token: intOr(e.token),
    kind: typeof e.kind === "string" ? e.kind : "other",
    rank: intOr(e.rank, 0),
    num: typeof e.num === "string" ? e.num : "0",
  };
}

// Sort a subset of tokens the way Python sorted() would
// order the underlying paths, using rank/num facts.
// Returns null when Python sorted() would raise
// TypeError (mixed incomparable kinds, size >= 2).
function sortTokens(items: TokenInfo[]): TokenInfo[] | null {
  if (items.length < 2) return [...items];
  const kinds = new Set(items.map((t) => t.kind));
  if (kinds.size === 1 && items[0].kind === "str") {
    return [...items].sort((a, b) => a.rank - b.rank);
  }
  if (kinds.size === 1 && items[0].kind === "num") {
    return [...items].sort((a, b) => {
      const x = Number(a.num);
      const y = Number(b.num);
      return x < y ? -1 : x > y ? 1 : 0;
    });
  }
  return null;
}

function verifyExpectedOp(params: Obj): Obj {
  if (params.present_error === true) return replay("present", -1);
  if (params.present !== true) return err("missing_manifest", -1);
  const expected = asList(params.expected);
  const iterErrorAt = intOr(params.iter_error_at);
  const seen = new Set<number>();
  for (let i = 0; i < expected.length; i++) {
    const e = expected[i];
    if (typeof e.error_step === "string" && e.error_step) {
      return replay(e.error_step, i);
    }
    const token = intOr(e.token);
    if (seen.has(token)) return err("duplicate", i);
    seen.add(token);
  }
  if (iterErrorAt >= 0 && iterErrorAt <= expected.length) {
    return replay("iter", iterErrorAt);
  }
  return { outcome: "ok" };
}

interface VerifySets {
  missing: TokenInfo[];
  extra: TokenInfo[];
  common: TokenInfo[];
  wantedIndex: Map<number, number>;
  actualIndex: Map<number, number>;
  sortErrorSubset: string;
}

function verifySets(params: Obj): VerifySets {
  const expected = asList(params.expected);
  const actual = asList(params.actual);
  const wantedIndex = new Map<number, number>();
  const wantedInfo = new Map<number, TokenInfo>();
  expected.forEach((e, i) => {
    const info = tokenInfo(e);
    wantedIndex.set(info.token, i);
    wantedInfo.set(info.token, info);
  });
  const actualIndex = new Map<number, number>();
  const actualInfo = new Map<number, TokenInfo>();
  actual.forEach((e, i) => {
    const info = tokenInfo(e);
    actualIndex.set(info.token, i); // later duplicates overwrite
    actualInfo.set(info.token, info);
  });
  const missingRaw = [...wantedInfo.values()]
    .filter((t) => !actualIndex.has(t.token));
  const extraRaw = [...actualInfo.values()]
    .filter((t) => !wantedIndex.has(t.token));
  const commonRaw = [...wantedInfo.values()]
    .filter((t) => actualIndex.has(t.token));
  // Python order: sorted(missing), sorted(extra),
  // then sorted(common) in the loop.
  const missing = sortTokens(missingRaw);
  if (missing === null) {
    return { missing: [], extra: [], common: [], wantedIndex,
      actualIndex, sortErrorSubset: "missing" };
  }
  const extra = sortTokens(extraRaw);
  if (extra === null) {
    return { missing, extra: [], common: [], wantedIndex,
      actualIndex, sortErrorSubset: "extra" };
  }
  const common = sortTokens(commonRaw);
  if (common === null) {
    return { missing, extra, common: [], wantedIndex,
      actualIndex, sortErrorSubset: "common" };
  }
  return { missing, extra, common, wantedIndex, actualIndex,
    sortErrorSubset: "" };
}

function verifyPlanOp(params: Obj): Obj {
  const sets = verifySets(params);
  if (sets.sortErrorSubset) {
    return { outcome: "sort_error", subset: sets.sortErrorSubset };
  }
  const expected = asList(params.expected);
  const actual = asList(params.actual);
  const actions: Obj[] = [];
  const hashIndices: number[] = [];
  for (const info of sets.common) {
    const ei = sets.wantedIndex.get(info.token) as number;
    const ai = sets.actualIndex.get(info.token) as number;
    const e = expected[ei];
    const a = actual[ai];
    // Old order: int(info.file_size) evaluates before entry.size.
    if (typeof a.file_size_error === "string" && a.file_size_error) {
      actions.push({ kind: "replay", step: "file_size", index: ai });
      continue;
    }
    if (typeof e.size_error === "string" && e.size_error) {
      actions.push({ kind: "replay", step: "size", index: ei });
      continue;
    }
    if (typeof e.size_eq_error === "string" && e.size_eq_error) {
      actions.push({ kind: "replay", step: "size_eq", index: ei });
      continue;
    }
    if (e.size_equal !== true) {
      actions.push({ kind: "size_mismatch", expected: ei, actual: ai });
      continue;
    }
    actions.push({ kind: "hash", expected: ei, actual: ai });
    hashIndices.push(ai);
    if (typeof e.sha_error === "string" && e.sha_error) {
      actions.push({ kind: "replay", step: "sha", index: ei });
    }
  }
  return {
    outcome: "plan",
    missing: sets.missing.map((t) => sets.wantedIndex.get(t.token)),
    extra: sets.extra.map((t) => sets.actualIndex.get(t.token)),
    actions,
    hash_indices: hashIndices,
  };
}

function verifyFinalOp(params: Obj): Obj {
  const sets = verifySets(params);
  if (sets.sortErrorSubset) {
    return { outcome: "sort_error", subset: sets.sortErrorSubset };
  }
  const expected = asList(params.expected);
  const hashed = new Map<number, Obj>();
  for (const h of asList(params.hashed)) {
    hashed.set(intOr(h.index), h);
  }
  const problems: Obj[] = [];
  if (sets.missing.length) {
    problems.push({
      kind: "missing",
      count: sets.missing.length,
      shown: sets.missing.slice(0, 5)
        .map((t) => sets.wantedIndex.get(t.token)),
      more: sets.missing.length > 5,
    });
  }
  if (sets.extra.length) {
    problems.push({
      kind: "extra",
      count: sets.extra.length,
      shown: sets.extra.slice(0, 5)
        .map((t) => sets.actualIndex.get(t.token)),
      more: sets.extra.length > 5,
    });
  }
  let checked = 0n;
  for (const info of sets.common) {
    const ei = sets.wantedIndex.get(info.token) as number;
    const ai = sets.actualIndex.get(info.token) as number;
    const e = expected[ei];
    if (e.size_equal !== true) {
      problems.push({ kind: "size", expected: ei, actual: ai });
      continue;
    }
    const h = hashed.get(ai);
    if (h) {
      try {
        checked += BigInt(String(h.payload_len ?? "0"));
      } catch {
        // payload_len fact is adapter-measured; ignore bad fact
      }
      if (typeof h.sha_eq_error === "string" && h.sha_eq_error) {
        return replay("sha_eq", ei);
      }
      if (h.sha_equal !== true) {
        if (typeof h.sha_slice_error === "string" && h.sha_slice_error) {
          return replay("sha_slice", ei);
        }
        problems.push({ kind: "hash", expected: ei, actual: ai });
      }
    }
  }
  if (problems.length) {
    return {
      outcome: "problems",
      problems: problems.slice(0, 8),
      more: problems.length > 8,
    };
  }
  return {
    outcome: "ok",
    files: sets.wantedIndex.size,
    checked_bytes: checked.toString(),
  };
}

// --- dispatch -------------------------------------------------------

export interface UpgradeFileManifestRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchUpgradeFileManifest(
  request: UpgradeFileManifestRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.upgrade_file_manifest_space_id);
  switch (request.method) {
    case "normalize":
      return normalizeOp(params);
    case "verify_expected":
      return verifyExpectedOp(params);
    case "verify_plan":
      return verifyPlanOp(params);
    case "verify_final":
      return verifyFinalOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown upgrade file manifest method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UpgradeFileManifestRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUpgradeFileManifest(request),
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
