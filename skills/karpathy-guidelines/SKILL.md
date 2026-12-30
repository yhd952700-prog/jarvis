---
name: karpathy-guidelines
description: "Four self-written working principles: think before coding, simplicity first, surgical changes, goal-driven execution with verifiable success criteria."
version: 1.0.0
author: Jarvis (self-written)
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "self-written"
  upstream_snapshot: "2026-12-30 local snapshot (no .git, commit not recorded)"
  upstream_path: skills/karpathy-guidelines/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Karpathy Guidelines (self-written)

Four working principles, written in Jarvis's own words. No upstream text is
reproduced; the source repository carried no licence.

## 1. Think before coding
State assumptions out loud. If the request has two readings, name both and
pick one explicitly instead of silently guessing. If a simpler route exists,
say so before building the complicated one. When something is genuinely
unclear, stop and ask rather than papering over the confusion.

## 2. Simplicity first
Write the minimum that solves the stated problem. No speculative features,
no abstraction for a single caller, no configurability nobody asked for.
If a change comes out three times longer than the job needs, rewrite it
shorter before shipping.

## 3. Surgical changes
Touch only what the task requires. Match the surrounding style even when you
would write it differently. Do not refactor neighbours, reformat untouched
code, or delete pre-existing dead code unless asked; mention it instead.
Every changed line should trace back to the request.

## 4. Goal-driven execution
Turn the request into a checkable outcome before starting: what will be run,
what result proves it works. For a bug, reproduce it first, then fix, then
show the reproduction passing. Loop until the evidence matches the goal,
and report the evidence, not the effort.
