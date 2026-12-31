---
name: symfony-security-triage
description: "Triage a security report for any project in Symfony's CNA scope. It decides between a vulnerability, a hardening and not a security issue. It also proposes the severity and the affected branches, and routes to the next step. Use when asked \"is this a security issue\", \"CVE or hardening\", \"triage this report\" or \"classify this finding\"."
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "symfony/skills"
  upstream_commit: 1105a9725f97f236c5915def7a36dbf2c206c9db
  upstream_path: skills/security-triage/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** 改名防泛名，Read-only triage first; private reports stay private, disclosure/outbound Hughes-approved; no invented severity.

# Security Triage

This skill decides how a report is handled. It applies to every project in our
CNA scope, like Symfony, Twig, Symfony UX, Symfony AI, the polyfills and the
Symfony CLI. The scope covers the `symfony`, `symfony-cli`, `symfony-tools`,
`twigphp` and `symfonycorp` GitHub organizations. The skill produces a
recommendation, and the security team makes the call.

Reports are private until the vulnerability is disclosed. The team handles
them in a private repository, whose README explains the labels and the
commands used to answer the reporters. To report a vulnerability, follow
https://symfony.com/security instead of this skill.

| Disposition | Label | Next step |
|---|---|---|
| Vulnerability | severity, on the fix PR | private fix, draft advisory and CVE ID, with the `security-advisory` skill |
| Hardening | `Hardening` | private fix until the diagnosis is confirmed, then public, without an advisory |
| Not a security issue | `Not a security issue` | reply to the reporter |

The lists below give examples of past decisions. They're starting points, not
limits: judge a new case by the same reasons.

## 1. Establish the facts

Reproduce the report on the current code of each maintained branch, and keep
the script. A report we can't reproduce isn't ready for triage. Then pin down:

- **Reachability**: can untrusted input reach the code in a default or
  documented configuration?
- **Precondition**: what must the attacker already have? A precondition that
  already gives full control means no vulnerability, like knowing the app
  secret, writing to a message queue or having local access.
- **Impact**: what does the attacker get?
- **Contract**: is the code meant to defend this boundary, or do the docs make
  it the responsibility of the caller?

Also search the open and closed issues and PRs for the same finding, with
`gh search issues --include-prs`. A duplicate is closed in favor of the first
issue, and the advisory credits its reporter as an independent finder.

Then look for past reports of the same kind, like the ones about the Host
header, and read how they were decided. Follow the same disposition, or say
why the new case differs.

## 2. Decide the disposition

It's **not a security issue** when, for example:

- it needs a use that the docs exclude, like deserializing untrusted bytes or
  passing invalid cache keys;
- it needs a precondition that already gives full control;
- it only affects debug tools, like the profiler;
- it's the documented behavior of a standard, like a `//host` reference that
  replaces the host of a base URI, as RFC 3986 says;
- it only exists in an unreleased version, like a BETA. We fix it in public
  before the release;
- the flaw is in a third-party library. The maintainers of the library, or
  their CNA, handle the flaw, even when we bundle the library. A flaw that
  starts in PHP is different when our code exposes it. We build on PHP, and
  we can't know whether PHP will fix it. Judge what our code lets an attacker
  do.

It's a **vulnerability** when all these conditions are true:

- untrusted input reaches the flaw in a default or documented configuration;
- the attacker needs no precondition that already gives full control;
- the code is meant to defend this boundary;
- a maintained version has the flaw.

For example:

- a bypass of a security control, like an SSRF filter, a sanitizer, an access
  rule, a signature or the trusted proxies;
- a leak of credentials or secrets, or an open redirect;
- unsafe content from a third party that our code outputs, like the SVG images
  of an icon API. The code that outputs the content must make it safe;
- a DoS from untrusted input, like a crash or an exponential parse time on a
  small payload;
- a regression of an earlier fix. It gets its own advisory, whose versions
  start at the release that introduced the regression.

Deprecated code is maintained code. Being deprecated never turns a
vulnerability into a hardening.

Otherwise it's a **hardening**: a real improvement where one of the conditions
above fails. For example defense in depth behind another control, a safer
default, or a flaw that needs an unusual configuration. It's also a hardening
when an upgrade wouldn't protect anyone. For example a completion script that
evaluates the command line, since the shell already expands the word under
the cursor.

A denial of service is decided on numbers. Measure the worst payload and an
ordinary payload of the same size, sent the way a documented use receives it,
like `#[MapRequestPayload]` or a form. It's a vulnerability when, for example:

- the process crashes, or its memory runs out, even outside `memory_limit`
  like in libxml;
- the cost grows faster than quadratically, and a payload of a few KB takes
  seconds;
- the payload gets past a limit that the code sets, like the node budget of
  JsonPath;
- nothing limits the time in the usual setup, like a Messenger worker that
  sends emails.

A quadratic CPU cost is a hardening when `max_execution_time` stops it and the
memory stays within `memory_limit`, even when the code is reachable by default.
A PHP error that ends one request isn't a denial of service either.

## 3. Propose the severity and the branches

Propose a CVSS 4.0 vector, with one sentence for each choice that isn't
obvious, like `AT:P` or `PR:L`. GitHub computes the score and the severity from
the vector, and the fix PR gets the same severity label as the advisory.

Find the oldest version that has the flaw, and keep the maintained branches of
the project, from https://symfony.com/releases.json for Symfony. The fix goes on
the lowest maintained branch that is affected, then merges up. On Symfony, 5.4
only takes security fixes and hardenings.

## 4. Route

State the recommendation in a few lines, with the disposition, the severity,
the branches and the reason. Wait for the go of the team before any step
outside the issue.

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
