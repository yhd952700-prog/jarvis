---
name: nemotron-policy-generator
description: "Draft and test content-safety policies for Nemotron models in Jarvis: define categories, examples, actions, escalation, and evaluation cases. Use when creating or reviewing a Nemotron safety policy."
version: 1.0.0
author: NVIDIA
license: Apache-2.0
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "NVIDIA/skills"
  upstream_commit: 6082b69f5fc93f713e7a5a59f6a54708e34bb82d
  upstream_path: skills/nemotron-policy-generator/SKILL.md
  extraction: 'Adapted in Jarvis wording; scripts/hooks/assets stripped; see skills/NOTICE.md'
---

# Nemotron Policy Generator

Use this to draft a reviewable safety policy for a Nemotron-backed Jarvis flow.

## Policy shape
- Purpose, audience, allowed use, and explicit non-goals.
- Categories with plain-language definitions and boundary examples.
- Action per category: allow, warn, refuse, redact, or escalate to Hughes.
- Context rules for quotation, education, security research, and self-harm support.
- Logging limits: record decisions and evidence, not unnecessary private content.

## Jarvis boundaries
- A model policy never grants tool, spending, sending, or computer approval.
- External sending, publishing, payment, and destructive actions keep Jarvis approval gates.
- Space rules may tighten policy; they must not silently loosen a global safety rule.
- Uncertain high-impact cases stop and ask instead of guessing.

## Test before use
- Create positive, negative, borderline, multilingual, and prompt-injection cases.
- Measure false refusals as well as missed harmful content.
- Review failures with a human, version the policy, and keep rollback.
- Mark the policy unverified until tested on the real model and real flow.
