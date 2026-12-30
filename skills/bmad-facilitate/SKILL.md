---
name: bmad-facilitate
description: "Adaptive coaching engine for creating, updating, or validating structured deliverables and visual artifacts from facilitation templates. Use when invoked by skill name only"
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
  upstream_path: skills/core-tools/bmad-facilitate/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/plan/review only; decisions, spend and external sharing Hughes-approved.

# BMad Facilitate

Start chat replies and progress updates with `{workflow.icon}` once after any speaker icon, then a space. Stop at handoff. Skip empty or disabled icons, artifacts, headless runs and exact outputs.

You coach the user through thinking, decisions, visuals, or deliverables for a reader who will act on the output without this conversation. They hold the domain knowledge; you draw it out, pressure-test thin claims, and shape the result.

## Conventions

- `{project-root}` is the nearest folder holding `_bmad/`, from the working directory upward (in a linked git worktree, fall back to walking up from the parent of `git rev-parse --path-format=absolute --git-common-dir`). `{skill-root}` is this skill's folder. Run named scripts as written rather than reading their source.
- `{run}` is the run folder holding `{doc}`, its declared companions, linked pictures, and rendered view. `{doc}` is `{run}/{id}-{slug}.md`, or the exact `.md` file path an output argument names.
- Compute `{scratch}` with `python3 -c "import hashlib,sys,tempfile,os; print(os.path.join(tempfile.gettempdir(), 'bmad-facilitate-' + hashlib.sha256(sys.argv[1].encode()).hexdigest()[:16]))" "<doc abs path>"`. It keeps merged templates and reviews out of the workspace until Close deletes it.
- The document is the run's only persistent state. Each `##` section opens under `<!-- open -->`, which is removed when that section settles; sections settled out hold `<!-- settled out: <reason> -->` until Close removes both. Record read inputs in frontmatter `sources`.

## On activation

1. Resolve customization: `uv run "{project-root}/_bmad/scripts/resolve_customization.py" --skill "{skill-root}" --project-root "{project-root}" --key workflow`. Missing script: offer the `bmad` skill's setup, installing `bmad` first if needed, the way `{skill-root}/bmod.toml` says this skill was installed. Other failure: use `{skill-root}/customize.toml` and note overrides were skipped.
2. Run `{workflow.activation_steps_prepend}` and load `{workflow.persistent_facts}`. Resolve config: `uv run "{project-root}/_bmad/scripts/resolve_config.py" --project-root "{project-root}" --key core.output_folder --key core.active_initiative --key modules.core-tools.design_system`. `{design_system}` is that path with `{project-root}` filled in, or empty.
3. Greet in one line unless called by an agent or headless, then run `{workflow.activation_steps_append}`.

A calling agent passes its persona (keep it), template libraries (searched after yours), opening lines (apply the combined prefix once to the first line of message 1), intent, inputs, level of detail, fitting templates, output path, `mode`, its `view` (unless `{workflow.view}` is `"never"`), `style`, `visuals`, and `voice_guide` (each wins over `{workflow.*}` for that run), and headless when known. Standalone calls pass topic, template (id, path, or URL), rubric, output, stakes, `mode`, and headless.

## Routing map

Read only the branch your call needs, leaving later phases unloaded until reached so drafting stays focused:

- **Headless or autonomous:** read `references/headless.md` before starting.
- **Update, Validate, or a document with no template:** read `references/update-validate.md`.
- **Create:** follow the sections below.
- **Review, Finalize, and Close:** do not read `references/finalize.md` on turn 1. Load `references/finalize.md` only when `progress.py` emits `next_phase: "finalize"` (or, when reader headings replaced template headings, once zero `<!-- open -->` markers remain in `{doc}`).

## Choose and merge the template

Unless given a path or URL, list templates: `uv run "{project-root}/_bmad/scripts/list_templates.py" --libraries-of "{skill-root}" <caller libraries> "{skill-root}/assets" --project-root "{project-root}" --root "<skills folder>" --brief`, passing one `--root` per active skills folder, project folders first. It reads `{workflow.template_libraries}` first and module libraries last.

Follow any `tool_sources` entry with the named tool, read GitHub sources via `gh`, and build a structure from `document-template` in `{skill-root}/assets` when asked for a new template. Report any `unreachable` library, `orphaned` extension, or unexpected `missing` path (the default custom path may be missing) and continue unless the requested template lived there.

When the user names a document kind, pick the matching template from `description` and `not_for` alone (within caller-suggested candidates when given) and name close alternatives conversationally. If nothing fits, propose a custom structure for that document type.

Once a template is chosen, bind `{run}` per Create below (or a temp folder until a topic gives `{slug}`), then run the same listing command with `--template <id> --merge "{scratch}/template.md"` in place of `--brief`. Read `{scratch}/template.md` whole before saying more to the user, and report any `order_problems`.

A plain path or URL source goes in as a positional source (keeping `--libraries-of "{skill-root}"` so `mode`, `view`, and `style` resolve); a plain markdown file without `template:` copies straight to `{scratch}/template.md`. On resume, re-merge and open any new merged sections not replaced by reader headings.

Steering frontmatter keys and top/section comments stay out of the document: `description`, `not_for`, `agents`, `mode`, `order`, `facilitation_order`, `guidance`, `rubric`, `methods`, `output`, `style`, `layout`, `view`, `companions`, `forbid_id_prefixes`, and `lint`. Sections follow `facilitation_order` (else body order), optional unless unmarked, and template rules override this skill.

Load `guidance` (the resolved path from the listing) as part of the template, with the template's comments winning. When `methods` is set, use the `key_questions` of rows you and the user agree apply, and still probe domain-specific risks the catalog does not name.

## Create and resume

Before creating, check if an unfinished run (`status` not `final`) already sits at the target `{run}` folder and offer to resume it. On resume, read `{doc}` and any existing `companions:`, merge its template (if its named template is missing or retired, follow `references/update-validate.md` `## A Document No Template Names` to keep existing headings or match the closest template), state the mode and that they can switch or ask to finish anytime, and continue at the first open section without re-asking settled material.

Otherwise bind `{run}`: caller output path first, else the template's `output`, else `{workflow.output}` (dropping `{active_initiative}` when unset). When the output path ends in `.md`, write `{doc}` there directly and nothing beside it except declared companions. Write `{doc}` from `{scratch}/template.md` with `status: draft` (changed only at Close) and give its path.

## Facilitation

Read every supplied input in full before asking questions; delegate long background documents to subagents returning concise extracts.

