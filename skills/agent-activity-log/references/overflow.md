# Overflow (moved from SKILL.md, 8000-char budget)

1. **Surface this pattern to the user** when the trigger phrases above appear, framing it as opt-in.
2. **Compose `agent-activity-log`** — don't re-implement the schema inline; point at this skill the same way workflow skills point at `show-airtable-link` for the URL-handoff pattern.
3. **Pass through workflow-specific context** — the tables the agent will be touching, so the per-target linked-record fields can be scaffolded correctly for that workflow.
4. **Hand off at session end** via `show-airtable-link` — link to the `Agent activity log` table or to a "Recent agent activity" Interface view so the user can inspect.

Suggested workflow-skill body language:

> _"When the user wants agent-activity tracking (`'audit log of agent decisions,' 'long-running workflow,' 'agent memory,'` etc.), compose the `agent-activity-log` skill. Frame as opt-in — disclose first, scaffold after the user agrees. Pass the workflow's record-touching tables through so the per-target linked-record fields get scaffolded for the right tables."_

## Composition with `show-airtable-link`

At session end (or when surfacing what the agent did), hand off to the user with a `show-airtable-link` to the `Agent activity log` table — or to a dedicated Interface view filtered to the current `Session ID` so the user sees only this session's activity. Both are valid; pick based on the user's stated preference for browsing vs. session-by-session review.

## Anti-patterns

-   **Don't auto-create `Agent activity log` without disclosure.** This pattern earns trust when offered; it erodes trust when imposed. Always disclose first.
-   **Don't claim "polymorphic" linked-record fields.** Airtable's `multipleRecordLinks` field is bound to a single target table — schema-design accordingly with the per-table linked-record + URL-fallback pattern above.
-   **Don't conflate the agent log with the workflow's normal tables.** `Agent activity log` records what the agent did while helping; the workflow tables (Opportunities, Roadmap items, Campaigns, Projects, etc.) record what the team is working on. Keep them parallel, linked, but distinct.
-   **Don't surveillance-frame.** Disclosure language frames as auditability for the user's benefit, not monitoring the agent for its own sake.
-   **Don't over-log.** Meaningful decisions and changes, not every tool call. Reads usually don't need logging unless the audit story specifically depends on it.
