# living-docs-governance — overflow

## Lightweight Adoption Template

Start with a role map, not four new files:

| Role | Canonical source | Gap or action |
|---|---|---|
| Constitution | `AGENTS.md` | Link existing contribution rules |
| Map | `docs/architecture.md` | Add ownership and "find X" table |
| Status | `docs/roadmap.md` | Add blockers and delete-zone section |
| History | `docs/adr/README.md` | Use ADRs for durable decisions; Git for routine changes |

Useful sections to add only when missing:

**Map jump table**

| Need | Go to | Verify with |
|---|---|---|
| Change authentication | `src/auth/` and its module docs | Auth tests and current routes |
| Understand data ownership | Architecture/data-flow doc | Schema and migrations |

**Status delete-zone**

| Path or concept | Why removed | Replacement | Revisit condition |
|---|---|---|---|
| `legacy_parser.py` | Incorrect duplicate parser | `src/parser/` | Recreate only through a new approved ADR |

**History entry**

```text
[YYYY-MM-DD] removal | Removed legacy parser after parity tests; replacement: src/parser/; evidence: PR/ADR link
```

Further detail: see `references/overflow.md`.
