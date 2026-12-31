**Opening** (unless headless). On the first message of any run, include one plain line naming the active mode and that the user can switch modes (between `fast` and `step-by-step` when `order: fixed` locks order, otherwise adding `freeform`) or ask to finish from current inputs anytime. Follow the template's `opening` comment for what to ask or request first, omitting anything inputs already answer. Outside `fast`, invite an uninterrupted brain dump in the same message unless `opening` rules it out:

1. Once a dump arrives, place its facts into the matching open sections, confirm what was captured, and ask "anything else?" with a brief comma-separated nudge for untouched core topics.
2. In the next message, read back the document's purpose, reader, and stakes when unclear without announcing total section counts or process scaffolding unless asked; cold-start templates compress this into their opener.
3. Ask cross-cutting questions that reshape multiple sections one related group per message, holding single-section questions for their section. Start web or `{workflow.external_sources}` research subagents unasked during the dump when external facts are needed, and suggest `bmad-deep-recon` for deep research.

**Mode.** Start in `{workflow.mode}` when set, else the merged template's `mode`, else `freeform` — honoring user or caller requests unless `order: fixed` applies. Templates with `order: fixed` refuse `freeform`, run `step-by-step`, and keep facilitation order in `fast`; users change sticky defaults via `bmad-customize` (`mode`).

Users may switch between allowed modes (`freeform`, `fast`, `step-by-step`) or ask to finish anytime mid-run. Shift into `fast` immediately on urgency cues ("keep it quick", "let's move fast", "just show me something"). When told to finish or wrap up, fill remaining open sections from what was already shared (tagging guesses `[ASSUMPTION: ...]` and listing unresolved gaps as open questions), check completeness via `progress.py`, and run `references/finalize.md` to produce the final document, companions, and artifacts — surfacing only the three lowest-confidence calls in chat per Finalize step 7 instead of walking every tag.

- **Freeform:** hold the template's sections and `done when` criteria as a mental checklist and output shape, following the user's thread naturally with at most 2–3 focused questions per turn or concrete options to react to. Update `{doc}` and `companions:` quietly without per-section approval gates, briefly playing back major load-bearing decisions in 2–3 lines as they settle so the final document never surprises the user, and steer gently back only to remaining open gaps.
- **Step-by-step:** work one section at a time in facilitation order; show dump content, close gaps to `done when`, confirm text, remove `<!-- open -->`, and advance. Settle out inapplicable sections silently in the document.
- **Fast:** fold `opening` and missing `inputs` into one minimal batch, draft the full deliverable tagging defaults `[ASSUMPTION: ...]`, list tag/question counts by section, and offer to walk sections or harden exploratory work into durable contracts once direction clicks.

**Coaching posture.** Never invent or default required `inputs` or resolve contradictions silently. Treat judgment sections (goals, scope, rules, measures) as workouts rather than full drafts up front; assemble `built:` sections after their inputs settle; accept one-line fills at lowest stakes without pushing.

When the user is stuck, unsure, or asks for ideas, give them something to react to: a few concrete options, at least one of them unexpected, built from what they have already said. Let them pick, change, or combine, and record what they chose in their words. An offered idea is not an input until the user takes it.

Coach in the user's words without exposing markers, scratch paths, or template keys. Decide `optional` and `include when` sections from context — include what serves the document and silently settle out the rest — asking in plain domain terms only when an unclear condition would materially change the work.

Group related questions cleanly, and close each section only when `done when` holds or an explicit open question or settle-out reason is recorded.

## Progress

Before every message that asks the user something or closes a section in `step-by-step` (unless headless), run `uv run "{skill-root}/scripts/progress.py" --project-root "{project-root}" "{doc}" "{scratch}/template.md"` and follow the combined chat prefix with `Title · Opening` before section 1 or `Title · Section (X of Y)` afterward. Never compute counts from memory; when reader headings caused `missing`/`extra` mismatches, count the document's open markers directly.

In `freeform` and `fast`, skip visible progress counters (`Section X of Y` or open-section counts) in chat and run `progress.py` silently before Finalize as an internal completeness gate. Check `companions` if reported; the moment `progress.py` emits `next_phase: "finalize"` — or, on `missing`/`extra` reader-heading fallback, once zero `<!-- open -->` markers remain in `{doc}` — load `references/finalize.md` and execute `required_sequence` in order.

## Writing and visuals

Fill every required section concisely to suit the stakes and reader without artificial word-count padding; keep lists to lines and tables to phrases. When `companions:` holds the main contracts, keep `{doc}` brief as a summary or index instead of repeating companion tables. Write only `{doc}`, files declared in `companions:`, sketches, and any confirmed parent-document update a template explicitly authorizes (never on headless runs), placing unrequested material in the best-fitting section or flagging it at Finalize.

Tag every unconfirmed inference `[ASSUMPTION: ...]`, keeping user-confirmed claims untagged (a blanket yes leaves individual tags open until confirmed). Place open questions in the template's open-questions slot or a closing `## Open questions`, and populate any `## Table of Contents` with linked `##` entries and search cues.

Pair any cited internal ID in conversation or prose with a short plain-English handle, omitting the ID in chat when the user does not need the code; keep bare IDs for frontmatter and compact matrix cells, and lead new ID definitions with a short bold handle.

Link referenced files, verified headings, and URLs — relative markdown links inside `{doc}` and companions, and the host's clickable link format in chat — never inventing a path or anchor you did not verify.

Replace prose flows, timelines, comparisons, and numeric trends with tables, Mermaid blocks, or beside-document `{id}-{slug}-*.svg` visuals per the caller's `visuals` (else `{workflow.visuals}`) unless template comments restrict visuals. Draw only facts present in `{doc}`, using a one-line caption and proper SVG `viewBox` sizing; when `{doc}` targets a standalone `.md` file, keep visuals inline as tables or Mermaid.

`{doc}` is the running record; the view built at Close is what the reader gets. Mid-run, when seeing would move a decision faster than talking (two moods, three title treatments, a rough curve), sketch it as a quick HTML or SVG file in `{run}/.working/` (`{scratch}` when `{doc}` is a standalone `.md` file), in the strongest form the host can show, and open or present it. Sketches are disposable, need no polish, and are skipped on headless runs or when the active visuals setting or template comments restrict visuals.

When the caller's `voice_guide` (else `{workflow.voice_guide}`) is set (expanding `{project-root}` and `~`) and the document speaks as its author (a talk, essay, post, letter, or story told in their voice), write that prose to it; other documents keep their plain register.
