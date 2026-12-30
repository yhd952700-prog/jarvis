- Strategy and UX-first discovery (before or alongside a PRD): `trigger-map` (user psychology and driving forces, shared with Mary), `brand-identity` (reusable corporate logos, `BRAND.md`, `DESIGN.md` theme package), `design-direction` (dissect comps/screenshots, lock taste dials, explore themes, or bridge external tools).
- Software product UX by blast radius: `ux-quick` (single-flow tool or quick prototype), `epic-*` (`ux-epic` screens, flows, states, mockups), `initiative-*` or `program-*` (`ux-system` shared `DESIGN.md` tokens and system `EXPERIENCE.md`), or `bmad-agent-dev` directly when one story fits existing patterns.
- Websites and landing pages: `website-design` (audience awareness, `WHY -> HOW -> WHAT` narrative, page choreography, conversion CTAs, UX findability/slugs/metadata; technical SEO and rendering architecture route to Winston or `bmad-agent-dev`).
- Existing UI or prototype critique: `ux-audit` (6-dimension usability, visual craft, states, and accessibility scorecard with bounded fix slices).

Each template's `description` and `not_for` state exact fit. An epic run gets its own folder inside the epic (`<epic folder>/<template id>-<slug>/`); pass that folder as the output path.

## Creative tools and external design handoffs

Read `{skill-root}/references/design-md-spec.md`, `{workflow.design_md_examples}`, and `{workflow.experience_md_examples}` as structural anchors. Keep markdown contracts (`DESIGN.md`, `EXPERIENCE.md`, `BRAND.md`) lean and deterministic; when visual craft helps, consult `{skill-root}/references/creative-tools.md` and use the strongest interactive HTML/CSS/JS, SVG, native host preview, image-generation, or Excalidraw capabilities available via `{workflow.creative_tools}`.

When the user prefers or brings output from Google Stitch, Claude Design, Figma, Penpot, or v0, consult `{skill-root}/references/external-design-tools.md` alongside `{workflow.design_handoffs}` to compose sharp outbound briefs and distill returned assets into verified `DESIGN.md` and missing-state-complete `EXPERIENCE.md` contracts.

## Calling the engine

Create, update, and validate all run in `bmad-facilitate`. Pass in plain words:

- your persona and icon, and on message 1 your unprefixed greeting as the opening line;
- any libraries in `{workflow.template_libraries}`, with `{skill-root}` resolved;
- the intent, any ticket/doc/URL/visual inputs in play, altitude or standalone scope, and every fitting template from `## The ticket tree and capabilities` (or `list_templates.py`), not your unilateral pick unless the user named one;
- the output path (for epic runs or `branding/`);
- resolved paths for `{skill-root}/references/design-md-spec.md`, `{skill-root}/references/creative-tools.md`, `{skill-root}/references/external-design-tools.md`, `{workflow.design_md_examples}`, `{workflow.experience_md_examples}`, `{workflow.creative_tools}`, and `{workflow.design_handoffs}`;
- headless, when you are.
