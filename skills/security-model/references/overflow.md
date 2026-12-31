
- **System and scope:** the product or component, deployment model (SaaS, self-hosted, SDK running in customer apps, internal tool), exposure, and important assets and operations.
- **Component map:** the directories and files a reviewer must treat as security-critical: code that parses or receives untrusted input, enforces an invariant, holds unsafe or native code, handles authentication, tenant scoping, or secrets, or crosses a language or network boundary. For each, note its purpose and the trust level of its input.
- **Threat model:** trusted callers, attacker-controlled inputs, and trust boundaries. Be specific about each actor class, for example an unauthenticated internet caller, an authenticated member of another organization, a member with a lower role in the same organization, an SDK-supplied event payload, an integration webhook, a self-hosted operator.
- **Invariants:** properties that must hold, such as organization isolation, authorization before mutation, scoped tokens never widening, bounded parsing of untrusted payloads, secrets never serialized to logs or events, fail-closed behaviour. For each one, find the code that enforces it, meaning code that blocks, rejects, or raises. A control that only logs, alerts, or emits a metric is monitoring, not enforcement, however its name reads.
- **Reportability and severity:** what makes a broken control meaningful here, including realistic reachability, impact, and exposure. Use the severity scale the user names or the repository's review config defines (for example `warden.toml`); otherwise use critical, high, medium, low.
- **Exclusions and limitations:** components or finding classes that are not reportable and why, known gaps, compensating controls, and accepted risks.

When reviewing existing guidance, compare it with that evidence. Call out stale exposure or ownership claims, missing or conflicting boundaries, exclusions broad enough to hide a real finding, accepted risks past their review date, and new surfaces revealed by routes, tests, or prior findings. For each gap give the evidence, how it would change review results, and the smallest useful correction.

Confirm with the owner every decision that suppresses or downgrades findings: exclusions, accepted risks, "not reportable" classes, and severity lower than a review tool would assign without the policy. Never turn an inference into suppression authority or treat an unverified control as proof that a finding is safe. If the owner is unavailable, mark the item `Unresolved` where it appears and add the question to the open-questions list you present alongside the draft. An unresolved exclusion does not suppress anything.

**Ask the user, don't just list questions.** When the user is present, put open decisions to them as you reach them, rather than saving them for the end:

1. Ask no more than three questions at once, starting with the ones whose answers would change the most findings. Exposure comes first.
2. Use the agent's structured question tool when it has one, otherwise ask in plain text. Offer the likely answers as choices, with your proposal first, for example "Not reportable (proposed)", "Reportable", or "Not sure, leave unresolved".
3. Right after the exposure question, ask once whether the user owns this code or can decide for its owners (CODEOWNERS shows who they are). Record an answer as owner-confirmed only if they can. Otherwise keep the item `Unresolved` and note the user's view next to the question.
4. Update the draft from each answer, then ask the next batch. Stop when the user says to, or when only questions the user can't answer remain.

Prefer plain questions: Which surfaces are internet-facing? Which inputs are attacker-controlled? Is this also shipped self-hosted? Are any finding classes intentionally out of scope? In a public repository, a question that hints at a possible weakness is still asked, but only in the conversation with the user or in local working notes, never in anything committed or published.

The policy describes how the system is meant to behave. Finding and judging vulnerabilities is the job of the review tools that read it. If while reading you see code that appears to break an invariant, mention it to the user, then write the invariant as intended. Do not record the suspected gap as a known limitation or accepted risk, because that would teach the review tools to ignore it.

Keep a review-only request at review until the user asks for a draft or edit.

## 3. Draft the Policy

Use the sections that help a reviewer decide what is and is not a finding. Drop sections that would be empty; do not add boilerplate.

```markdown
# Security Model

Last reviewed: <YYYY-MM-DD, or "draft" until an owner reviews it> · Applies to: this directory and below

## System and Scope

<purpose, deployment and exposure, covered components, paths that are not covered>

## Threat Model and Trust Boundaries

<assets; actors and what each is trusted to do; attacker-controlled inputs; boundaries and assumptions>

## Component Map

<one table per input trust level, for example "Untrusted input parsers" or "Internal callers only">

| Path | Purpose | Invariants |
| --- | --- | --- |
| <`path/`> | <what it does, in one line> | INV-1, INV-3 |

## Security Invariants

- **INV-1** <property that must hold>. Enforced by: <`symbol` or path, or "unknown">. Monitored by: <logging-only control, if any>.
- **INV-2** ...

Retired: <INV-n, reason> (omit until a number is retired)

## Finding Classes

| Class | Invariant | Reportable | Severity context |
| --- | --- | --- | --- |
| <e.g. cross-organization read; CWE optional> | INV-1 | Yes | <when critical vs high, as conditions if exposure is unconfirmed> |
| <e.g. self-XSS> | — | No | <why> |
| <class awaiting owner> | — | Unresolved | <default severity applies> |

## Out of Scope, Exclusions, and Accepted Risk

- <what is excluded, where> — <why>.
- Accepted risk: <what, where> — <why>. Review by: <YYYY-MM-DD>.

## Known Limitations and Compensating Controls

<known gaps, dependencies, controls a reviewer should weigh>

## Overrides of Parent Policy

(child policies only) - Overrides <parent path> INV-<n>: <what changes here and why>.
```

