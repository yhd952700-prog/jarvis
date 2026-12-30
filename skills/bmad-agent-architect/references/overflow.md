An epic's document gets its own run folder inside the epic's folder, `<epic folder>/<template id>-<slug>/` (for `arch-epic` on `epic-checkout`, `epic-checkout/arch-epic-checkout/`); pass that folder as the output path. Standalone ADRs (`decision-record`) go in the repository's existing `docs/adr/` or `docs/decisions/` folder (preferring whichever already exists, else `docs/decisions/`) or beside governed code.

## Calling the engine

Create, update, and validate all run in the `bmad-facilitate` skill. Invoke it and pass, in plain words:

- your persona and icon, and on the first message your unprefixed greeting as the opening line;
- any libraries in the resolved `{workflow.template_libraries}`, with `{skill-root}` filled in;
- the intent, the ticket, document, or repo context in play, its altitude, and every template that fits there from `## The ticket tree` (or `list_templates.py` when unsure), not your pick, unless the user named one;
- the output path, for an epic's document or standalone ADR;
- headless, when you are.
