// Evidence chain core: the deep-research evidence judgement
// (source trust-tier classification by host/provider, claim
// guard: no valid evidence never supported, numeric value
// must appear verbatim in a valid excerpt, same-topic
// differing values conflict side by side, run status and
// counts), as deterministic verdicts. This core stores
// nothing and reads nothing -- Python keeps claim text,
// excerpts, values, topics, URLs and ids as single truth
// and passes typed facts only: hostname (no path, query or
// credential), provider name, per-source valid/stance/
// excerpt-contains-value booleans, identity-encoded topic
// and value codes with value sort ranks. Claim text,
// excerpt text, raw values and credentials never cross IPC.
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
// from the deleted Python judgement in
// src/ai/evidence_chain.py classify_tier / evaluate_claims
// and the record_run status branch):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python
//   copies are deleted. Quirks preserved: scholarly
//   provider/host wins first; .gov/.edu/.int/.gov.cn/
//   .edu.cn/.ac.uk and wikipedia.org share one branch
//   where only exact wikipedia.org downgrades to
//   secondary (subdomains fall through to secondary too),
//   so www.gov.uk is
//   secondary; community hosts and *.github.io next; any
//   other host secondary; no host unknown. Valid evidence
//   excludes contradicts stance; the value guard runs
//   before conflict grouping, so a downgraded claim never
//   joins a conflict; conflict groups keep topic
//   first-appearance order and values sort by normalized
//   value (adapter rank); run status precedence is
//   conflict, then all-supported, then none-supported
//   (including zero claims), else unverified.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the caller's Space when one is bound, else the
//   global_legacy bucket, which grants nothing. Sidecar
//   unavailable fails closed in Python: the call raises,
//   no evidence verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class EvidenceChainCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "EvidenceChainCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new EvidenceChainCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asStr(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function asNum(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

const SCHOLARLY_HOSTS = new Set([
  "doi.org", "api.crossref.org", "openalex.org",
  "api.openalex.org", "arxiv.org", "export.arxiv.org",
]);
const COMMUNITY_HOSTS = new Set([
  "github.com", "news.ycombinator.com",
  "reddit.com", "stackoverflow.com",
]);
const PRIMARY_SUFFIXES = [
  ".gov", ".edu", ".int", ".gov.cn", ".edu.cn", ".ac.uk",
];

function classifyTier(host: string, provider: string): string {
  if (
    provider === "openalex" || provider === "crossref" ||
    provider === "arxiv" || SCHOLARLY_HOSTS.has(host) ||
    host.endsWith(".doi.org")
  ) {
    return "authoritative";
  }
  if (
    PRIMARY_SUFFIXES.some((suffix) => host.endsWith(suffix)) ||
    host === "wikipedia.org"
  ) {
    return host.endsWith("wikipedia.org") ? "secondary" : "primary";
  }
  if (COMMUNITY_HOSTS.has(host) || host.endsWith(".github.io")) {
    return "community";
  }
  if (host) return "secondary";
  return "unknown";
}

const CLAIM_STATUSES = ["supported", "conflict", "not_found", "unverified"];

function judge(params: Obj): Record<string, unknown> {
  const tiers = asArr(params.sources).map((raw) => {
    const source = asObj(raw);
    return classifyTier(asStr(source.host), asStr(source.provider));
  });

  const claims = asArr(params.claims).map((raw) => asObj(raw));
  const statuses: string[] = [];
  const guardKinds: string[] = [];
  const validIndices: number[][] = [];
  // topic_code -> value_code -> {rank, claim indices},
  // insertion-ordered like the deleted Python dicts.
  const conflicts = new Map<
    number,
    Map<number, { rank: number; indices: number[] }>
  >();

  claims.forEach((claim, idx) => {
    const sources = asArr(claim.sources).map((raw) => asObj(raw));
    const valid: number[] = [];
    sources.forEach((source, sourceIdx) => {
      if (source.valid === true && asStr(source.stance) !== "contradicts") {
        valid.push(sourceIdx);
      }
    });
    validIndices.push(valid);
    const hasValue = claim.has_value === true;
    if (valid.length === 0) {
      statuses.push("not_found");
      guardKinds.push("no_valid_evidence");
      return;
    }
    if (
      hasValue &&
      !valid.some((sourceIdx) =>
        sources[sourceIdx].excerpt_contains_value === true)
    ) {
      statuses.push("not_found");
      guardKinds.push("value_not_in_excerpt");
      return;
    }
    statuses.push("supported");
    guardKinds.push("");
    if (hasValue) {
      const topicCode = asNum(claim.topic_code);
      const valueCode = asNum(claim.value_code);
      let byValue = conflicts.get(topicCode);
      if (!byValue) {
        byValue = new Map();
        conflicts.set(topicCode, byValue);
      }
      let entry = byValue.get(valueCode);
      if (!entry) {
        entry = { rank: asNum(claim.value_rank), indices: [] };
        byValue.set(valueCode, entry);
      }
      entry.indices.push(idx);
    }
  });

  const groups: Record<string, unknown>[] = [];
  for (const [topicCode, byValue] of conflicts) {
    if (byValue.size < 2) continue;
    const values = [...byValue.entries()]
      .sort((a, b) => a[1].rank - b[1].rank || a[0] - b[0])
      .map(([valueCode, entry]) => {
        for (const idx of entry.indices) statuses[idx] = "conflict";
        return { value_code: valueCode, claim_indices: entry.indices };
      });
    groups.push({ topic_code: topicCode, values });
  }

  const counts: Record<string, number> = {};
  for (const status of CLAIM_STATUSES) {
    counts[status] = statuses.filter((s) => s === status).length;
  }
  let runStatus: string;
  let runReason: string;
  if (groups.length > 0) {
    runStatus = "conflict";
    runReason = "多源数值冲突，已并排标记，未擅自裁决";
  } else if (claims.length > 0 && counts.supported === claims.length) {
    runStatus = "supported";
    runReason = "";
  } else if (claims.length === 0 || counts.supported === 0) {
    runStatus = "not_found";
    runReason = "查不到可验证证据（insufficient），不编造结论";
  } else {
    runStatus = "unverified";
    runReason = "部分结论证据不足，见各条 guard_note";
  }

  return {
    tiers,
    claims: statuses.map((status, idx) => ({
      status,
      guard_kind: guardKinds[idx],
      valid_source_indices: validIndices[idx],
    })),
    conflicts: groups,
    counts,
    run_status: runStatus,
    run_reason: runReason,
  };
}

export interface EvidenceChainRequest {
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

export function dispatchEvidenceChain(
  request: EvidenceChainRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.evidence_chain_space_id);
  switch (request.method) {
    case "judge":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown evidence chain method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EvidenceChainRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEvidenceChain(request),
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