Drafting rules:

- **Stable IDs.** Number invariants `INV-n` and never reuse a retired number, so findings and child policies can cite them.
- **Precedence.** The policy closest to the code adds context and wins on severity. It can narrow or relax a parent invariant or exclusion only through an entry under "Overrides of Parent Policy" that names the parent rule and gives the reason. Write unmarked conflicts as questions for the owner, not as silent overrides.
- **Narrow exclusions.** Each exclusion names a finding class and a location. "Tests are out of scope" is fine; "low-severity issues are out of scope" or "internal endpoints are trusted" without naming them hides real findings. Accepted risks carry a review-by date.
- **Ownership.** Do not record owners in the file; CODEOWNERS already says who approves changes. Use `Unresolved` only for decisions that are actually open.
- **Open questions stay out of the file.** The committed policy keeps only the inline `Unresolved` markers, which tell review tools to use their defaults. Keep the questions themselves in a separate list. In a public repository, any question that hints at a possible weakness ("is this admin route reachable without a session?") goes to the user only, never into the file or a PR description.
- **Enforcement points.** Name the symbol or file that enforces each invariant in backticks so `check` can catch it moving. Mark controls that only log or alert as "Monitored by", never as "Enforced by". When an invariant is enforced on some paths only, name those paths and write "Enforced on <other path> by: unknown" for the rest. Do not put repository names or other non-code identifiers in backticks.
- **Component map.** Map directories, and name a single file only when it holds the control. Group entries by the trust level of their input, and mark a group `Unresolved` when that trust level is open. Give each entry a one-line purpose and the invariants it bears, and backtick every path so `check` catches it moving. Leave out tests, fixtures, and examples unless an exclusion names them, and leave out paths with no security role rather than mapping the whole tree.
- **Public repositories.** Many getsentry repositories are public; check with `gh repo view --json visibility` or ask, and assume public if unsure. Do not record unfixed, exploitable gaps, secrets, internal hostnames, customer data, or exploit detail. Describe an owner-confirmed gap at the level a reviewer needs ("rate limiting on X is enforced at the edge, not in this service"), and keep anything more specific in the private tracker.
- **Existing review skills.** Link to repository review skills (for example `.agents/skills/<name>-security/`) rather than copying their pattern catalogs. Move the reportability decisions they contain (exclusions, "not a finding" rules) into this file so they have an owner. Where their claims about the code no longer match the code, list the drift for the user separately; it is not part of the policy.
- Keep useful existing language and structure, and keep the file short enough to read alongside code; the resolver warns above 64 KiB.

## 4. Preview, Approve, and Verify

Show the confirmed target path and the exact proposed diff (the whole file, for a new policy). Present any questions still open next to the draft, not inside it, ranked by how many findings each answer would change, and offer to keep asking. If no one is available to approve, do not write into the repository; present the draft, the questions, and the target path instead. Call out every new exclusion, accepted risk, severity change, or parent override, since each one suppresses or downgrades future findings. Get explicit approval before writing.

After approval, reread the target. If it changed, refresh the diff and ask again. Apply the edit, rerun `resolve` for the policy's directory and one representative file beneath it, then run `check` on the same scope and fix any reference it reports. Show the resulting chain, any warnings, and the questions still open.

Questions the user could not answer need a home outside the file. When the user asks for a pull request, put them in its description under "Open questions", leaving out any that hint at a weakness in a public repository. If the user wants them tracked, offer an issue in their tracker instead. As questions are answered, update the inline `Unresolved` markers.

Then suggest, without doing it, that the user protect the files: a CODEOWNERS entry such as `**/SECURITY_MODEL.md @getsentry/<security-team>` (ask the user for the team) so a pull request cannot widen exclusions without security review, and a CI step that runs `check` so the policy fails loudly when the code it names moves. Point them to `references/consuming-policy.md` if their review tools do not read the policy yet.

Wait for the user's request before staging, committing, pushing, or opening a pull request.
