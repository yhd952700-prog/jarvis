
Exit when every failed check of `verify-otel` passes after a fix, or is reported as `blocked` with the gap or the owner. Then offer to generate the onboarding report with `.claude/skills/dd-apm/k8s-otel/onboarding-summary-otel/SKILL.md`; if the user declines, tell them that they can run it later.

---

## Security constraints

- Never write a raw API key into any file or chat message, and never print a Secret
- Read-only until the user approves a fix; never run `kubectl delete` or restart a workload without user confirmation
