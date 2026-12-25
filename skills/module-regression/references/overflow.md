# Module Regression — Overflow

## Boundary with Adjacent Methods

| Method | Owns | Artifact | Verification time |
|---|---|---|---|
| Contract verification | Cross-client/service field contracts | `CONTRACT.md` or existing equivalent | Integration reconciliation |
| Test registry | Test assets, required test points, bug protection, and evidence | `TESTS.md` or existing equivalent | Requirement, bug, test change, and delivery |
| `module-regression` | Behavioral regression across modules in one codebase | `REGRESSION.md` or existing equivalent | After each relevant change |

## Progressive Adoption

- Fewer than three modules, or no cross-module references, and no prior cross-module break: do not create a ledger.
- First “A broke B” incident: establish the ledger that day.
- If tests and reconciliation scripts already exist, adoption is primarily organizing their commands by module and validating downstream evidence.

## Ledger Example

Adapted from the upstream `templates/REGRESSION.example.md` (template file
not bundled):

```markdown
# REGRESSION.md — Module Regression Ledger

> After each relevant change, locate the changed module, run its acceptance
> command plus every required downstream command, and deliver only when all
> exit codes are green. Refresh downstream relationships from reproducible
> repository evidence. If a module has no acceptance command, mark it
> `MISSING`. Never manufacture a green result.
>
> Downstream evidence last refreshed: `<YYYY-MM-DD>` using
> `<verified repository scan command>`

## Module 01 — Data Ingestion

- Downstream consumers: `02-cleaning`, `03-shop-mapping`
- Dependency evidence: `MISSING` — replace after verification
- Regression acceptance command: `MISSING` — replace after verification
- Propagation rule: output column/format changes require 02 and 03;
  internal logging-only changes may exempt downstream when this module is
  green
- Last green commit: `<commit>`

## Module 02 — Cleaning

- Downstream consumers: `05-aggregation`
- Dependency evidence: `MISSING` — replace after verification
- Regression acceptance command: `MISSING` — replace after verification
- Propagation rule: external behavior changes require 05
- Related test points: `TEST-ORDER-001`, `TEST-AMOUNT-002`
- Last green commit: `<commit>`
```
