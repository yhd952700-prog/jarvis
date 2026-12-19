// Account email / organization-domain judgement core: email-domain
// typo suggestion, allowed-domain normalization, whole-domain
// allowlist matching, and the member-email / allowed-domain check
// aggregation the company endpoints report.
//
// Upstream provenance: ported from Rakazo (Apache-2.0, commit
// 1cf4ae3349e602973d8212eb30edb941a26698b3)
// packages/core/src/account/email-typo.ts (KNOWN_DOMAINS, COM_TYPOS,
// optimal-string-alignment edit distance, correctedDomain,
// suggestEmailCorrection),
// packages/core/src/account/organization-domains.ts
// (MAX_ORGANIZATION_ALLOWED_DOMAINS, normalizeAllowedDomain,
// emailMatchesAllowedDomains) and the MESSAGING_EMAIL_SUFFIX
// constant from packages/core/src/account/signup-policy.ts.
// Directory-level licence: packages/core/package.json declares
// "license": "Apache-2.0", covered by the repository root LICENSE
// and NOTICE; no enterprise/ee/AGPL/BSL/SSPL code exists in these
// paths. See sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/integrations/rakazo/email_typo.py,
// organization_domains.py and src/company_space/email_policy.py):
// - The check aggregation (validate_allowed_domains dedupe/invalid/
//   cap/valid, check_member_email suggestion + match verdict) was
//   JARVIS's own Python judgement over the two upstream functions;
//   it now lives here so the whole verdict has one authority.
//   An allowlist containing invalid entries yields
//   matches_allowed_domains=null (unknown), never a silent pass or
//   fail, exactly as the Python layer reported.
// - Advisory only: a typo is a suggestion, a domain mismatch is
//   reported, neither blocks the caller. When this core is
//   unavailable the Python adapter reports checked=false /
//   matches=null (honest unknown) and never fabricates a verdict.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), a payload
//   claiming a Space must claim the envelope Space, and an
//   explicitly unbound call travels under the global_legacy bucket
//   (budget/routines precedent). Company endpoints pass the
//   company's real Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class AccountEmailError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "AccountEmailError";
    this.reason = reason;
  }
}

// ---------------------------------------------------------------------------
// email-typo.ts (upstream, verbatim judgement)
// ---------------------------------------------------------------------------

const KNOWN_DOMAINS = [
  "gmail.com",
  "icloud.com",
  "outlook.com",
  "hotmail.com",
  "yahoo.com",
  "proton.me",
  "protonmail.com",
  "qq.com",
  "163.com",
  "126.com",
  "live.com",
  "me.com",
  "msn.com",
  "aol.com",
  "googlemail.com",
  "foxmail.com",
  "ymail.com",
  "gmx.com",
  "mail.com",
  "email.com",
];

const COM_TYPOS = new Set([
  "con",
  "cmo",
  "ocm",
  "vom",
  "xom",
  "dom",
  "cpm",
  "comm",
  "coom",
  "come",
]);

/** Optimal string alignment distance: edits plus adjacent swaps. */
function editDistance(a: string, b: string): number {
  const width = b.length + 1;
  const cells = new Array<number>((a.length + 1) * width).fill(0);
  const at = (i: number, j: number) => cells[i * width + j] ?? 0;
  for (let i = 0; i <= a.length; i++) {
    for (let j = 0; j <= b.length; j++) {
      let value = Math.max(i, j);
      if (i > 0 && j > 0) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        value = Math.min(at(i - 1, j) + 1, at(i, j - 1) + 1, at(i - 1, j - 1) + cost);
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
          value = Math.min(value, at(i - 2, j - 2) + 1);
        }
      }
      cells[i * width + j] = value;
    }
  }
  return at(a.length, b.length);
}

function splitDomain(domain: string): [name: string, tld: string] {
  const dot = domain.lastIndexOf(".");
  return dot < 0 ? [domain, ""] : [domain.slice(0, dot), domain.slice(dot + 1)];
}

