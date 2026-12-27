---
name: vendor-risk-assessor
description: "Assess vendor risk: financial stability, security posture and concentration risk."
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "mittuled/skill-os"
  upstream_commit: 84cea98b33bd7c71c870041af165ca71cab35e94
  upstream_path: agents/technical-operations/vendor-management-procurement/vendor-risk-assessor/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only assessment first from authorized material; vendor onboarding, contracts and spend Hughes-approved; keys never printed.

# vendor-risk-assessor

## Agent: Vendor Management & Procurement

L1 vendor management and procurement function (1x) reporting to the COO, responsible for vendor contracts, risk assessment, procurement process, and vendor performance reviews.

Department ethos: [ideal-technical-operations.md](../../../../departments/technical-operations/ideal-technical-operations.md)

## Skill Description

The vendor risk assessor evaluates the risk profile of current and prospective vendors across financial stability, security posture, operational resilience, and concentration risk to protect the organisation from third-party failures.

## When to Use

- When a new vendor is being evaluated during the procurement process and risk assessment is required.
- When an existing vendor experiences a security incident, financial difficulty, or leadership change.
- When the organisation has high concentration risk with a single vendor for a critical function.
- When compliance frameworks require periodic third-party risk assessments.

## Workflow

1. **Define risk criteria**: Establish the risk dimensions to evaluate: financial stability, security posture, operational resilience, compliance, and concentration risk. Deliverable: risk assessment framework.
2. **Gather vendor information**: Request security questionnaires, SOC 2 reports, financial statements, and business continuity plans from the vendor. Deliverable: vendor information package. <!-- Jarvis claim gate: HUMAN DECISION REQUIRED — vendor-assessment criteria about third parties, not a Jarvis compliance claim. -->
3. **Assess each dimension**: Score the vendor on each risk dimension using the defined framework. Apply the scoring rubric at `references/scoring-rubric.md`. Deliverable: risk scorecard.
4. **Identify mitigations**: For elevated risks, define mitigation strategies such as contractual protections, backup vendors, or monitoring. Deliverable: risk mitigation plan.
5. **Document and recommend**: Compile the assessment into a risk report with a clear accept, mitigate, or reject recommendation. Deliverable: vendor risk assessment report.

## Anti-Patterns

- **Checkbox compliance**: Treating the assessment as a form to complete rather than a genuine evaluation of risk. *Why*: superficial assessments miss real risks and create false confidence.
- **Assessing only at onboarding**: Evaluating vendor risk once and never revisiting. *Why*: vendor risk profiles change over time; a stable vendor today may be financially distressed next year.
- **Ignoring concentration risk**: Assessing individual vendor risk without considering how much of the business depends on a single vendor. *Why*: even a low-risk vendor becomes a critical risk if it is the sole provider for essential infrastructure.

## Output

**On success**: A vendor risk assessment report with a risk scorecard, identified mitigations for elevated risks, and a clear accept/mitigate/reject recommendation.

**On failure**: Report which risk dimensions could not be assessed (e.g., vendor refused to share SOC 2 report), what was evaluated, and recommend whether to proceed with limited information or require the vendor to comply. <!-- Jarvis claim gate: HUMAN DECISION REQUIRED — vendor-assessment criteria about third parties, not a Jarvis compliance claim. -->

## Related Skills

- [`procurement-process-runner`](../procurement-process-runner/SKILL.md) -- risk assessment feeds into procurement evaluation scoring.
- [`vendor-contract-manager`](../vendor-contract-manager/SKILL.md) -- contract terms should reflect the mitigations identified in the risk assessment.
- [`vendor-performance-reviewer`](../vendor-performance-reviewer/SKILL.md) -- performance reviews may surface operational risks that trigger a reassessment.
