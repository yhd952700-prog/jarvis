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
// Hermes expansion (2026-12-26, slice A): the
// FailoverReason taxonomy + recovery hints from
// Hermes Agent agent/error_classifier.py (MIT,
// Nous Research, commit f475d8c5) adapted into
// this ONE TS authority -- no second Python
// classifier. Applicable reasons are judged here
// from typed hit facts; provider-specific reasons
// (incomplete_response, thinking_signature,
// long_context_tier, oauth_long_context_beta_
// forbidden, llama_cpp_grammar_pattern,
// invalid_encrypted_content,
// multimodal_tool_content_unsupported) are
// registered not-applicable to JARVIS routes and
// deliberately not judged, not silently dropped
// from the record. Old kinds stay compatible;
// reason + hints are verdict extensions for the
// recovery-action slice. See sidecar/NOTICE.md.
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

type Hints = {
  retryable: boolean;
  should_compress: boolean;
  should_rotate_credential: boolean;
  should_fallback: boolean;
};

const H = (
  retryable: boolean,
  should_compress = false,
  should_rotate_credential = false,
  should_fallback = false,
): Hints => ({
  retryable,
  should_compress,
  should_rotate_credential,
  should_fallback,
});

function judged(
  kind: string,
  reason: string,
  hints: Hints,
): Record<string, unknown> {
  return { source: "judged", kind, reason, hints };
}

