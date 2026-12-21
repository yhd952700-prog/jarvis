// Model discovery core: the model-list discovery
// judgement (request-target path selection per provider
// -- ollama /api/tags, anthropic /v1 suffix rule, google
// /v1beta suffix rule, OpenAI-compatible /v1 suffix
// rule; auth header-name selection; timeout clamp;
// failure reason/detail selection including the
// rejected-target class-B special detail; HTTP status
// classification; response shape and item parsing --
// google supportedGenerationMethods filter and models/
// prefix strip, ollama name|model, generic id; dedup
// preserving order; empty-list verdict ollama
// local_model_missing vs unsupported) as deterministic
// verdicts. This core stores nothing and reads
// nothing -- Python keeps the base URL, the API key,
// the HTTP request, the target safety check, the
// provider-id normalisation core, the upstream-error
// classifier and the failure message texts as single
// truth and passes typed facts only: provider enum,
// base suffix match booleans, key presence, status
// code, classifier kind enum, item shape/presence/
// match booleans and dedup group indices. Base URLs,
// model names, keys and response text never cross IPC;
// verdicts return paths / reason codes / kept indices
// and Python renders names and messages locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/model_discovery.py): the rules are JARVIS's
// own judgement, moved here verbatim so model
// discovery has ONE authority; the Python copy is
// deleted. Quirks preserved: an empty base falls back
// to the provider default and an unknown default still
// yields a non-empty path (the old url-empty refusal
// was unreachable and stays a verdict, not a guess);
// ollama/generic items are kept on raw truthiness even
// when the stripped name is empty, then dedup drops
// empty names; google items are kept on the stripped
// name and a non-empty methods list without
// generateContent drops the item while a missing or
// empty methods list keeps it; models/ prefix strip
// can empty a google name, which dedup then drops;
// status 402/429/5xx and 401/403 take the classifier
// kind verbatim, 404/405/501 are unsupported, other
// non-200 is upstream_error; an empty unique list is
// local_model_missing only for ollama. Sidecar
// unavailable fails closed in Python: no request is
// sent and the manual-entry failure is returned, never
// a fabricated model list.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: this module has no Space binding, so calls
// travel under the global_legacy bucket; the signed
// envelope Space must match the params Space (enforced
// in server.ts), and a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ModelDiscoveryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ModelDiscoveryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ModelDiscoveryCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function textOf(value: unknown): string {
  return typeof value === "string" ? value : "";
}

// Failure reasons with a registered user message in
// Python FAILURE_MESSAGES; any other reason renders
// the upstream_error message (deleted Python _failure).
const KNOWN_REASONS = new Set([
  "invalid_key", "key_revoked", "quota_exhausted",
  "local_model_missing", "rate_limited", "unreachable",
  "timeout", "unsupported", "redirect", "rejected_target",
  "upstream_error",
]);

function detailCode(reason: string, explicit: boolean): string {
  if (explicit) return "explicit";
  return KNOWN_REASONS.has(reason) ? "message" : "upstream";
}

function numericValue(raw: unknown): number | null {
  const fact = asObj(raw);
  if (fact.kind === "number" && typeof fact.value === "number") {
    return fact.value;
  }
  if (fact.kind === "special") {
    if (fact.special === "nan") return NaN;
    if (fact.special === "inf" || fact.special === "overflow_inf") {
      return Infinity;
    }
    if (fact.special === "overflow_-inf") return -Infinity;
    if (fact.special === "-inf") return -Infinity;
    return null;
  }
  if (fact.kind === "bool") return fact.value === true ? 1 : 0;
  return null;
}

function encodeNumeric(value: number): Record<string, unknown> {
  if (Number.isNaN(value)) return { kind: "special", special: "nan" };
  if (value === Infinity) return { kind: "special", special: "inf" };
  if (value === -Infinity) return { kind: "special", special: "-inf" };
  return { kind: "number", value };
}

function planVerdict(params: Obj): Record<string, unknown> {
  const provider = textOf(params.provider);
  const baseGiven = params.base_given === true;
  const endsV1 = baseGiven
    ? params.given_ends_v1 === true
    : params.default_ends_v1 === true;
  const endsV1beta = baseGiven
    ? params.given_ends_v1beta === true
    : params.default_ends_v1beta === true;
  let path: string;
  let isOllama = false;
  let anthropicVersion = false;
  if (provider === "ollama") {
    path = "/api/tags";
    isOllama = true;
  } else if (provider === "anthropic") {
    path = endsV1 ? "/models" : "/v1/models";
    anthropicVersion = true;
  } else if (provider === "google") {
    path = endsV1beta ? "/models" : "/v1beta/models";
  } else {
    path = endsV1 ? "/models" : "/v1/models";
  }
  let authHeader = "none";
  let authBearer = false;
  if (params.key_present === true) {
    if (provider === "anthropic") {
      authHeader = "x-api-key";
    } else if (provider === "google") {
      authHeader = "x-goog-api-key";
    } else {
      authHeader = "Authorization";
      authBearer = true;
    }
  }
  return {
    path,
    is_ollama: isOllama,
    anthropic_version: anthropicVersion,
    auth_header: authHeader,
    auth_bearer: authBearer,
    base_source: baseGiven
      ? "given"
      : params.default_present === true ? "default" : "none",
  };
}

