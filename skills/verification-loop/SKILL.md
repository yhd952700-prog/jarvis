---
name: verification-loop
description: "Verify coding changes with project-pinned build, type, lint, test, security, and diff checks. Use when verifying work after completing a feature or refactor, before creating a PR, or when quality gates must pass."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 58749dcbb288910eafe63fe521fe4180beb05596
  upstream_path: skills/verification-loop/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Verification Loop Skill

Verify the completed work with the project's local checks.

## When to Activate

Invoke this skill:
- After completing a feature or significant code change
- Before creating a PR
- When you want to ensure quality gates pass
- After refactoring

## Verification Phases

Review the repository's check definitions and use its installed, pinned toolchain. Select commands for the affected project and use the host's native shell. Review changed or unfamiliar scripts before running them. If a required command is missing, report the prerequisite and use the repository's pinned setup only when installation is in scope.

### Phase 1: Build Verification

Run the configured build for the affected package, such as `npm run build` or `pnpm build` when the corresponding script is present. Check its actual exit status before summarizing its output. Stop dependent checks when build fails and report the cause or fix it within the task scope.

### Phase 2: Type Check

Run the repository's configured type-check command, such as `npm run typecheck` when defined. A known, already installed local type checker can be used for the affected modules. Report type errors without downloading a floating tool as a fallback.

### Phase 3: Lint Check

Run the configured lint target, such as `npm run lint` or a pinned, installed `ruff` for Python. Report the exit status, relevant diagnostics, and any warnings. Summarize or truncate logs only after saving the status of the original command.

### Phase 4: Test Suite

Run tests only against local or dedicated test resources. If the test
configuration points at a shared or production database or API, stop and
report instead of running it.

Run the relevant local test suites and use the project's coverage command and threshold when applicable. Apply any coverage minimum required by project instructions, including ECC's 80% minimum where applicable; do not substitute a lower configured threshold or report missing coverage as passing. Record executed, passed, failed, and skipped tests and measured coverage. Identify checks that were blocked, cached, or found no tests.

### Phase 5: Security Scan

Scan tracked, staged and untracked files for committed secrets and stray debug output. The full reviewed scan procedure (bytewise `git grep` sets, exit-code handling, file:line-only reporting — never print matched secret values) is in [references/security-scan.md](references/security-scan.md); read and follow it for this phase. Report the scan as NOT run, never as 0 matches, if it errors.

### Phase 6: Diff Review

Check the diff against the intended base, including staged or unstaged changes in scope. Review unintended changes, missing error handling, and edge cases.

## Target Acceptance

When the requested outcome requires deployment or target-environment verification,
report target acceptance separately from local checks. Record the environment and
installed version when known, the evidence, and the next permitted check or precise
access dependency. Passing local checks, review, merge, or release does not establish
target acceptance. Report VERIFIED or FAILED for an executed target check, with its evidence.
Do not access production or make external changes without authorization. For
local-only tasks, mark target acceptance as not applicable.

For example: local checks PASS; staging verification NOT PERFORMED (no access);
next step: an authorized maintainer runs the staging smoke test.

## Output Format

After running all phases, produce a verification report. A blocked or failed required check means NOT READY. Never report an unexecuted required check as PASS:

```
VERIFICATION REPORT
==================

Build:     [PASS/FAIL/BLOCKED/NOT APPLICABLE]
Types:     [PASS/FAIL/BLOCKED/NOT APPLICABLE] (X errors)
Lint:      [PASS/FAIL/BLOCKED/NOT APPLICABLE] (X warnings)
Tests:     [PASS/FAIL/BLOCKED/NOT APPLICABLE] (X/Y passed, Z% coverage)
Security:  [PASS/FAIL/BLOCKED/NOT APPLICABLE] (X issues)
Diff:      [X files changed]

Overall:   [READY/NOT READY] for PR
Target:    [VERIFIED/FAILED/NOT PERFORMED/NOT APPLICABLE] (environment/version, evidence)
Next permitted step: [check or access dependency; none if complete/not applicable]

Issues to Fix:
1. ...
2. ...
```

## Continuous Mode

For long sessions, run verification every 15 minutes or after major changes:

```markdown
Set a mental checkpoint:
- After completing each function
- After finishing a component
- Before moving to next task

Use the verification-loop skill.
```
