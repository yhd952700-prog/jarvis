// Upstream error classification judgement core:
// the machine-readable label for an upstream HTTP
// failure (an already-sanitised label wins first;
// context-length and quota keyword hits precede
// every status branch; then 402/407/3xx/5xx/400/
// 401/403/404/429, and finally the no-status or
// fake-200 keyword ladder with HTML first) as a
// deterministic plan. This core stores nothing
// and reads nothing -- Python keeps the token
// catalogue and the upstream error text and
// passes typed facts only: an existing-label
// presence boolean, one hit boolean per token
// group, and one comparison outcome (or captured
// error outcome) per status comparison. The
// upstream error text, the exception message and
// the existing label never cross IPC; Python
// refills the existing label locally, and a
// comparison error replays only when the chain
// reaches that comparison, exactly like the
// deleted Python chain short-circuited.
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
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/providers.py classify_upstream_error):
// the rules are JARVIS's own judgement, moved
// here verbatim so upstream error classification
// has ONE authority; the Python copy is deleted.
// Priority order is judgement, not data layout:
// context before quota before status, HTML
// before keywords inside the fake-200 ladder.
// Sidecar unavailable fails closed in Python: no
// classification verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: upstream error classification is
// owner-global (the gateway owns the owner gate)
// and travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class UpstreamErrorCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "UpstreamErrorCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new UpstreamErrorCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function judged(kind: string): Record<string, unknown> {
  return { source: "judged", kind };
}

function classifyPlan(params: Obj): Record<string, unknown> {
  if (params.existing_present === true) {
    return { source: "existing" };
  }
  const hits = asObj(params.hits);
  const comparisons = asObj(params.comparisons);
  // A comparison outcome is {value: boolean} or
  // {error: true}; the error replays only when
  // the chain reaches it.
  const cmp = (name: string): boolean | "error" => {
    const outcome = asObj(comparisons[name]);
    if (outcome.error === true) return "error";
    return outcome.value === true;
  };
  const step = (
    name: string,
    kind: string,
  ): Record<string, unknown> | null => {
    const outcome = cmp(name);
    if (outcome === "error") return { source: "error", fact: name };
    return outcome ? judged(kind) : null;
  };

  if (hits.context === true) return judged("context_length_exceeded");
  if (hits.quota === true) return judged("quota_exhausted");
  let verdict = step("eq_402", "quota_exhausted");
  if (verdict) return verdict;
  verdict = step("eq_407", "proxy_auth");
  if (verdict) return verdict;
  verdict = step("range_redirect", "redirect_blocked");
  if (verdict) return verdict;
  verdict = step("range_server", "server_error");
  if (verdict) return verdict;
  const eq400 = cmp("eq_400");
  if (eq400 === "error") return { source: "error", fact: "eq_400" };
  if (eq400) {
    return judged(
      hits.model_missing === true ? "model_not_found" : "bad_request",
    );
  }
  const inAuth = cmp("in_401_403");
  if (inAuth === "error") return { source: "error", fact: "in_401_403" };
  if (inAuth) {
    return judged(hits.revoked === true ? "key_revoked" : "invalid_key");
  }
  const eq404 = cmp("eq_404");
  if (eq404 === "error") return { source: "error", fact: "eq_404" };
  if (eq404) {
    return judged(
      hits.model_missing === true
        ? "model_not_found"
        : "endpoint_not_found",
    );
  }
  verdict = step("eq_429", "rate_limited");
  if (verdict) return verdict;
  const fake200 = cmp("in_none_200");
  if (fake200 === "error") return { source: "error", fact: "in_none_200" };
  if (fake200) {
    if (hits.html === true) return judged("redirect_blocked");
    if (hits.rate === true) return judged("rate_limited");
    if (hits.revoked === true) return judged("key_revoked");
    if (hits.invalid_key === true) return judged("invalid_key");
    if (hits.model_missing === true) return judged("model_not_found");
  }
  return judged("upstream_error");
}

export interface UpstreamErrorRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchUpstreamError(
  request: UpstreamErrorRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.upstream_error_space_id);
  switch (request.method) {
    case "classify":
      return classifyPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown upstream error method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UpstreamErrorRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUpstreamError(request),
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