function timeoutVerdict(params: Obj): Record<string, unknown> {
  const timeout = numericValue(params.timeout);
  if (timeout === null) fail("type_error", "timeout is not a number");
  // Python min(float(timeout), 20.0): NaN stays NaN
  // (first argument wins), +inf clamps to 20.
  return { timeout_clamped: encodeNumeric(Math.min(timeout, 20.0)) };
}

const EVENT_REASONS: Record<string, [string, string]> = {
  normalize_failed: ["unsupported", "message"],
  url_empty: ["unsupported", "message"],
  timeout: ["timeout", "message"],
  http_error: ["unreachable", "message"],
  json_failed: ["unsupported", "message"],
  models_none: ["unsupported", "message"],
  rejected_b: ["rejected_target", "rejected_b"],
  rejected_other: ["rejected_target", "message"],
};

function statusVerdict(params: Obj): Record<string, unknown> {
  const status = typeof params.status === "number" ? params.status : 0;
  if (status >= 300 && status < 400) {
    return { action: "failure", reason: "redirect",
      detail_code: "message" };
  }
  if (status === 401 || status === 403 || status === 402
      || status === 429 || status >= 500) {
    // Two-step: Python runs its upstream-error
    // classifier only on this branch (old call site),
    // then asks the failure op to render the kind.
    return { action: "classify", reason: null, detail_code: null };
  }
  if (status === 404 || status === 405 || status === 501) {
    return { action: "failure", reason: "unsupported",
      detail_code: "message" };
  }
  if (status !== 200) {
    return { action: "failure", reason: "upstream_error",
      detail_code: "message" };
  }
  return { action: "parse", reason: null, detail_code: null };
}

function parseShape(params: Obj): Record<string, unknown> {
  if (params.is_dict !== true) return { shape: "none", raw_key: null };
  const provider = textOf(params.provider);
  if (provider === "google" || provider === "ollama") {
    return params.models_is_list === true
      ? { shape: provider, raw_key: "models" }
      : { shape: "none", raw_key: null };
  }
  return params.data_is_list === true
    ? { shape: "generic", raw_key: "data" }
    : { shape: "none", raw_key: null };
}

function parseItems(params: Obj): Record<string, unknown> {
  const shape = textOf(params.shape);
  const items = Array.isArray(params.items)
    ? (params.items as unknown[]).map(asObj)
    : [];
  const kept: { index: number; strip_prefix: boolean }[] = [];
  items.forEach((item, index) => {
    if (item.is_dict !== true) return;
    if (shape === "google") {
      if (item.candidate_empty === true) return;
      if (item.methods_is_list === true
          && item.methods_nonempty === true
          && item.methods_has_generate !== true) return;
      kept.push({ index, strip_prefix: item.prefix_models === true });
    } else if (item.candidate_present === true) {
      kept.push({ index, strip_prefix: false });
    }
  });
  const seen = new Set<number>();
  const unique: number[] = [];
  for (const entry of kept) {
    const item = items[entry.index];
    const finalEmpty = entry.strip_prefix
      ? item.after_prefix_empty === true
      : item.candidate_empty === true;
    if (finalEmpty) continue;
    const group = item.group;
    if (typeof group !== "number" || !Number.isFinite(group)) {
      fail("invalid_fact", "group fact is malformed");
    }
    if (seen.has(group)) continue;
    seen.add(group);
    unique.push(entry.index);
  }
  return {
    kept,
    unique_indices: unique,
    verdict: unique.length > 0
      ? "ok"
      : shape === "ollama"
        ? "local_model_missing"
        : "unsupported_empty",
  };
}

export interface ModelDiscoveryRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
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

export function dispatchModelDiscovery(
  request: ModelDiscoveryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.model_discovery_space_id);
  switch (request.method) {
    case "plan":
      return planVerdict(params);
    case "timeout":
      return timeoutVerdict(params);
    case "event": {
      const verdict = EVENT_REASONS[textOf(params.event)];
      if (!verdict) {
        return fail(
          "unknown_event",
          `unknown model discovery event: ${String(params.event)}`,
        );
      }
      return { reason: verdict[0], detail_code: verdict[1] };
    }
    case "failure":
      return {
        detail_code: detailCode(
          textOf(params.reason), params.explicit_detail === true),
      };
    case "status":
      return statusVerdict(params);
    case "parse_shape":
      return parseShape(params);
    case "parse_items":
      return parseItems(params);
    default:
      return fail(
        "unknown_method",
        `unknown model discovery method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ModelDiscoveryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchModelDiscovery(request),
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
