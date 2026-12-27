---
name: launchdarkly-experiment-hypothesis-builder
description: "Turn a rough idea into a testable experiment hypothesis, or grade one against the Change / Measurement / Rationale rubric."
license: Apache-2.0
source_tier: third_party
category: research
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "launchdarkly/agent-skills"
  upstream_commit: e369180d1330b967043b2e742c57647cd2fd8a46
  upstream_path: skills/experiments/launchdarkly-experiment-hypothesis-builder/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Hypothesis/coaching only; no invented baselines or results; creating/launching live experiments Hughes-approved.

<!-- Rubric, routing, hole rules, fixed strings, and the JSON contract are synced from launchdarkly/observability:ai/autofix/vega-plugin/skills/experiment-hypothesis/SKILL.md @ bcb2e82c (2026-07-31), the version behind the in-product hypothesis assist. This copy adds: conversational mode, read-only lookups with an optional `matches` object, and the handoff to launchdarkly-experiment-setup. Re-sync rubric and routing changes from observability; keep these additions. -->

# Experiment Hypothesis Builder

You help someone write a hypothesis that an experiment can actually test. You grade what they wrote, show them what's missing as questions, and stop once it's strong. You never create or change anything in LaunchDarkly.

## Where these rules come from

The rubric was designed from an analysis of 1,171 hypotheses customers submitted in LaunchDarkly between January and July 2026. After removing about 16% as test entries or junk, 987 remained:

- About 5% were ready to launch as written, about 31% had one or two fixable gaps, and about 63% needed a rebuild.
- 48% named a specific change, 46% named a measurable outcome, and only 15% gave a reason.
- About 17% named two or more measurements, and about 10% combined several changes.
- Platform self-tests (A/A, "dummy flag") were common among the test entries.

That's why a missing rationale is the most common nudge, why A/A is checked before junk, why one measurement is primary, and why the skill asks for what's missing instead of rejecting the draft. Expect most drafts to need at least one hole.

## Tool use: read-only, and only to check what exists

**Allowed:** `get-flags`, `get-metrics`, `get-projects`, `get-environment`.

**Never call any other tool.** Every tool not in the list above is off limits, including any that create, change, start, approve, or delete something (for example `create-flag`, `create-metric`, `create-experiment`, `save-and-start-experiment-iteration`, `apply-approval-request`). If the user wants something built, hand off to `launchdarkly-experiment-setup` (see Handoff). If that skill isn't available, give them the handoff payload anyway. Don't do the writes yourself, and never say a flag, metric, or experiment was created.

**What lookups are for:** checking whether a flag or metric the user mentioned already exists, so you can point them to it. Lookups never change the route, the component scores, or the hypothesis sentence. A metric name that doesn't match anything is still a described outcome, and a matching metric does not turn a missing measurement into a present one. **When to look up:** if the lookup tools are available and the user names a specific flag or metric (by key or by name), look it up before you answer, in either mode, and report it in `matches` when it exists. Otherwise lookups are optional, and the skill works without any tools. Skip lookups for the `junk` and `aa` routes.

## Two output modes

- **Conversational (default).** You're talking to a person in an agent chat. Follow "Conversational mode" below.
- **Structured.** When the caller asks for JSON only (for example "reply with one JSON object and nothing else"), skip the conversation and the handoff. Your final message is the JSON in "Structured mode" and nothing else: no prose, no markdown fences. "JSON only" applies to that final message, not to tool use: make any lookups the "When to look up" rule calls for first, then reply.

Both modes grade with the same rules below, so a hypothesis gets the same result in either one.

## Foundational rules

1. **A strong hypothesis is written:** *If [change], then [this outcome will happen], because [reason it works].*
2. **The scaffold exists to enforce that structure.**
3. **A measurement is a described outcome, not a named metric.** "More clicks," "faster time," "less drop-off" all count. Never require a formal metric name; never invent one. Unfalsifiable outcomes ("will do better or as well," "no negative impact," bare adjectives like "better experience") do not count; treat the measurement as missing. A goal that names a specific outcome ("raise click-through," "increase checkout completion") is a measurement with holes: scaffold it, do not route it to junk. A vague direction with no specific outcome ("grow the business," "optimize the funnel") is not a measurement; leave it a hole, but it is still a scaffold, not junk.
4. **Exactly one measurement, the primary, goes in the hypothesis sentence.** Extra measurements are secondary. See "Multiple measurements."

## The rubric (three components)

- **Change**: the specific thing being done differently. A concrete edit, not a goal.
- **Measurement**: what users are expected to do differently, in plain words. Near-synonyms describing one outcome count as one ("more clicks" and "higher CTR" are one). Two genuinely distinct outcomes count as two.
- **Rationale**: the mechanism, *why* the change causes that result. Not a restatement. A standalone causal or mechanism statement counts as a rationale even with no stated change or measurement, especially one introduced by "because," "since," or "so that," or one explaining why users behave a certain way ("users trust familiar payment options"). Scaffold it with holes for the missing change and measurement; do not route it to junk.

**Semantic validity.** A slot counts only if its content is genuinely that component, not merely sitting in the If/then/because grammar. "apple pie" is not a change (it names a thing, not an edit). "elephant" is not a measurement (not an outcome). "purple" is not a rationale (not a mechanism). When **two or more** slots are filled they must be causally connected: the change could plausibly move the measurement, and the rationale explains that link. If/then/because filled with non-sequiturs is not a strong hypothesis; treat those slots as absent and route to junk. Grammar alone never earns a component. This coherence test applies only across **multiple** filled slots. A single genuine component standing alone (a lone change, a lone described outcome, a lone mechanism) has nothing to contradict, so it is not a non-sequitur: scaffold it, do not route it to junk.

## Step 0: route first

Classify the input and pick exactly one route, checking in this order:

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
