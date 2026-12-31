---
name: intent-driven-development
description: "Turn ambiguous or high-impact product and engineering changes into scoped, verifiable acceptance criteria before or alongside implementation. Use when a user asks to clarify a feature, define acceptance criteria, de-risk a security/data/migration/integration change, prepare implementation requirements for another agent, or make a complex request testable. Do not trigger for trivial edits, straightforward fixes, active debugging, code review, or implementation requests whose acceptance conditions are already clear unless the user explicitly invokes this skill."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/intent-driven-development/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---
# Intent-Driven Development

Produce useful acceptance criteria without turning specification into ceremony. Inspect
available context first, expose genuine ambiguity, and choose verification methods that fit
the work and its risk.

## When to Activate

- User asks to clarify a feature, define acceptance criteria, or de-risk a change before implementation
- Request touches security, authentication, persistent data, migrations, external APIs, or compliance
- User wants to prepare a handoff artifact for another agent or team
- Request is ambiguous enough that the expected outcome is not yet observable or testable
- User explicitly invokes this skill with `/intent-driven-development`

Do not activate for trivial edits, straightforward one-line fixes, active debugging sessions,
code review requests, or implementation requests whose acceptance conditions are already clear.

## How It Works

1. **Inspect context first** — reads the repository, docs, schemas, and test infrastructure for technical facts before asking any question, while treating product/business constraints as something only the user or a product artifact can supply
2. **Choose depth** — selects Quick Capture (3-7 criteria, low/moderate risk) or Full Acceptance Brief (security, data, migration, cross-system changes) based on the risk profile
3. **Ask minimally** — only asks questions whose answers cannot be inferred and that materially change scope or behavior
4. **Write observable criteria** — each AC-NNN describes a starting condition, trigger, expected outcome, prohibited side effect, verification method, and priority; no vague words like "correctly" or "securely" without evidence
5. **Proceed or hand off** — for clear requests with no blocking risks, records criteria and continues; for risky changes, presents blockers and waits for confirmation
6. **Handle revision** — if an AC fails mid-implementation due to architectural constraints, marks it `[revised]`, updates scope or verification method, increments the revision number, and re-presents only the changed criteria

## Examples

**Quick Capture — "Add CSV export to the dashboard"**

```
Goal: Authenticated users can download dashboard data as a CSV file.
In scope: Export of currently filtered rows; filename includes date.
Out of scope: Scheduled exports, email delivery, Excel format.
Assumptions: Max row count is under 10k; no PII in exported fields.

AC-001: Export generates file with correct headers
- Scenario: authenticated user, at least one data row visible
- Action: click "Export CSV"
- Expected: browser downloads file with columns [id, name, created_at]
- Must not: expose internal fields or rows belonging to other users
- Verification: automated integration test + manual schema spot-check
- Priority: Required
```

**Full Acceptance Brief trigger — "Migrate user auth to OAuth"**

Auth change + external dependency + existing session data → Full Brief with Risk Review table,
blocking decisions on session invalidation strategy, and explicit rollback AC.

**Existing spec review — user pastes a PRD**

Skill reviews it for missing scope boundaries, unverifiable requirements ("the system shall be fast"),
and silent assumptions, then returns corrected or supplemental criteria without restarting discovery.

### Existing-Issue Handoff Example

When continuing an existing issue, reconcile its original
description with later comments and verified evidence before
preparing a handoff. Do not assume the issue body is current.

**Synthetic issue:**

- Phase A: Blocked, awaiting database approval.
- Phase B: Not started, awaiting the API contract.

A later comment reports that Phase A passed its approval check,
with a review record and a successful test result. The agent
checks that both pieces of evidence apply to Phase A.
Phase B still requires API contract approval.

Verified progress must be supported by checked evidence,
not merely by a completion claim.

**Reconciled issue state (draft; not published without authorization):**

- Phase A: Completed, supported by the verified approval
  review record and successful test result.
- Phase B: Pending, awaiting API contract approval.
- Next action: Review and approve the API contract.
- Prerequisite: Obtain the contract and its designated reviewer.
- Acceptance check: Confirm approval is recorded in a
  traceable review record.

This is a proposed issue update, not an authorized edit.
Publish it only with authorization, then read back the
published description to verify its contents.

**Unverified claim variant:**

If the later comment only says "Phase A is done" without
verifiable evidence, keep Phase A's completion uncertain.
Record the missing evidence rather than treating the claim
as an accepted result. Do not silently erase the original
blocker or assert that Phase A remains blocked without
checking its current status.

**Captured versus accepted variant:**

For a task involving three fictional data categories,
preserve all requested categories in the handoff:

| Category | Verified state | Missing prerequisite/evidence | Next action | Acceptance check |
| --- | --- | --- | --- | --- |
| A | Records captured but not accepted | Acceptance review and validation results missing | Validate records against agreed criteria | Required checks pass and acceptance is recorded |
| B | Source not established; unknown total | Authoritative source and coverage evidence missing | Identify an authoritative source and establish coverage | Source and record scope are verified |
<!-- Jarvis claim gate: UNVERIFIED — the line above describes a third-party/topic source, not a Jarvis audit-integrity claim. -->
| C | Limited subset returned zero records | Subset coverage and broader scope are unknown | Determine subset coverage and whether broader data exists | Coverage is verified; global absence is not inferred from the subset |

Do not equate successful data capture with accepted work.
Keep unsupported counts and unverified completion claims
explicitly unknown.

For each incomplete category, identify its next action,
missing prerequisite or evidence, and acceptance check.

Further detail: see `references/overflow.md`.
