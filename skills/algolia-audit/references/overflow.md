# Overflow

- Auditing only what a user or test can see failing. The audit exists precisely for what doesn't fail visibly.
- Clearing a checklist item because the surrounding feature "works" (filters work ≠ facet stats exist; page loads ≠ events attributable).
- Diagnosing a defect correctly and then deferring it as a preference or business decision without the customer actually deciding.
- Trusting the implementation's own comments, docs, or previous audit claims over live state.
- Rewriting working, defensible choices because the auditor would have built it differently — findings need a standard they violate, not a taste difference.
- Finishing without re-verifying your own report's claims against the live index and rendered page.

## Output Contract

Deliver a severity-led audit report: per finding — what is wrong, the standard it violates, live evidence, the fix applied (or proposed), and post-fix verification evidence. Separate: defects fixed, defects proposed, deliberate deferrals with owner, preferences noted without action, and residual risk (what could not be inspected). Every symptom-free checklist item appears with an explicit verdict.
