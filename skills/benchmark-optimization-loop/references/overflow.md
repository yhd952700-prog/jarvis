# Overflow

## Promotion Gate

A variant cannot become the new default until:

- correctness tests and all other hard constraints pass;
- the objective's measured delta is repeated or explained;
- the agreed acceptance check supports the user goal, with untested paths and
  proxy-only results explicitly identified;
- rollback is obvious;
- the change is encoded in source control or a durable runbook;
- the final summary includes exact commands, versions, measurements, and limits.

Report benchmark success, independent acceptance, and deployed user outcomes
separately. If deployment is authorized, follow the project's release process
and verify the deployed version against the same user-outcome definition;
otherwise report the candidate's pre-deployment status. This skill does not
install a scheduler or grant release authority.

## Related Skills and Sources

Reuse related skills when available in the host's installed profile; optional
references below link to ECC's canonical sources.

- [benchmark](../benchmark/SKILL.md) collects browser/API/build performance
  baselines; reuse it when those measurements serve the chosen goal.
- [eval-harness](https://github.com/affaan-m/ECC/blob/main/skills/eval-harness/SKILL.md) provides agent capability/regression
  evals and grader methods; reuse an appropriate existing evaluator.
- [loop-design-check](https://github.com/affaan-m/ECC/blob/main/skills/loop-design-check/SKILL.md) designs or reviews feedback
  loops and runaway prevention; this skill conducts the measured search.
- [benchmark-methodology](https://github.com/affaan-m/ECC/blob/main/skills/benchmark-methodology/SKILL.md) scores competitors
  for competitive analysis, rather than implementation variants.
- [Sources and scope](references/sources.md) records this extension's provenance.
