# Overflow

## Anti-Patterns

- Using dev-team for code review — personas don't read diffs
- Feeding personas the entire conversation transcript — keep prompts focused
- Passing raw `PROJECT-CONTEXT.md` content to personas — always use the bounded summary
- Skipping the synthesis — the value is in the cross-role patterns, not just four separate answers
- Running sequentially instead of in parallel — all four must run at the same time

## Relationship to council and team-builder

The three team surfaces are complementary, not competing:

| | dev-team | team-builder | council |
| --- | --- | --- | --- |
| Purpose | Preset four-lens design review | Compose an arbitrary agent team | Adversarial decision |
| Roles | Always PM / Arch / Dev / QA | User-selected agents | Fixed skeptical panel |
| Trigger | Feature proposal, planning | Custom parallel dispatch | Go/no-go, tradeoff choice |
| Tone | Constructive, role-aware | Depends on selection | Skeptical, challenging |
| Output | Multi-role perspectives + synthesis | Per-agent results | Verdict with dissent |

Run `dev-team` to shape a proposal, then `council` if a specific decision within it needs adversarial pressure.

## Related Skills

- `council` — adversarial decision-making under ambiguity
- `team-builder` — pick-your-own agent team when the preset four roles don't fit
- `architect` (agent) — deep single-role architecture design
- `/plan-prd` (command) — product requirements document before the team session
- `/epic-decompose` (command) — break the outcome into issue-backed work
