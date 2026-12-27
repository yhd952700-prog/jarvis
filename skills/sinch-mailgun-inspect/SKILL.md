---
name: sinch-mailgun-inspect
description: "Checks email quality before sending via Mailgun Inspect API. Use when previewing emails across clients, checking accessibility (WCAG), validating links, validating images, or analyzing email HTML/CSS compatibility."
license: Apache-2.0
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "sinch/skills"
  upstream_commit: 4f32be927a5ebd0d6a51093280b9d2fb7e7e814f
  upstream_path: skills/sinch-mailgun-inspect/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only inspection first via connect-apps/vault; live sends/spend Hughes-approved; keys never printed.

# Mailgun Inspect

## Overview

Mailgun Inspect (by Sinch) is an email pre-send quality control API. Five capabilities:

| Capability | Base Path | Input |
|------------|-----------|-------|
| Accessibility | `/v1/inspect/accessibility` | `html` + `encoded` |
| Link Validation | `/v1/inspect/links` | `links` URL array (or `/html-validate` for HTML) |
| Image Validation | `/v1/inspect/images` | `links` URL array (or `/html-validate` / `/upload`) |
| Code Analysis | `/v1/inspect/analyze` | `html` (no `encoded` field) |
| Email Previews | `/v1/preview/tests` (V1) / `/v2/preview/tests` (V2) | varies |

*(Summary only — confirm exact names/encoding/enums against the authoritative [API Reference (Markdown)](https://documentation.mailgun.com/docs/inspect/api-reference/openapi-final.md) doc before implementing.)*

For full endpoint tables and request schemas, see [references/api-endpoints.md](references/api-endpoints.md).

## Agent Instructions

> **Policy gate `sinch-shared-policy@8` (`sha256:2a3fbec3a18a`):** The policy digest below is binding as written. Before implementation or live execution, read [the full shared Sinch policy](references/shared-policy.md) once per conversation — skip it if this exact ID/version/fingerprint is already loaded; read it if the version is newer or the fingerprint differs. This skill's canonical operation routes live in its Agent Instructions and Links sections.

<!-- sinch-policy-digest: start (generated; edit docs/SINCH_SHARED_POLICY.md and run scripts/sync_sinch_skill_references.py) -->
**Sinch policy digest (binding):**

1. Load the shared policy once per conversation; skip duplicate copies bearing the same ID/version/fingerprint.
2. Infer product, language, region, and environment from the request and workspace; ask one combined question only for true blockers. Prefer the official Sinch SDK unless the request or workspace decides otherwise or no official SDK covers the language. For a project-authenticated API that the SDK does not implement, use the SDK's low-level HTTP client when it has one (Node.js 1.9.0+, Python 2.5.0+, Java 2.5.0+; not .NET) instead of a separate HTTP stack.
3. Code-generation approval is not execution approval. Classify every operation (read-only / reversible / billable / destructive) and obtain explicit approval before billable or destructive calls.
4. Tier B facts — endpoint paths, methods, field names, enums, limits, webhook payloads, signature algorithms, SDK signatures — require fetching the exact canonical document in the current session before use.
5. Bundled scripts, references, and examples are Tier C: illustrations, never schema authority. Never promote example values to production defaults.
6. If a route is unresolved or a canonical fetch fails, climb the resolution ladder in order — re-search already-fetched documents (raw, not summarized), consult https://developers.sinch.com/llms.txt, follow first-party links, retry once — before failing closed. Never pattern-guess a documentation URL. Base every fact on a fetched canonical document, not on recall, search snippets, or bundled files.
7. Keep an evidence ledger mapping each fetched source to the fields and claims it authorized.
8. Bound all polling and retries (backoff, jitter, hard cap); check state before retrying billable or destructive operations; report a timeout as unknown, not failed.
9. Report verification levels separately (lint → unit → mock contract → sandbox → live → end-to-end); an HTTP 2xx does not prove delivery. State the levels not performed.
10. Load only the smallest skill set that owns the behavior; if a required skill is unavailable, name it and stop rather than improvising its instructions.
11. Do the work yourself when a Sinch API, SDK, or CLI command can do it. Before telling the user to do a step in the dashboard, check the canonical docs and the CLI for a way to automate it; for one-off setup that the code under construction does not depend on, the CLI is enough when it is installed and logged in; hand a step to the user only when no API or CLI covers it, it needs their identity, a secret only they can see, or their legal acceptance, or they asked to do it themselves.
<!-- sinch-policy-digest: end -->

Before generating code, gather from the user (skip any item already specified in the prompt or context):

1. **Scope** — broad QC (run all four HTML-based tests in parallel) or a specific capability (e.g. "check links" → run only that one)?
2. **Input method** — raw HTML, a list of URLs, or an image file? Route to the correct endpoint per the capability table.
3. **Region** — US or EU? Must match the user's Mailgun account.
4. **Language** — any language, or curl. This API is REST-only; there is no SDK wrapper.

Product gotchas to apply unconditionally:
- **Bound polling** — test-creation POST endpoints are typically async. Honor `Retry-After` when present; otherwise use exponential backoff with jitter. Stop at a caller-configurable deadline (default 10 minutes), treat documented failure states as terminal, and report the last state as unknown on timeout.
- **V2 preview shortcut** — `POST /v2/preview/tests` can trigger accessibility, link validation, image validation, and code analysis in a single call by adding content-checking fields to the body. Use this when the user wants previews + quality checks together.

Refer to the API references linked in Links for request/response schemas.

**Security**: See the Security section below for url fetching policy and credential handling.

## Source of Truth — what to load, and what is authoritative

This skill has two kinds of content with UNEQUAL reliability. Follow this precedence:

1. **Canonical docs at `documentation.mailgun.com` (AUTHORITATIVE).** The `.md` doc links in
   this skill are the single source of truth for exact request/response schemas, field
   names and nesting, enum values, signature/auth schemes, and limits. Before writing
   code that constructs a payload, verifies a signature, or parses a callback/response,
   fetch the specific linked doc and confirm the exact shape there. Fetching first-party
   `documentation.mailgun.com` URLs is permitted by the Security/URL policy. Never invent, guess, or pattern-extrapolate a documentation URL — only fetch doc URLs written verbatim in this skill or reached by following a link on a page you already fetched; a trusted domain does not make a guessed path real.
2. **Bundled `references/*.md` (NAVIGATIONAL SUMMARIES — not authoritative).** They orient
   you and point at the right canonical doc; they may lag, omit fields, or simplify
   nesting. Use them to decide what to build and which doc to open. Do NOT transcribe a
   field name, nesting, encoding, or enum from a reference or from the SKILL.md overview
   into shipped code without confirming it in the tier-1 doc. If a detail appears only in
   a summary, treat it as unverified and say so.

Quick rule: **writing code → load the doc.** Never cite an exact field, header, enum, or
encoding you only saw in a summary.

## Getting Started

### Agent Credentials handling

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).

## security credentials and untrusted content

> Extracted-skill note: the upstream section behind this anchor was not included in the extracted skill package; treat the referring link as a pointer to the upstream document, not as content present here.
