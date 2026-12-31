---
name: symfony-security-variant-analysis
description: "Look for variants of a security issue that its fix doesn't cover. Use when a security fix is ready for review, when preparing a security release, or after publishing advisories. Also use when the user says \"look for siblings\", \"hunt for variants\", \"did we miss anything\" or \"anticipate the next report\"."
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "symfony/skills"
  upstream_commit: 1105a9725f97f236c5915def7a36dbf2c206c9db
  upstream_path: skills/security-variant-analysis/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** 改名防泛名，Local analysis first; disclosure/outbound Hughes-approved; verified variants only, no invented findings.

# Security Variant Analysis

After a publication, reporters often send a sibling of the published issue. This skill
looks for the siblings before the reporters do. A green test suite only proves that the
reported input is fixed.

Run it on each fix PR before approving it, on the whole batch before tagging a security
release, and after publishing the advisories. Variants often cross components, so reviewing
each PR alone isn't enough.

The lists below are examples to start from, not limits. Each step ends with its stop condition, and the review is done when a pass over all the steps finds no new candidate.

## Step 1: State the root cause as an invariant

"Sanitize this attribute" describes the report. "Every attribute that contains a URL must go
through the URL policy" describes the invariant. Check that the fix restores the invariant,
not only the reported case.

Done when the invariant fits in one sentence and you've checked the fix against it.

## Step 2: List the consumers of the flawed mechanism

Find the code that depends on the same helper, constant, static state or assumption. Each
consumer is either covered by the fix, not affected (say why), or a variant. Look beyond the
direct callers, for example at:

- copies of the same logic in other components;
- other classes that play the same role, like the other adapters or bridges of the same
  component;
- deprecated paths that the lowest branch still ships;
- objects that read a static value while other code changes the value.

When the fix changes a shared list or helper, check how each consumer uses the result.
Adding entries to a deny list is safe where code uses the list to deny, and dangerous where
code uses the list to allow.

Done when each consumer in Symfony's own code has a verdict. Code that only applications or third-party packages would write is out of scope.

## Step 3: Treat residuals as open items

Read the draft and published advisories as an attacker would. Words like "still", "only",
"should" or "not covered" often point to a variant. Fix each residual, or write down why
Symfony can't.

Done when each residual has a fix or a written reason.

## Step 4: Check production defaults and composition

Tests run a component with its own defaults. Applications don't. Run the reproducer the way
an application would, for example:

- with the recipe configs, `when@prod` blocks included;
- with the decorators, listeners and services that bundles add around the fixed class, like
  the storage that it writes to;
- with each implementation of the same interface, like the Curl, Native and Amp HTTP clients;
- on the lowest and highest supported versions of PHP and of the system libraries that the
  code calls;
- behind a proxy on `127.0.0.1`, on a dual-stack listener, or with a front controller in a
  subdirectory.

Done when the reproducer ran with each configuration, decorator and implementation that Symfony ships around the fixed code, and in common deployments. Setups that need custom application code are out of scope.

## Step 5: Vary the input

Try other spellings of each value that the fix validates, for example:

- percent-encoding, mixed case, `//`, `\` and `/\`;
- whitespace, control characters and Unicode;
- the IPv6 forms of an IPv4 address, like mapped, 6to4, Teredo or NAT64 addresses;
- empty values, `0`, and lengths at and past the limits.

Then check the output with the code that reads it, like a WHATWG URL parser or a browser.

Done when each value has been tried in the spellings that the code reading it accepts, and a new round of spellings finds nothing new.

## Step 6: Bound the total cost, not one operation

When a parser or a query engine accepts untrusted input by design, a limit on one operation
doesn't bound the others. Bound the work of the whole call with a budget. Test the budget
with inputs that combine operations, like chaining, duplication or nesting. Measure how time
and memory grow when the input doubles. Also count the work done before the budget starts,
like tokenizing or decoding the input.

A fix can add work of its own, like a fallback that runs again when errors are collected.
Measure these paths too. Measure again after the merge up, since later commits on the upper
branches can change the same code.

Done when the work of a whole call is bounded, and doubling the input confirms the bound.

## Step 7: Look for regressions and older siblings

Run `git log -S` and `git log -L` on the fixed code. An earlier change may have introduced
the flaw, or the same flaw elsewhere. Sometimes that change is another security fix. Also
read the older advisories of the component. A new report is often an old issue whose fix
didn't cover every path.

Done when you've read the history of the fixed code and the older advisories of its component.

## Step 8: Verify, classify and file

- Reproduce each candidate on the current code and keep the script. A candidate without a
  reproducer stays unverified.
- Classify each verified candidate with `security-triage`.
- Search the open and closed issues and PRs for the same finding. Some findings exist only
  as a PR, and `gh search issues` skips PRs unless you pass `--include-prs`.
- File vulnerabilities privately, each with a draft advisory.
- File hardenings privately while the original issue is under embargo. After the embargo,
  hardenings should follow the public PR route in `security-triage`.
- Don't mention an embargoed variant in public PRs, commit messages or skills. Ask before
  any public step.

Done when each candidate is filed, or dropped with its reason.

## Fanning out

For a release batch, start one reviewer per group of related advisories, for example
routing, outgoing requests, Security, serialization, sanitizers and parsers. Give all the
reviewers the same brief. It should list the advisories and their fix commits, the steps
above, the variants already known and the classification rules. Tell the reviewers not to
write anything to GitHub, and verify each finding yourself before filing it.

When two advisories of the batch fix the same mechanism in two places, look for a third place.
