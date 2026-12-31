---
name: security-audit
description: "Security guidance and vulnerability review for codebases, APIs, services, CLI tools, libraries, and daemons. Use for security questions, focused reviews, vulnerability research, security audits, pen tests, or the security review of one change (a diff, branch, merge request, or pull request, in a ses"
version: 1.0.0
author: Cloudflare, Inc.
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "cloudflare/security-audit-skill"
  upstream_snapshot: "2026-12-30"
  upstream_path: skills/security-audit/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Security Audit

Find vulnerabilities that violate a real trust boundary, then give owners the source evidence, safe reproduction, priority, and smallest effective fix. This is a defensive, source-first workflow. A candidate without a concrete affected principal, resource, or security outcome is not a confirmed finding.

## Choose a workflow

Each workflow finds a different kind of defect. Choose from what the user asks and what the code is, not from habit. For a full audit, run `node "$SKILL_DIR/advise.cjs" --repo <checkout>` first: it reads the repository (no code runs, nothing is fetched), prints the steps to run with an estimate of agents and hours, the warnings about what the audit cannot see, and the questions to ask the user. Show that output to the user with your plan.

| Workflow | Unit of work | Finds | Misses | Cost (measured, 4 agents at a time) |
|----------|--------------|-------|--------|------|
| Diff review ([DIFF-REVIEW.md](DIFF-REVIEW.md)) | one change, one agent | defects that the change brings | defects that were there before | 1 agent, minutes |
| Unit review ([UNIT-REVIEW.md](UNIT-REVIEW.md)) | about 12 files; one reviewer each, with the ordinary attack classes of [ATTACK-CLASSES.md](ATTACK-CLASSES.md) and the companion sections that fit its code in its packet | defects whose cause and missing control are in the same few files | a defect that needs two units, or a fact outside the repository | one agent per unit: 50-65 agents, 1-1.5 h for 50-80k lines |
| + second unit pass | the third of the units that the first pass left most open, or all units | what one pass missed: each pass misses some of what another finds | nothing new in kind | one agent per unit of the pass: a third of the units, or all |
| + second check | every finding of each step | false positives, a severity that is off, and primitives: real weaknesses that need another defect | new defects | 1 agent per 10 findings |
| + cross-unit pass, round 1 | the open questions of the units: leads, `open` conditions, inferred steps, dropped candidates | the answer to what a unit reviewer suspected; duplicate root causes | defects that no reviewer suspected | 1 agent per 40 items: 4-5 agents |
| + cross-unit pass, round 2 | the items still unresolved, with the context repositories or dependency sources that the user allows | a defect that a fact in another repository or a dependency decides | deployed settings | 1 agent per 10 items: 3-4 agents |
| + lifecycle pass | one stored state family: sessions, tokens, grants, codes, factors, identity links, cached decisions. It applies the lifecycle blocks of the attack-class files (session, credential rotation, account lifecycle, step-up, deletion and revocation, state machine, races, timing) with the whole repository in reach | a state that is ended, expired, or rebound and still accepted; a race against an end; another path to the same result that skips a check; a reassigned identity | defects that do not involve a stored state | 1 + one agent per family (up to 25) |
| + dependency check | each locked dependency version: advisories from OSV, then one reachability decision for each | a known defect of a dependency that this code reaches | a defect that no advisory names | 1 network step (user approval), 1 agent per 10 affected packages (production dependencies, severity medium or above, by default) |
| + dependency parsers | a locked dependency that parses untrusted data (mail, XML, HTML, YAML, archives, images, PDF, regular expressions, URLs, protocols) on a path that a finding, lead, or entry point names | super-linear time, unbounded allocation, missing limits, and behaviour that the use assumes but the library does not guarantee | parsers that no item reaches | up to 3 agents |
| + entry-point pass | every entry point and the controls on its path, grouped with its peers, and the form in which each reader on the path (router, proxy, authorization, upstream) reads the field that the authorization reads | a route that lacks a check that its peers have, in any unit; a group that all lack one; an authorization that reads a path or header in another form than the router | defects inside one handler | 1 + one agent per group with an outlier (up to 25) |
| + variant search | each confirmed finding of severity medium or above, and each unchecked high finding, the most severe first | the other places with the same root cause | new root causes | one agent per finding, up to 10 |
| + chain step | the primitives and the confirmed findings, when the second checks found 2 or more primitives | an attack in which one weakness gives what another needs | chains through code that no finding names | 1 agent, or none |
| + history lens and stated invariants | the commits that fixed a security defect (up to 15); the security properties that the documents state (up to 30, in the prompts of round 1) | the root cause of a past fix in another place, an incomplete fix; a path where a stated property does not hold | defects with no past fix and no stated property; nothing without git history or such documents | up to 3 agents; the invariants add no agent |
| Six-phase audit (this file) | the attack classes of a coverage ledger, with critics and independent verifiers | broad coverage by attack class, with reproduction in a sandbox when the code can run | little, at high cost; without execution every result stays `needs_validation` | about 2.3 agents per unit: 120-150 agents, 6-9 h |

Decide in this order:

1. The request is one change: diff review. With the baseline of the last unit review when one exists.
2. The request is a security question or a focused review: guidance mode. No audit files.
3. The request is a full audit: unit review, the second check, then the cross-unit pass. When the user gives the baseline of a last audit, or asks for an audit of the changes since it, run the incremental audit of [UNIT-REVIEW.md](UNIT-REVIEW.md) (`--baseline` with `--stale-only`). These are the default steps of one audit, not options: the merge prints the next step when one is due.
4. Add round 2 of the cross-unit pass when items are unresolved and name a repository or a dependency. Ask the user which ones the agents may read. The source of a dependency is optional: the merge recommends at most 5 packages on a critical route, with their sizes, and the user approves the fetch. A deployed setting stays unresolved: give it to the owners.
5. Add the lifecycle pass when the code stores and checks sessions, tokens, grants, codes, factors, or identity links (an authentication service, an OAuth or SAML server, an API gateway, a cache of authorization decisions). `advise.cjs` reports this.
6. Offer a second unit pass when the target is high-stakes: `advise.cjs --second-pass` ranks the units, and the merge takes a second `--results`. Run it before the cross-unit pass, so that the pass reads the merged results. When the user asks to run the audit twice, to run it again, or for more coverage, run a second full audit into a new directory and merge it with `final-report.cjs --also` (`Repeated runs` in [UNIT-REVIEW.md](UNIT-REVIEW.md)); show the cost of a full audit first and get approval.

> 其余上游内容见 references/overflow.md。
