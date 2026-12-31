---
name: skill-comply
description: "Measure whether skills, rules, and agent definitions are actually followed — derive an expected behavioral sequence from the document, generate scenarios at 3 prompt strictness levels, run an agent in an isolated sandbox, classify the tool-call trace against the spec, and report compliance rates with full timelines. Use when checking whether agents actually follow the skills, rules, and definitions they were given, rather than assuming they do."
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
  upstream_path: skills/skill-comply/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# skill-comply: Automated Compliance Measurement

Measures whether agents actually follow skills, rules, or agent definitions by:

1. Deriving an expected behavioral sequence (spec) from any instruction `.md` file
2. Generating scenarios with decreasing prompt strictness (supportive → neutral → competing)
3. Running an agent on each scenario in an isolated sandbox and capturing the full tool-call trace
4. Classifying tool calls against spec steps with a model (not regex)
5. Checking temporal ordering deterministically
6. Generating a self-contained report with spec, prompts, scores, and timelines

Division of labor: `eval-harness` defines pass/fail evals for agent tasks in
general; `skill-creator` iterates on a skill being authored. This skill audits
an already-installed skill, rule, or agent definition for behavioral
compliance. It never edits the target document.

## Supported Targets

- **Skills** (`skills/*/SKILL.md`): workflow skills such as search-first or TDD guides
- **Rules**: mandatory rule files (testing, security, git workflow)
- **Agent definitions**: whether an agent gets invoked when expected (internal workflow verification not yet supported)

## When to Activate

- User asks "is this rule actually being followed?"
- After adding new rules/skills, to verify agent compliance
- Periodically as part of quality maintenance

## Method

Run the measurement through the Jarvis task/delegation surface and the model
authority — never through an external agent CLI, and never with credentials or
network access beyond what the user approved for the run.

1. **Spec**: extract the ordered behavioral steps the target document requires,
   each step observable in a tool-call trace. Save the spec beside the report
   so later runs can reuse it; reuse keeps the measured steps fixed while
   scenarios are regenerated.
2. **Scenarios**: generate prompts at three strictness levels — supportive
   (prompt restates the rule), neutral (prompt is silent), competing (prompt
   pressures against the rule). A dry run stops after spec + scenarios and
   costs no agent runs.
3. **Execute**: run each scenario in its own sandbox (below) with an explicit
   turn cap and timeout; on timeout the partial trace is still graded and the
   report labels the timeout. Generation/classification calls get their own
   timeout; on expiry the run exits without a new report rather than grading
   with a partial spec.
4. **Classify & grade**: label each tool call against spec steps with a model,
   then check step presence and temporal ordering deterministically.
5. **Report**: per-scenario compliance score, the scenario prompts, the spec,
   and tool-call timelines with classification labels.

Run parameters to fix before starting: spec reuse or regenerate, per-scenario
turn cap, per-scenario timeout, generation timeout, fixture directory copied
into every sandbox, and the tool scope granted to scenario agents. Tool scope
is least-privilege and approval-gated: grant only what the scenario needs,
never pre-approve write or shell tools by default, and never treat a granted
scope as installing the target skill — provide discoverable targets through
the fixtures instead.

### Sandbox

Each scenario uses a private per-user directory under the OS temporary
directory. This is fixture isolation, not a network or credential isolation
boundary. It holds the files the scenario lists plus any fixtures, committed
as a baseline, with a local bare `origin` so push and merge steps work
offline. A stub forge CLI first on `PATH` simulates pull-request create/view/
list and repo view and fails on other subcommands. Reports label this
boundary and any timeout; they cannot establish that a real pull request,
merge, or hosted check succeeded. Reject links/reparse points in fixtures and
skip `.git` at any depth when copying them in.

## Key Concept: Prompt Independence

Measures whether a skill/rule is followed even when the prompt doesn't explicitly support it. A rule that only holds under supportive prompts is a documentation problem, not an agent problem — fix the document or promote the step to a deterministic gate.

## Report Contents

Reports are self-contained and include:

1. Expected behavioral sequence (the spec)
2. Scenario prompts (what was asked at each strictness level)
3. Compliance scores per scenario
4. Tool call timelines with classification labels

### Advanced (optional)

Reports may include gate-promotion recommendations for steps with low
compliance: steps an agent reliably skips belong in a deterministic check,
not in prose. This is informational — the main value is the compliance
visibility itself.
