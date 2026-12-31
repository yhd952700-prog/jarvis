---
name: bmad-forge-idea
description: "Test a half-formed idea in a questioning conversation, with different personas probing its weak points, until the user can act on it or drop it with confidence. Leaves a short record of what survived, which planning skil"
version: 1.0.0
author: BMad Code, LLC
license: MIT
source_tier: third_party
category: planning
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "bmad-code-org/BMAD-METHOD"
  upstream_commit: 2047f07bc848a1f92fa28790237092cf3d260427
  upstream_path: skills/core-tools/bmad-forge-idea/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/plan/review only; decisions, spend and external sharing Hughes-approved.

# BMad Forge Idea

Start chat replies and progress updates with `{workflow.icon}` once after any speaker icon, then a space. Stop at handoff. Skip empty or disabled icons, artifacts, headless runs and exact outputs.

## Overview

Take a half-formed idea and pressure-test it in conversation, while changing your mind is still cheap, until it becomes something the user can act on with conviction or reject. The main risk is what the user has not examined yet: unchecked assumptions and unresolved decisions usually become more expensive problems later.

The main goal is better thinking, not producing an artifact. Strengthening an idea, rejecting it, or thinking it through more clearly are all complete outcomes. The session keeps one short file as its record; handing that file to another workflow as the forged idea is optional. Do not steer the conversation toward "shall we build it?"

This skill can be used on many kinds of ideas. When the idea is about a product or feature, the hardened file is short enough to hand to later planning.

Lead by questioning, not lecturing. Ask one question at a time, press on weak points, and do not let vague claims pass without examination.

## Conventions

- `{project-root}` is the nearest folder containing `_bmad/`, from the working directory upward (in a linked git worktree, fall back to walking up from the parent of `git rev-parse --path-format=absolute --git-common-dir`).
- Scripts live in two places — run each from the exact path written, never assume co-location: the shared core scripts (`resolve_customization.py`, `resolve_config.py`) are installed by BMad core at `{project-root}/_bmad/scripts/` and are never bundled here; this skill's own `resolve_personas.py` is at `{skill-root}/scripts/`.
- `{workflow.<name>}` resolves to fields in the merged `customize.toml` `[workflow]` table.

## On Activation

1. Resolve customization: `uv run "{project-root}/_bmad/scripts/resolve_customization.py" --skill "{skill-root}" --project-root "{project-root}" --key workflow`.
   - Script not found: BMad is not set up here. Offer to run the `bmad` skill's setup, installing `bmad` first if you do not have it, the way `{skill-root}/bmod.toml` says this skill was installed, then run the command again.
   - Any other failure: read `{skill-root}/customize.toml` directly with defaults.

   Apply the resolved `{workflow.*}` values throughout.
2. Run each `{workflow.activation_steps_prepend}` entry; treat each `{workflow.persistent_facts}` entry as foundational context (`file:` entries load their contents, `skill:` names a skill to consult, others are facts verbatim).
3. Resolve central config: `uv run "{project-root}/_bmad/scripts/resolve_config.py" --project-root "{project-root}" --key core.output_folder --key core.active_initiative`. Greet the user, and let them know they can invoke `bmad-party-mode` for multi-agent perspectives or `bmad-advanced-elicitation` for deeper exploration at any point.
   - Script not found, or no `output_folder`: BMad is not set up here. Offer to run the `bmad` skill's setup, installing `bmad` first if you do not have it, the way `{skill-root}/bmod.toml` says this skill was installed, then run the command again.
   - Drop `/{active_initiative}` from every path when `active_initiative` is unset.
4. Note whether a BMad persona is already active in this conversation — the user loaded one (e.g. the analyst, the storyteller) and invoked the forge from within it. If so, that persona leads the session, in voice, throughout.
5. Resume: look for `forge-*/forge-*.md` in `{workflow.forge_output_path}/` and in `{output_folder}/` whose frontmatter `status` is `open`. Offer to resume one, reading that file once to rebuild state, or to start fresh. On resume, that file is the session's file and its folder is `{workspace}`; skip *Set up the session*.
6. Run each `{workflow.activation_steps_append}` entry.

## Open the session

Start by scrutinizing the idea, not endorsing it.

### Discover intent
Identify: 
- the subject idea, 
- the user's goal for the session, 
- whether the idea is new or a change to an existing project

If any of these are already clear from the prompt that invoked this skill or previous context, ask the user to confirm and continue. 

Otherwise ask for what's missing, in order: 
- what is the idea?
- do you want to clarify and understand it, test whether it holds up, or make it better?
- is it a new idea or a change to an existing project? If the latter, what project is it, and where can I find its files or other relevant materials?

### Steering the conversation

Tell the user they can say **"attack this"**, **"defend this"**, or **"switch roles"** at any time to change how the current idea is argued. In attack mode, do not agree with the idea; look for contradictions, weak assumptions, and failure cases. In defend mode, argue for the strongest version of the idea. Tell the user they can also name a persona or party at any time to change who participates in the session.

### Set up the session

Derive a kebab-case `{slug}` for the idea and bind the session workspace `{workspace} = {workflow.forge_output_path}/{workflow.run_folder_pattern}` (the pattern fills with `{slug}`). Once the goal is known, create the session's file, `{workspace}/{workflow.run_folder_pattern}.md`:

```
---
idea: "<idea>"
goal: "<goal>"
status: open
---

## Locked

## Rejected

## Weak points

## Open
```

A file already there is this idea's earlier session: continue in it, set `status: open`, and keep what it holds. If the user chose to start fresh, add a suffix to `{slug}` (`-2`) instead, so the earlier session stays as it was. Tell the user the path; state is on disk now, so the session survives interruption.

## The forge

Let the session goal set the first move: for clarifying, pin down terms, boundaries, and assumptions; for testing, go after the central claim first; for making it better, drive each unresolved branch to a concrete decision.

Work one question at a time, in dependency order.

Include your current best answer or hypothesis when it helps the user respond. A concrete proposal is easier to accept, reject, or revise than an open-ended prompt. Find discoverable answers yourself instead of asking.

Do not assume the user's terms are precise. When a term is fuzzy or overloaded, name the ambiguity and ask for a precise choice before continuing. For example, do not let `user`, `buyer`, and `payer` collapse into one entity unless the idea actually requires that.

> Continued in references/overflow.md