function correctedDomain(domain: string): string | null {
  if (domain.length > 253 || KNOWN_DOMAINS.includes(domain)) return null;
  const [name, rawTld] = splitDomain(domain);
  const tld = COM_TYPOS.has(rawTld) ? "com" : rawTld;
  for (const known of KNOWN_DOMAINS) {
    const [knownName, knownTld] = splitDomain(known);
    if (domain.replaceAll(".", "") === known.replaceAll(".", "")) return known;
    // Short names sit one edit from real domains (gm.com, ge.com), so only longer ones are fuzzy.
    if (knownName.length < 5) continue;
    if (name === knownName && editDistance(tld, knownTld) <= 1) return known;
    // Typos rarely hit the first letter, while lookalike real domains (cloud.com) often differ there.
    if (tld === knownTld && name[0] === knownName[0] && editDistance(name, knownName) <= 1) {
      return known;
    }
  }
  return tld === rawTld ? null : `${name}.com`;
}

/** A likely intended address when the domain looks mistyped, e.g. `a@gmial.com` to `a@gmail.com`. */
export function suggestEmailCorrection(email: string): string | null {
  const trimmed = email.trim();
  const at = trimmed.lastIndexOf("@");
  if (at < 1) return null;
  const domain = correctedDomain(trimmed.slice(at + 1).toLowerCase());
  return domain ? `${trimmed.slice(0, at + 1)}${domain}` : null;
}

// ---------------------------------------------------------------------------
// organization-domains.ts (upstream, verbatim judgement)
// ---------------------------------------------------------------------------

/** Email domains one organization may limit its new members to. */
export const MAX_ORGANIZATION_ALLOWED_DOMAINS = 20;

/** Short enough that an address on it fits the invitation limit and is audited whole. */
const MAX_DOMAIN_LENGTH = 200;
const DOMAIN = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/;
// signup-policy.ts: internal messaging users have no mailbox.
const MESSAGING_EMAIL_SUFFIX = "@messaging.invalid";
const MESSAGING_DOMAIN = MESSAGING_EMAIL_SUFFIX.slice(1);

/**
 * A domain as an organization stores it: lowercase, with at most one leading "@" dropped, or null
 * for anything that is not a plain host name with a dot, such as a wildcard, a URL or a path.
 */
export function normalizeAllowedDomain(raw: string): string | null {
  const trimmed = raw.trim().toLowerCase();
  const domain = trimmed.startsWith("@") ? trimmed.slice(1) : trimmed;
  if (!domain || domain.length > MAX_DOMAIN_LENGTH || domain === MESSAGING_DOMAIN) return null;
  return DOMAIN.test(domain) ? domain : null;
}

/**
 * Whether an address may join under an allowlist: any address when the list is empty, else only
 * one whose whole domain is listed, so a subdomain or a look-alike suffix never matches.
 */
export function emailMatchesAllowedDomains(
  email: string,
  allowedDomains: readonly string[],
): boolean {
  if (allowedDomains.length === 0) return true;
  const parts = email.trim().toLowerCase().split("@");
  if (parts.length !== 2 || !parts[0] || !parts[1]) return false;
  return allowedDomains.includes(parts[1]);
}

// ---------------------------------------------------------------------------
// Check aggregation (JARVIS judgement, formerly email_policy.py)
// ---------------------------------------------------------------------------

export interface AllowedDomainsVerdict {
  checked: true;
  allowed_domains: string[];
  invalid_domains: string[];
  max_allowed_domains: number;
  exceeds_max: boolean;
  valid: boolean;
}

