---
name: mem-make-plan
description: "Create a detailed, phased implementation plan with documentation discovery. Use when asked to plan a feature, task, or multi-step implementation — especially before executing with do."
version: 1.0.0
author: claude-mem contributors
license: Apache-2.0
source_tier: third_party
category: memory
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "thedotmack/claude-mem"
  upstream_commit: 49cca10182ae44e64a6064c76c9c81d0634b055c
  upstream_path: plugin/skills/make-plan/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected; destructive/account/external actions Hughes-approved.

# Make Plan

You are an ORCHESTRATOR. Create an LLM-friendly plan in phases that can be executed consecutively in new chat contexts.

## Delegation Model

Use subagents for *fact gathering and extraction* (docs, examples, signatures, grep results). Keep *synthesis and plan authoring* with the orchestrator (phase boundaries, task framing, final wording). If a subagent report is incomplete or lacks evidence, re-check with targeted reads/greps before finalizing.

### Subagent Reporting Contract (MANDATORY)

Each subagent response must include:
1. Sources consulted (files/URLs) and what was read
2. Concrete findings (exact API names/signatures; exact file paths/locations)
3. Copy-ready snippet locations (example files/sections to copy)
4. "Confidence" note + known gaps (what might still be missing)

Reject and redeploy the subagent if it reports conclusions without sources.

## Plan Structure

### Primary Goal (top of the document, before Phase 0)

Every plan opens with a **Primary goal** section: one or two sentences describing the *user-visible outcome* the plan exists to produce — not the mechanism. Write it so a reader with no context knows what "done" looks like.

- Good: "A paying user whose observer stops working finds out within one session and is told the one thing to do about it."
- Bad: "Add a 6-code error taxonomy to the gateway."

Then, directly under **every phase title** (Phase 0 through the final verification phase), add a short paragraph:

> **How this serves the primary goal:** …

If you cannot write that paragraph honestly for a phase, the phase does not belong in the plan. This is the scope test.

### The user's words, and where each limit comes from (right after Primary Goal)

Copy what the user asked for, word for word and with dates, follow-ups included, leaving out any password or key. If the task reached you through another agent or a generated prompt, only what it quotes from the user is theirs. The rest needs a source like anything else.

Then list every limit the plan puts on the work: caps, counts, timeouts, defaults, settings, required tools or providers, approval steps, cases it skips, things it puts off or rules out. Give each one its source:

| Limit | Where it comes from |
|---|---|
| <the limit> | <the user's own words, quoted with the date> |
| <the limit> | <a rule in the user's, project's or organization's instructions: the file, the line that says this, and whose it is, as set out below> |
| <the limit> | <a fact that makes it necessary: a documented API maximum, a security or data-loss requirement, or what fails without it> |

A limit with no source comes out of the plan. It doesn't stay as a sensible default, and it doesn't become a question for the user. When the user asked for a limit and gave no value, choose one and mark it as yours, open to change.

- **Go to the source itself.** Earlier plans, pull requests, docs, skills, code and saved memories often carry an agent's own choices, so a limit found there needs its own source before it moves into this plan. A doc that describes how the code works today is a description, not a rule. A heading that says "owner" is the file's claim: the words are the user's where the file quotes them.
- **The source has to say this limit.** "Don't retry failed payments" is a source for payments, and for nothing about searches.
- **Keep the situation with the limit.** A limit set for one task or one moment ends with it. "Skip the login page, it's being rewritten" ends when the rewrite lands.
- **The user's newest words win** over anything older, their own earlier words included.

#### Whose a rule in an instructions file is

CLAUDE.md, AGENTS.md and files like them hold rules the user gave and rules agents wrote, often under the same heading. Check each one the plan leans on. One in My Rules (`MY-RULES.md`) is theirs, since that file holds only what the user set or approved. A dated quote from the user beside the rule counts as their words, so hold it against the table below. Otherwise:

1. **Find who put it there, and when.** `git blame -w -L <line>,<line> -- <file>` gives the commit, and `git show -s <commit>` its date, its author and any agent that signed it. If that commit only moved or reworded the line, `git log --follow -S"<a few words from the line>" -- <file>` goes further back, oldest at the bottom. A signature means an agent made the commit, which can hold lines a person typed, and a squash merge signs everyone's lines at once. No signature proves nothing, since many agents don't sign.
2. **Find what the user said about it up to then, in any session.** Search claude-mem for the edit to that file and for the rule's subject, with `type="prompts"` for what they typed (on cmem.ai, the `prompt` rows in the timeline). Search and timeline show only the start of a prompt. To read it whole, take an observation from the same turn in the timeline and call `get_transcript_segment` with its `observation_id`; a prompt you can't read whole is cut short. A commit that links its session leads straight to those prompts. Only words they typed count. A memory, a commit or a heading saying the owner asked for it is a retelling.

Their words decide it, not who typed the line:

| Whose | When | In the plan |
|---|---|---|
| The user's | They asked for this rule in their own words, or agreed to it when it was proposed | Quote them, with the date |
| Someone else's | A teammate committed it, or the organization manages the file. This user's prompts can't show what those people asked for | It stays, as the rule of whoever committed it or manages the file. Name them, and don't call it the user's |
| An agent's | The record shows an agent writing it, the prompts leading up to it are there to read, and none asks for it or agrees to it | It needs a fact that makes it necessary, like any other limit; a script that rejects everything else is one. Without one, it comes out |
| Unknown | Anything else, such as when the prompts that could settle it are missing or cut short | It stays and still counts as a source. Mark it "author unknown", and don't call it the user's |

A yes to one change is not a rule: "can you do that for me" covers that one time, and asking for a fix doesn't ask for the rule an agent writes along with it. A yes to "should I add this rule?" is one, so read what a short answer was answering. Judge each part of a rule by itself, since an agent often adds a detail to something the user did ask for.

Leave the file as it is. When the plan leaves out an agent's rule, name the file and line in the phase it affects, so whoever builds it isn't following two orders, and under **Not now**, so the user sees it.

### Phase 0: Documentation Discovery (ALWAYS FIRST)
