---
name: build-check
description: "Use when coding: run every check CI runs on a pull request, here, until green. Use for: run the checks, make the tests pass, make it green. (gstack)"
version: 1.0.0
author: Garry Tan
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "garrytan/gstack"
  upstream_snapshot: "2026-12-30 local snapshot (no .git, commit not recorded)"
  upstream_path: skills/build-check/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

<!-- AUTO-GENERATED from SKILL.md.tmpl — do not edit directly -->
<!-- Regenerate: bun run gen:skill-docs -->

## Quick pass: `/build-check quick`

Only when the arguments are `quick` or `pre-commit`; then skip everything below
this section, edit nothing and ask nothing. Run this with a 10-minute timeout:

```bash
```

Quote its last line. `VERIFY PASS` or `VERIFY skipped`: go on with the commit.
`VERIFY FAIL`: don't commit over it; show the failing output and ask whether to
fix it first or commit anyway.

# /build-check

**Read the CI config first, and run every job it runs on a pull request that can
run here, not only the tests that belong to the changed files.**

lists the ones it declares and prints `TRUST trusted` or `untrusted`. If
untrusted, show them and ask once, then run `gstack-checks trust` the same way.
A session started to run them, with nobody to ask, goes ahead.

**Order.** First the checks that look at the whole repository: types, lint,
generated files, snapshots, lists and counts, dependency files, docs, example
projects. They are quick, and what people miss is red there, in a file the
change never touched. Then the tests that reach the changed code. Skip a job
that CI's own path filter would skip for this change.

**Time.** Note when you start. After about 20 minutes start nothing new, except
to rerun what you fixed. A test suite that doesn't fit, or the same tests again
for another version, platform or build option, is left to CI. Something
that fails only because too much ran at once isn't red.

**No CI config.** Run the checks the project's instructions and manifests name.
If there are none, say "No checks declared; /build-check ran nothing", make none
up, and offer to add a `gstack:verify: <command>` line to its CLAUDE.md.

**Red.** Fix the cause, in the code or in the file that has to follow it. Never
weaken, skip, delete or edit a test, a checker config or a script to get green.
Call a failure old only after you saw it on the base commit too. After your last
edit, run every job that was red again, whole.

**The end.** Say three things: what ran and passed on the files as they are now;
what didn't run, and why; and for each of those the command or CI job that runs
it. If CI runs a job here that you left out, say "green for what ran here", never
just "green". If no test covers the change, add one, or say so. This skill
doesn't review, push or open a pull request.