function classifyPlan(params: Obj): Record<string, unknown> {
  if (params.existing_present === true) {
    return { source: "existing" };
  }
  const hits = asObj(params.hits);
  const comparisons = asObj(params.comparisons);
  const cmp = (name: string): boolean | "error" => {
    const outcome = asObj(comparisons[name]);
    if (outcome.error === true) return "error";
    return outcome.value === true;
  };
  const step = (
    name: string,
    kind: string,
    reason: string,
    hints: Hints,
  ): Record<string, unknown> | null => {
    const outcome = cmp(name);
    if (outcome === "error") return { source: "error", fact: name };
    return outcome ? judged(kind, reason, hints) : null;
  };
  const hit = (name: string): boolean => hits[name] === true;

  // Deterministic TLS failure: fail fast, never rotate/retry.
  if (hit("ssl_cert")) {
    return judged("ssl_cert_verification", "ssl_cert_verification", H(false));
  }
  if (hit("context")) {
    return judged("context_length_exceeded", "context_overflow", H(true, true));
  }
  // Billing vs rate-limit disambiguation (Hermes): a soft quota
  // wording with a transient reset signal is throttling, not
  // exhaustion; hard billing tokens never downgrade.
  if (hit("quota")) {
    if (hit("usage_transient") && !hit("billing_hard")) {
      return judged("rate_limited", "rate_limit", H(true));
    }
    return judged("quota_exhausted", "billing", H(false, false, true, true));
  }
  // Policy refusals precede status: resending unchanged, rotating
  // the key, or reading them as quota/auth are all wrong.
  if (hit("content_policy")) {
    return judged("content_policy_blocked", "content_policy_blocked", H(false));
  }
  if (hit("guardrail")) {
    return judged("guardrail_blocked", "guardrail_blocked", H(false));
  }
  if (hit("data_policy")) {
    return judged("data_policy_denied", "data_policy_denied", H(false, false, false, true));
  }
  if (hit("provider_policy")) {
    return judged("provider_policy_blocked", "provider_policy_blocked", H(false, false, false, true));
  }
  let verdict = step("eq_402", "quota_exhausted", "billing", H(false, false, true, true));
  if (verdict) return verdict;
  verdict = step("eq_407", "proxy_auth", "auth", H(false, false, false, true));
  if (verdict) return verdict;
  verdict = step("eq_413", "payload_too_large", "payload_too_large", H(true, true));
  if (verdict) return verdict;
  verdict = step("range_redirect", "redirect_blocked", "upstream_blocked", H(false, false, false, true));
  if (verdict) return verdict;
  const server = cmp("range_server");
  if (server === "error") return { source: "error", fact: "range_server" };
  if (server) {
    // 503/529 overloaded: back off on the same key, never rotate.
    if (hit("overloaded")) {
      return judged("server_error", "overloaded", H(true, false, false, true));
    }
    return judged("server_error", "server_error", H(true, false, false, true));
  }
  const eq400 = cmp("eq_400");
  if (eq400 === "error") return { source: "error", fact: "eq_400" };
  if (eq400) {
    if (hit("image_corrupt")) return judged("image_corrupt", "image_corrupt", H(false));
    if (hit("image_too_large")) return judged("image_too_large", "image_too_large", H(true, true));
    if (hit("payload_too_large")) return judged("payload_too_large", "payload_too_large", H(true, true));
    if (hit("role_alternation")) return judged("format_error", "role_alternation", H(false));
    if (hit("reasoning_config")) return judged("format_error", "reasoning_configuration", H(false));
    if (hit("reasoning_mandatory")) return judged("format_error", "reasoning_mandatory", H(false));
    if (hit("model_missing")) return judged("model_not_found", "model_not_found", H(false, false, false, true));
    return judged("bad_request", "format_error", H(false));
  }
  const inAuth = cmp("in_401_403");
  if (inAuth === "error") return { source: "error", fact: "in_401_403" };
  if (inAuth) {
    // WAF/region 403: the key is healthy -- never rotate it away.
    if (hit("region_blocked")) return judged("region_blocked", "region_blocked", H(false, false, false, true));
    if (hit("upstream_blocked")) return judged("upstream_blocked", "upstream_blocked", H(false, false, false, true));
    if (hit("model_entitlement")) return judged("model_entitlement", "model_entitlement", H(false, false, true, true));
    if (hit("revoked")) return judged("key_revoked", "auth_permanent", H(false, false, true, true));
    return judged("invalid_key", "auth", H(false, false, true, true));
  }
  const eq404 = cmp("eq_404");
  if (eq404 === "error") return { source: "error", fact: "eq_404" };
  if (eq404) {
    if (hit("model_entitlement")) return judged("model_entitlement", "model_entitlement", H(false, false, true, true));
    if (hit("model_missing")) return judged("model_not_found", "model_not_found", H(false, false, false, true));
    return judged("endpoint_not_found", "model_not_found", H(false, false, false, true));
  }
  const eq429 = cmp("eq_429");
  if (eq429 === "error") return { source: "error", fact: "eq_429" };
  if (eq429) {
    if (hit("overloaded")) return judged("rate_limited", "overloaded", H(true));
    if (hit("upstream_rate")) return judged("rate_limited", "upstream_rate_limit", H(true, false, false, true));
    return judged("rate_limited", "rate_limit", H(true));
  }
  const fake200 = cmp("in_none_200");
  if (fake200 === "error") return { source: "error", fact: "in_none_200" };
  if (fake200) {
    if (hit("html")) return judged("redirect_blocked", "upstream_blocked", H(false, false, false, true));
    if (hit("image_corrupt")) return judged("image_corrupt", "image_corrupt", H(false));
    if (hit("image_too_large")) return judged("image_too_large", "image_too_large", H(true, true));
    if (hit("payload_too_large")) return judged("payload_too_large", "payload_too_large", H(true, true));
    if (hit("region_blocked")) return judged("region_blocked", "region_blocked", H(false, false, false, true));
    if (hit("upstream_blocked")) return judged("upstream_blocked", "upstream_blocked", H(false, false, false, true));
    if (hit("overloaded")) return judged("server_error", "overloaded", H(true, false, false, true));
    if (hit("upstream_rate")) return judged("rate_limited", "upstream_rate_limit", H(true, false, false, true));
    if (hit("rate")) return judged("rate_limited", "rate_limit", H(true));
    if (hit("revoked")) return judged("key_revoked", "auth_permanent", H(false, false, true, true));
    if (hit("invalid_key")) return judged("invalid_key", "auth", H(false, false, true, true));
    if (hit("model_entitlement")) return judged("model_entitlement", "model_entitlement", H(false, false, true, true));
    if (hit("model_missing")) return judged("model_not_found", "model_not_found", H(false, false, false, true));
    if (hit("timeout")) return judged("timeout", "timeout", H(true, false, false, true));
  }
  return judged("upstream_error", "unknown", H(true, false, false, true));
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
