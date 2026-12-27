# Overflow

## Control Pane Checkpoints

Dynamic workflow mode becomes team-usable when it exposes state. Record these checkpoints whenever the task spans more than one session:

- **Plan**: objective, owner, acceptance criteria, and risky external systems.
- **Queue**: work items, assigned agent role, branch/worktree, and dependency edges.
- **Run**: active harness, current loop step, recent eval result, and token/cost signal if available.
- **Gate**: test results, browser screenshots, security review, and merge readiness.
- **Handoff**: what is done, what failed, what needs a human decision.

If the repo has ECC2 state enabled, prefer adding or reading checkpoints through the ECC control pane or state-store-backed scripts instead of scattering untracked notes.

## Eval Gates

Every dynamic harness needs a task-specific eval. Pick the cheapest reliable gate:

| Work Type | Eval Gate |
| --- | --- |
| Code feature | Focused test, lint, coverage, and one integration path |
| UI/control pane | Browser smoke with screenshot and overflow/error checks |
| Agent workflow | Fixture transcript or seeded work item with expected routing |
| Research/content | Source-neutral brief, claim checklist, and publish-ready outline |
| Integration | Dry-run command, config validation, and no-secret scan |

Do not claim a dynamic workflow is reusable until the eval can be rerun by another teammate.

## Anti-Patterns

- Generating scripts that hide the real decision logic from the operator.
- Treating dynamic workflow mode as permission to skip tests.
- Creating one-off docs when a shared skill or status artifact is the real product.
- Running multiple agents without ownership, merge gate, or conflict policy.
- Letting raw private research data leak into public docs.

## Output Standard

Finish with:

- The harness or skill path.
- The eval commands and results.
- The control pane or handoff artifact path.
- The next reusable extraction candidate.
