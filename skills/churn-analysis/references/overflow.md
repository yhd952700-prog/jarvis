Target customers who churned 30-90 days ago. Beyond 90 days, response rates drop sharply. Segment by churn reason — users who left for fixable reasons (price, missing feature now shipped) reactivate at 2-3x the average. Expect 5-15% overall reactivation from a well-executed sequence.

## Related Skills
- `feedback-synthesis` — Analyze qualitative feedback from churned customers alongside quantitative churn data
- `onboarding-flow` — When churn analysis reveals early-tenure churn as the primary driver, indicating an activation problem
- `email-marketing` — Build full lifecycle email sequences (dunning, win-back, health-triggered re-engagement)

## Examples

### Example 1: Weekly risk scorecard
**User:** "I manage 45 accounts manually. Help me figure out which ones are about to churn."

**Good output excerpt:**
> ### Weekly Risk Scorecard — March 15, 2026
> **MRR at Risk:** $18,400 (12% of total MRR)
>
> | Account | MRR | Risk Score | Tier | Key Signals |
> |---------|-----|-----------|------|-------------|
> | Acme Corp | $2,400 | 82 | Red | Champion left 3 weeks ago, usage down 60%, no response to last 2 emails |
> | Beta Inc | $1,200 | 55 | Orange | 4 support tickets in 2 weeks (up from 1/month), asked about downgrade |
> | Gamma LLC | $800 | 28 | Yellow | Login frequency declining, approaching renewal with no expansion signals |
>
> **Save Play — Acme Corp:**
> Root cause: Champion departure. New contact has not been onboarded.
> Action: Executive-level outreach to identify new stakeholder. Offer a dedicated re-onboarding session. Prepare a 20% renewal discount if needed.
> Escalation trigger: No response within 5 business days — CEO-to-CEO email.

### Example 2: Churn diagnostic
**User:** "Our monthly churn jumped from 4% to 7% over the last quarter. Help me figure out why."

**Good output approach:** Segment the increase by cohort, plan tier, and acquisition channel. Cross-reference with exit survey data to identify which churn drivers are increasing. Produce a root cause hypothesis linking the spike to specific changes (pricing, acquisition quality, product issues) and recommend targeted interventions for each driver.
