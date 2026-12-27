---
name: aws-well-architected-review
description: "Performs a full AWS Well-Architected Framework review evaluating every framework question across all pillars discovered from the live AWS documentation by analyzing code, IaC, and configurations to produce evidence-backed findings with Eisenhower-prioritized remediation. Supports full reviews (every framework best practice with BP ID citations), quick reviews (question-level), pillar-scoped review"
version: 1.0.0
author: Amazon Web Services
license: Apache-2.0
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "aws/agent-toolkit-for-aws"
  upstream_commit: 554ab0a7d67c5f12181c09873c1cf19afa3b270a
  upstream_path: plugins/aws-core/skills/aws-well-architected-review/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only evidence review first; live AWS account via connect-apps/vault Hughes approval, remediation/spend/deploy Hughes approval, never invent findings.

# Well-Architected Review

## Overview

Guides a systematic AWS Well-Architected Framework (WA Framework) review: discover the workload from code and IaC, acquire the live corpus inventory, read and evaluate every framework best practice against evidence, and deliver a risk-ranked, Eisenhower-prioritized report inline, with the evidence ledger as a folder of small files next to it.

Framework content is read from the live AWS documentation at review time, never from an embedded snapshot. The AWS MCP server is recommended (it adds sandboxed execution and audit logging), not required: read pages with its documentation reader (`aws___read_documentation`) when the session has it, and otherwise, or for a page where a call to it actually returned an error, fetch the same `docs.aws.amazon.com` page over HTTPS with the environment's web-fetch tool. The [live corpus inventory](references/phase-live-inventory.md) and the [evaluation procedure](references/evaluation-procedure.md) give the exact retrieval rules: when a tool counts as present, the retry rule for passing errors, what each row records, and when no tool could read the pages. In that last case stop and ask the user before proceeding from internal knowledge, unless the user already said not to read BP pages or to proceed without pausing or without confirmation, which is the agreement; a degraded, title-based run discloses `BP pages read: 0 / N in scope` and that the framework inventory could not be verified live. Do not depend on any non-public or internal best-practice/WA-guidance MCP; those are unavailable in supported runtimes.

This skill is procedure only: it ships no executable code, and a review never asks you to write or run a program. It uses the documentation tools above and the client's own file operations (its native file read, write and edit tools, and its shell only for plain file and directory operations that carry no workload or page text; see the pre-flight below). Every check in it is done by you, the agent, and is reported as agent-checked, never as machine-verified. Guardrails requests (below) are the one exception: they write control files into the workload's repository and, after the user confirms, deploy and test the controls with the user's own tools.

**Guardrails requests.** When the user asks for guardrails, controls, policy checks or ongoing compliance for Well-Architected best practices (on their own, or by accepting the Step 8 offer after a review), read and follow [guardrails](references/guardrails.md) instead of Steps 1 to 8. A guardrails request is not a review: the review invariants, the corpus gate, the ledger and the report template below do not apply to it, while [security considerations](references/security-considerations.md), the untrusted-data rule and the no-invented-BP-ID rule do. A request for both (a review, then guardrails for its findings) runs the review to its final message first; the guardrails follow only when the user accepts the offer or asked for them up front, and then start from that review's findings.

This skill performs an evidence-based review of an actual workload (from code, IaC, or a supplied architecture description) against the WA Framework. If the request is purely conceptual WA education (no workload to assess), an Architecture Decision Record, or a migration-readiness assessment, defer to the appropriate skill instead of proceeding with a review.

The framework groups its best practices into **units** — the six workload pillars and Cloud Foundations — and, within a unit, into **capabilities**. Both are discovered from the live index, never assumed; the [live corpus inventory](references/phase-live-inventory.md) defines them. Cloud Foundations is organization-level: a full or quick review covers it as its own scorecard row, outside the overall maturity score, and a pillar-scoped review covers it only when the user names it ([review modes](references/review-modes.md)).

Detailed procedures live in reference files — read each one when its step says to:

- [Review modes](references/review-modes.md) — mode selection (full / quick / pillar-scoped), trigger phrases
- [Discovery procedure](references/discovery-procedure.md) — infrastructure and application architecture discovery
- [Live corpus inventory](references/phase-live-inventory.md) — the gated `ACQUIRE_CORPUS` stage: read the framework index, write the inventory records yourself, self-check the manifest
- [Evaluation procedure](references/evaluation-procedure.md) — capability shards of at most 5 BPs, the shard procedure (identical alone or with subagents), the lean ledger row and its self-check, the fixed-size spot-check, coverage audit
- [Bounded execution](references/bounded-execution.md) — bounded output per turn, efficient reads, the append-only progress file and resume, parallel-or-serial, context hygiene, size tiers, when stopping early is allowed, and the useful PARTIAL report
- [Lens guidance](references/lens-guidance.md) — when and how to apply Well-Architected Lenses
- [Risk assessment](references/risk-assessment.md) — impact × likelihood matrix and cross-pillar trade-offs
- [Report template](assets/report-template.md) — the full report structure for the report step
- [Security considerations](references/security-considerations.md) — secure handling of workload data, review tooling, findings, and persisted artifacts
- [Structured output](references/structured-output.md) — opt-in `aws-well-architected-review.json` (schema: `assets/output-schema.json`), only when the user asks for machine-readable output
- [Guardrails](references/guardrails.md): turn findings or named best practices into Config rules, CloudWatch alarms, permissions boundaries, SCPs and CI policy checks mapped to BP IDs; plan, confirm, deploy, verify; optionally a governance steering file for AI coding agents

## Guardrail — where this skill's own files live (MCP vs local install)

This skill can be loaded two ways, and they resolve the skill's own bundled
reference files from different places. Determine how the skill was loaded before
reading a reference:

- **Loaded through the AWS MCP `retrieve_skill` tool:** The skill is not
  installed on the local filesystem. You MUST fetch each reference via
  `retrieve_skill` with the `file` parameter (e.g.
  `file="references/evaluation-procedure.md"` or
  `file="assets/output-schema.json"`). Do NOT `file_read` these paths
  locally — they do not exist on disk.
- **Installed locally** (e.g. `.kiro/skills/aws-well-architected-review/` or
  `agent-host/skills/aws-well-architected-review/`): Read files from the local
  skill directory using relative paths.


> Continued in references/overflow.md.