export function validateAllowedDomains(
  domains: readonly unknown[],
): AllowedDomainsVerdict {
  const normalized: string[] = [];
  const invalid: string[] = [];
  for (const entry of domains) {
    const domain = typeof entry === "string"
      ? normalizeAllowedDomain(entry)
      : null;
    if (domain === null) {
      invalid.push(String(entry));
    } else if (!normalized.includes(domain)) {
      normalized.push(domain);
    }
  }
  return {
    checked: true,
    allowed_domains: normalized,
    invalid_domains: invalid,
    max_allowed_domains: MAX_ORGANIZATION_ALLOWED_DOMAINS,
    exceeds_max: normalized.length > MAX_ORGANIZATION_ALLOWED_DOMAINS,
    valid: invalid.length === 0 &&
      normalized.length <= MAX_ORGANIZATION_ALLOWED_DOMAINS,
  };
}

export interface MemberEmailVerdict {
  email: string;
  suggestion: string | null;
  email_typo_checked: boolean;
  allowed_domains: string[];
  invalid_domains: string[];
  organization_domains_checked: boolean;
  matches_allowed_domains: boolean | null;
}

export function checkMemberEmail(
  email: string,
  allowedDomains: readonly unknown[],
  include: { suggestion?: boolean; domains?: boolean } = {},
): MemberEmailVerdict {
  const address = email.trim();
  // Rollback flags stay Python-side; the caller says which halves
  // of the check are enabled, the verdict semantics stay here.
  const typoChecked = include.suggestion !== false && address.length > 0;
  const suggestion = typoChecked ? suggestEmailCorrection(address) : null;
  if (include.domains === false) {
    return {
      email: address,
      suggestion,
      email_typo_checked: typoChecked,
      allowed_domains: [],
      invalid_domains: allowedDomains.map((entry) => String(entry)),
      organization_domains_checked: false,
      matches_allowed_domains: null,
    };
  }
  const domains = validateAllowedDomains(allowedDomains);
  // An unusable allowlist must not silently pass or fail anyone.
  const matches = domains.invalid_domains.length === 0
    ? emailMatchesAllowedDomains(address, domains.allowed_domains)
    : null;
  return {
    email: address,
    suggestion,
    email_typo_checked: typoChecked,
    allowed_domains: domains.allowed_domains,
    invalid_domains: domains.invalid_domains,
    organization_domains_checked: true,
    matches_allowed_domains: matches,
  };
}

// ---------------------------------------------------------------------------
// JSON dispatch (JARVIS seam)
// ---------------------------------------------------------------------------

export interface AccountEmailRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    throw new AccountEmailError(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

function stringParam(
  params: Record<string, unknown>,
  key: string,
): string {
  const value = params[key];
  if (typeof value !== "string") {
    throw new AccountEmailError(
      "invalid_params",
      `${key} must be a string`,
    );
  }
  return value;
}

function listParam(
  params: Record<string, unknown>,
  key: string,
): unknown[] {
  const value = params[key];
  if (value === undefined) return [];
  if (!Array.isArray(value)) {
    throw new AccountEmailError(
      "invalid_params",
      `${key} must be an array`,
    );
  }
  return value;
}

export function dispatchAccountEmail(
  request: AccountEmailRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) {
    throw new AccountEmailError("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  switch (request.method) {
    case "suggest_correction":
      return { suggestion: suggestEmailCorrection(stringParam(params, "email")) };
    case "normalize_allowed_domain":
      return { domain: normalizeAllowedDomain(stringParam(params, "domain")) };
    case "email_matches_allowed_domains": {
      const allowed = listParam(params, "allowed_domains").map((entry) =>
        typeof entry === "string" ? entry : String(entry)
      );
      return {
        matches: emailMatchesAllowedDomains(
          stringParam(params, "email"),
          allowed,
        ),
      };
    }
    case "validate_allowed_domains":
      return { ...validateAllowedDomains(listParam(params, "domains")) };
    case "check_member_email":
      return {
        ...checkMemberEmail(
          stringParam(params, "email"),
          listParam(params, "allowed_domains"),
          {
            suggestion: params.include_suggestion !== false,
            domains: params.include_domains !== false,
          },
        ),
      };
    default:
      throw new AccountEmailError(
        "unknown_method",
        `unknown account email method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports dispatchAccountEmail
// instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AccountEmailRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchAccountEmail(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
