// Phishing judgement core: the deterministic verdicts
// behind src/security/phishing.py -- assess_url
// (empty/non-string, unparseable, non-http scheme and
// missing/invalid host fail-closed blocks; userinfo,
// IP host, punycode, shortener, plain http and deep
// subdomain scoring; brand lookalike/typosquat
// scoring with first-hit break; credential query
// parameter scoring; known-domain weak-signal cap;
// score cap and verdict thresholds) and assess_text
// (empty allow, max URL score, urgency/credential
// language combination, sender/link domain mismatch,
// score cap and verdict thresholds). The former
// Python judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the probes (urlparse/parse_qsl,
// ipaddress parsing, URL regex extraction, substring
// language matching, registrable-domain derivation,
// edit-distance values and equality/truthiness
// comparisons) staged in the legacy order, stopping
// at the first potential refusal, extracting typed
// facts only: outcome booleans, scheme kind, label
// count, per-brand official/contains booleans, brand
// length and minimum edit distance, and sender
// equality booleans. URL/text/host/brand text and
// credential values never cross IPC; host,
// registrable domain and brand names are refilled
// locally. A core outage fails closed: no verdict is
// fabricated either way. Production caller: gateway
// security cluster phishing check endpoint.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own phishing
// heuristic guard, moved here verbatim. Quirks
// preserved: allow only means no rule hit, never a
// safety guarantee; a known domain caps only weak
// signals below the block threshold and never
// cancels userinfo/lookalike hard signals; brand
// scoring breaks at the first hit in brand-table
// order; typosquat checks labels of brands with
// length at least five at edit distance at most
// two. Narrowing registered: evil coercion,
// equality, hash and truthiness hooks keep Python
// probes locally in legacy order, stopping at the
// first potential refusal; str-subclass hooks are
// not reproduced beyond exact-string probes.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: legacy calls carry no Space claim
// and travel under global_legacy; a payload claim
// that disagrees with the envelope is refused.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PhishingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PhishingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PhishingCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

const BRAND_COUNT = 11;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function invalid(): never {
  return fail("invalid_facts", "phishing facts carry no verdict");
}

function bool(value: unknown): boolean {
  if (typeof value !== "boolean") return invalid();
  return value;
}

function int(value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return invalid();
  }
  return value;
}

function arr(value: unknown): unknown[] {
  if (!Array.isArray(value)) return invalid();
  return value;
}

function verdictOf(score: number): string {
  if (score >= 50) return "block";
  if (score >= 20) return "warn";
  return "allow";
}

function blocked(reason: string, hostKind: string): Verdict {
  return {
    verdict: "block",
    score: 100,
    host_kind: hostKind,
    with_registrable: false,
    reasons: [{ code: reason }],
  };
}

function urlVerdict(raw: unknown): Verdict {
  const facts = asObj(raw);
  if (!bool(facts.is_str) || bool(facts.strip_empty)) {
    return blocked("empty_or_non_string_url", "none");
  }
  if (bool(facts.parse_error)) {
    return blocked("unparseable_url", "none");
  }
  const scheme = facts.scheme_kind;
  if (scheme !== "http" && scheme !== "https" && scheme !== "other") {
    return invalid();
  }
  if (scheme === "other") {
    return blocked("non_http_scheme", "none");
  }
  const hostPresent = bool(facts.host_present);
  const hostHasDot = bool(facts.host_has_dot);
  const hostIsLocalhost = bool(facts.host_is_localhost);
  if (!hostPresent || (!hostHasDot && !hostIsLocalhost)) {
    return blocked("missing_or_invalid_host", "host_or_none");
  }
  const reasons: Verdict[] = [];
  let score = 0;
  if (bool(facts.userinfo)) {
    score += 60;
    reasons.push({ code: "userinfo_in_url" });
  }
  if (bool(facts.ip_host)) {
    score += 40;
    reasons.push({ code: "ip_host" });
  }
  if (bool(facts.punycode)) {
    score += 30;
    reasons.push({ code: "punycode_host" });
  }
  if (bool(facts.shortener)) {
    score += 25;
    reasons.push({ code: "url_shortener" });
  }
  if (bool(facts.plain_http)) {
    score += 10;
    reasons.push({ code: "plain_http" });
  }
  if (int(facts.label_count) >= 5) {
    score += 15;
    reasons.push({ code: "deep_subdomains" });
  }
  const brands = arr(facts.brands);
  if (brands.length !== BRAND_COUNT) return invalid();
  for (let i = 0; i < brands.length; i++) {
    const brand = asObj(brands[i]);
    if (bool(brand.official)) continue;
    if (bool(brand.contains)) {
      score += 60;
      reasons.push({ code: "brand_lookalike", brand_index: i });
      break;
    }
    const minDist = brand.min_dist;
    if (minDist !== null && typeof minDist !== "number") {
      return invalid();
    }
    if (int(brand.brand_len) >= 5 && minDist !== null &&
        int(minDist) <= 2) {
      score += 55;
      reasons.push({ code: "brand_typosquat", brand_index: i });
      break;
    }
  }
  if (bool(facts.credential_param)) {
    score += 30;
    reasons.push({ code: "credential_in_query" });
  }
  if (bool(facts.is_known) && score < 50) {
    score = Math.min(score, 10);
    reasons.push({ code: "known_domain" });
  }
  score = Math.min(score, 100);
  return {
    verdict: verdictOf(score),
    score,
    host_kind: "host",
    with_registrable: true,
    reasons,
  };
}

function textVerdict(params: Facts): Verdict {
  if (!bool(params.is_str) || bool(params.strip_empty)) {
    return { verdict: "allow", score: 0, reasons: [], urls: [] };
  }
  const urls = arr(params.urls).map((u) => urlVerdict(u));
  const reasons: string[] = [];
  let score = 0;
  for (const u of urls) {
    score = Math.max(score, int(u.score));
  }
  const urgency = bool(params.urgency);
  const credential = bool(params.credential);
  if (urgency) {
    reasons.push("urgency_language");
    score += 15;
  }
  if (credential) {
    reasons.push("credential_request");
    score += 20;
  }
  if (urgency && credential && urls.length > 0) {
    reasons.push("urgency_plus_credential_plus_link");
    score += 20;
  }
  if (bool(params.sender_present) && urls.length > 0) {
    const senderEq = arr(params.sender_eq);
    if (senderEq.length !== urls.length) return invalid();
    if (senderEq.every((eq) => !bool(eq))) {
      reasons.push("sender_link_domain_mismatch");
      score += 15;
    }
  }
  score = Math.min(score, 100);
  return { verdict: verdictOf(score), score, reasons, urls };
}

function gate(method: string, params: Facts): Verdict {
  switch (method) {
    case "assess_url":
      return urlVerdict(params);
    case "assess_text":
      return textVerdict(params);
    default:
      return invalid();
  }
}

export interface PhishingRequest {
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

const METHODS = new Set(["assess_url", "assess_text"]);

export function dispatchPhishing(
  request: PhishingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.phishing_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail(
      "unknown_method",
      `unknown phishing method: ${String(request.method)}`,
    );
  }
  return gate(request.method, params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PhishingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPhishing(request),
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
