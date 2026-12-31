---
name: nemotron-customize
description: "Plan Nemotron model customization in Jarvis: choose hosted or local route, prepare data, train or adapt, evaluate, convert, and deploy with evidence. Use when customizing a Nemotron model or deciding whether customization is worth it."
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
  upstream_path: skills/nemotron-customize/SKILL.md
  extraction: 'Adapted in Jarvis wording; scripts/hooks/assets stripped; see skills/NOTICE.md'
---

# Nemotron Customize

Use this when a Nemotron model needs adaptation for a Jarvis Space or task.

## Decide first
- State the task, quality bar, latency, cost ceiling, data sensitivity, and target hardware.
- Prefer prompting, retrieval, or a smaller hosted model before training.
- Keep each Space's data, checkpoints, credentials, and evaluation sets isolated.
- Never train on data without rights and a recorded source.

## Pipeline
1. Baseline the unmodified model on a frozen evaluation set.
2. Curate and deduplicate training data; remove secrets and personal data.
3. Choose the lightest adaptation that can meet the bar.
4. Train in an isolated environment with pinned versions and recorded seeds.
5. Evaluate quality, safety, tool use, latency, and cost against the baseline.
6. Convert or quantize only after evaluation; re-evaluate the converted artifact.
7. Register the model as unverified until a real connection and task test pass.
8. Keep rollback to the previous model; never overwrite the only working copy.

## Evidence
Report dataset provenance, hardware, versions, evaluation deltas, failure cases,
artifact hashes, and what remains unverified. A training run finishing is not
proof the model is better or safe to deploy.
