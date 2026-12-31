---
name: master-agreement-generator
description: "Generate review drafts of counterparty master agreements from one template plus a JSON spec, with role-selected clauses and a Schedule A workflow limited to the executed agreement's notice authority. Use when you need reproducible drafting and separately reviewed execution preparation."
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
  upstream_path: skills/master-agreement-generator/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Master Agreement Generator

One master template, one small spec per counterparty, one draft build step.
The generator always labels output **DRAFT**, including documents generated
from a completed template. A successful conversion proves artifact generation,
not legal completeness, authority to contract, or readiness to send or sign.
An executed agreement may permit designated opportunities to be added by notice;
that authority must be established before using the Schedule A workflow.

## When to Use

- You issue a framework agreement (NDA, referral or sourcing fee,
  non-circumvention, master services) to many counterparties with the same
  terms and a few party-specific fields.
- Deals are added over time and re-papering each one is the bottleneck.
- Documents must be reproducible from tracked source, diffable, and free of
  hand edits.
- Signature fields are placed by automation and need a stable page layout.


Continued in references/overflow.md.
