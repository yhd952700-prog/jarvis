---
name: web-perimeter-owasp-2025-audit
description: "Passive, non-destructive web perimeter security auditing mapped to OWASP Top 10:2025 surface leads: exposed git/config artifacts, CORS origin reflection, CDN unkeyed-header cache poisoning, supply-chain manifest exposure, transport/browser policy headers, crawler boundaries, and session-cookie hardening. Use when auditing a domain the user owns or is authorized to test, configuring edge security, or preparing pre-launch perimeter checks."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/web-perimeter-owasp-2025-audit/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Web Perimeter Security Audit (OWASP Top 10:2025 Surface Leads)

Non-destructive, deterministic perimeter audits of web apps, APIs, and CDN
edges. Map edge findings to **OWASP Top 10:2025** categories as **perimeter
leads**; verify fixes with reproducible checks before shipping.

Division of labor: `security-review` covers application-layer code; this
skill only inspects the publicly observable edge. Probe script, staging
fixture, detail, remediation: [references/overflow.md](references/overflow.md).

## Scope & Unverified Application-Layer Areas

Headers, cache behavior, crawler policies, and disclosure files only inspect
the **publicly observable edge**. Passing does **not** establish OWASP
compliance. Report these as **unverified by perimeter probing** absent
separate code review and authenticated testing:

- **A01 Authorization:** BOLA/IDOR, tenant isolation, privilege escalation need authenticated multi-role tests.
- **A07 Authentication/Session:** MFA, credential-stuffing defenses, token rotation, server-side revocation cannot be proven from `Set-Cookie` flags.
- **A05/A06 Injection/Business Logic:** injection, SSRF, race conditions need SAST + targeted DAST.
- **A09 Logging/Alerting:** audit completeness and SIEM alerting must be verified inside the telemetry pipeline.

## Important Safety Contract

- **Authorization first**: only probe targets the user owns or has explicit authorization to test. No authorization, no probe — report what would be checked instead.
- Never send destructive payloads, brute-force traffic, or unisolated cache-poisoning probes against shared production cache keys.
- Before any `X-Forwarded-Host` / `X-Forwarded-Scheme` probe against a live target, first prove query-key isolation with fresh validated hex cache-busters (`CB_A`/`CB_B` from `openssl rand -hex 8`):
  1. Fail closed before sending any request if either is empty, equal, or not `^[0-9a-f]{16}$`.
  2. Send a clean `?__cb=${CB_A}` request (`--connect-timeout 3 --max-time 5`), repeat the identical request at most twice (max 3 total) to confirm a cache `HIT`, then one clean `?__cb=${CB_B}` request and verify `MISS`.
  3. If `HIT` then `MISS` is not confirmed within those bounded attempts, abort the live probe and run it only against an isolated staging environment.
- Private `mktemp -d` + `trap` cleanup for captures; never predictable shared temp names.
- Rate-limit every probe: bounded request counts and timeouts as written, sequential requests only, no parallel flooding; secret detection reports boolean signals only, never values.
- Verify real responses, not framework defaults — proxies/CDNs strip/override headers.
- `403` on `/.git/` is insufficient unless `/.git/HEAD` and `/.git/config` also return `404`/`403`.
- Keep checks local by default. External CLIs/scorecard APIs only on explicit user opt-in approving hostname sharing; never install/execute a third-party package in a default audit.

## When to Activate

Pre-launch domain/staging audits, edge-config review, cache-poisoning or CORS-reflection investigation, supply-chain/crawler-boundary hardening.

## Perimeter Audit Workflow

### 1. Exposed Artifacts, CORS & Cache Isolation Leads (A01 / A02:2025)

1. **Direct Git Object & Config Artifact Exposure:** disabling directory
   indexing on `/.git/` (`403`) does **not** prevent repository reconstruction
   if direct object paths remain readable. Probe each path with a bounded,
   file-specific signature (`--connect-timeout 3 --max-time 5`) without
   printing sensitive contents:
   - `/.git/HEAD`: status `200` and first line matches `^ref: refs/` or a 40-char hex SHA.
   - `/.git/config`: status `200` and body contains `[core]` or a `[remote "` section header.
   - `/docker-compose.yml`: status `200` and body contains a top-level `services:` block.
   - Environment configuration paths: status `200` and lines match `^[A-Z][A-Z0-9_]+=` without `<!DOCTYPE` or `<html` — report only a boolean detection signal, never echo secret values.
2. **CORS Arbitrary Origin Reflection:** send `Origin: https://evil-probe.invalid`
   (bounded timeouts). Reflected origin + `Access-Control-Allow-Credentials:
   true` = **HIGH-priority lead**; escalate to **CRITICAL** only if the
   endpoint serves authenticated/non-public data.
3. **Unkeyed Header Web Cache Poisoning:** only after proving query-key
   isolation (above) or on an isolated staging host, run the bounded probe
   in [references/overflow.md](references/overflow.md): one isolated GET with
   `X-Forwarded-Host: cache-probe.invalid` on a fresh cache-buster key, then
   a clean follow-up GET to the identical URL. Flag **MEDIUM (Unkeyed Input
   Reflection)** if the probe value appears in the first response alone.
   Escalate to **HIGH (Confirmed Web Cache Poisoning)** only when the clean
   follow-up is served from cache (`HIT` / `Age > 0`) **and** replays the
   injected reflection or a poisoned `4xx`/`5xx` status. Validate detection
   logic first with the loopback staging fixture in the overflow reference
   (positive replay vs. negative control) — it touches no external network.

### 2. Software Supply Chain & Integrity Leads (A03 / A08:2025)

Lockfiles (`/package.json`, `/package-lock.json`, `/pnpm-lock.yaml`,
`/yarn.lock`) must return `404`/`403` in production. Probe `/.npmrc` /
`/.yarnrc.yml` with bounded non-exfiltrating signatures (status + boolean
only, never contents or token values; regex in overflow). Check production
bundles for exposed `.js.map` source maps; require SRI
(`integrity="sha384-..." crossorigin="anonymous"`) on third-party CDN scripts.

### 3. Transport & Browser Policy Leads (A04 / A05:2025)

`http://` redirects immediately (`301`/`308`) to `https://`; HTTPS carries
`Strict-Transport-Security` (e.g. `max-age=31536000`). `includeSubDomains`
only after every subdomain is confirmed HTTPS; `preload` is a separate
explicit decision (removal takes months). CSP must define `default-src`,
`script-src`, `object-src 'none'`, `base-uri 'self'`, `frame-ancestors`.
Flag `'unsafe-eval'` independently (nonces/hashes do not disable `eval()`);
flag `'unsafe-inline'` unless `'strict-dynamic'` or nonces/hashes cover it.

### 4. Crawler, Cookie, Error & Disclosure Leads (A06 / A07 / A09 / A10:2025)

Checklist summary; full criteria in [references/overflow.md](references/overflow.md):

- `robots.txt` defines AI-crawler rules; `llms.txt` / `/.well-known/agent.json`
  presence is informational only, never an access policy. Never trust
  `User-Agent` alone for crawler identity (FCrDNS, published IP ranges, or
  signed requests).
- Every auth/session `Set-Cookie` carries `HttpOnly` and `Secure`;
  `SameSite` is defense in depth, not a CSRF defense — cookie-authenticated
  state-changing operations still need anti-CSRF tokens or Fetch Metadata
  checks with `Origin`/`Referer` fallback.
- A non-existent route returns a clean minimal error — no stack traces,
  framework error class names, or filesystem paths.
- `/.well-known/security.txt` is RFC 9116 compliant (`Contact:` and
  non-expired `Expires:`).

## Reporting

Per finding: severity (lead vs. confirmed), the bounded check that produced
it, and the fix. Close with the unverified areas — a clean perimeter is not
OWASP compliance.
