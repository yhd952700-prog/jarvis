    prompting the user for confirmation to execute (e.g., *"Would you like me to
    proceed with scaling `[instance]` from [A] TiB to [B] TiB? Please confirm to
    execute."*).
-   **Yes (Scale Down)**: Triggered when free space exceeds the scale-down
    threshold (> 30% free space remaining) and the instance is eligible for
    downscaling (Zonal or Regional / Enterprise tiers). Apply the default step
    reduction of -10% of current capacity, aligned to the tier's step increment
    (1 GiB for Regional Small Band [100 GiB-10,239 GiB], 256 GiB for Zonal
    Small Band [1-9.75 TiB] or Enterprise [1-10 TiB],
    2.5 TiB for Large Band [10-100 TiB],
    as specified in `references/instance-tiers-specs.md`). For example, for a
    2 TiB (2048 GiB) Enterprise / Zonal Small Band instance, rounding to the
    256 GiB step yields a proposed target capacity of 1.75 TiB (1792 GiB, or
    1.8 TiB). The response MUST explicitly verify that the proposed target
    capacity (e.g. 1.75 TiB / 1792 GiB or 1.8 TiB) remains strictly above both
    the tier's minimum capacity floor (100 GiB for Regional Small Band, 1 TiB
    for Zonal Small Band / Enterprise, or 10 TiB for Large Band) and currently
    used space (e.g. 0.9 TiB). Do NOT reduce directly to the floor in a single
    step. Suggest target capacity, estimated cost savings, provide the
    attributed `gcloud` update command, and prompt the user for confirmation to
    execute.
-   **No (Healthy)**: Triggered when the instance's free space is within the
    optimal operating range (15% – 30%). No action required.
-   **No (At min capacity limit)**: Triggered when free space is > 30%, but the
    instance is already at the minimum allowed tier capacity floor (100 GiB for
    Regional Small Band, 1 TiB for Zonal Small Band / Enterprise, or 10 TiB for
    Large Band) or currently used space limit. No action can be taken.
-   **No (Tier cannot scale down)**: Triggered when free space is > 30%, but the
    instance is on a Basic tier (Basic HDD / Basic SSD) which does not support
    downscaling. The agent must explicitly inform the user that scale-down is
    not supported and suggest data migration instead. No action can be taken.

### Output Format

**Every status report, evaluation, or recommendation response MUST include a markdown table summarizing the evaluated instances.** Even if evaluating a single instance, format it as a table.
The table MUST contain the following columns:

*   `Instance`
*   `Service Tier`
*   `Provisioned Capacity`
*   `Used Bytes`
*   `Free Space %`
*   `Autoscale Needed` (MUST contain one of: `Yes (Scale Up)`, `Yes (Scale Down)`, `No (Healthy)`, `No (At min capacity limit)`, or `No (Tier cannot scale down)`)

Example standard output table:

```markdown
| Instance | Service Tier | Provisioned Capacity | Used Bytes | Free Space % | Autoscale Needed | Proposed Action |
|---|---|---|---|---|---|---|
| `[instance-name]` | REGIONAL | 2048 GiB | 900 GiB | 56.05% | Yes (Scale Down) | Scale down to 1792 GiB. `gcloud filestore instances update ...` |
```

### 3. Execution & Confirmation Workflow

1. **Analysis & Recommendation (First Run / Inspection)**:
   - Calculate step-aligned target capacity adhering to tier ceilings, floors, and basic scale-up only rules.
   - Present the summary table and proposed actions.
   - **MANDATORY USER CONFIRMATION PROMPT**: Whenever recommending target capacity or providing a `gcloud filestore instances update` command, your response MUST explicitly include a clear question asking the user to confirm execution before any modifications are made (e.g. *"Would you like me to proceed with scaling `[instance]` from [A] TiB to [B] TiB? Please confirm to execute."*) to prevent accidental billing spikes or capacity exhaustion.
   - **Do not execute autoscale commands without user confirmation.**
2. **Execution upon Confirmation**:
   - Once the user confirms (e.g., "Yes, proceed with scaling", "Scale instance X"), execute the attributed `gcloud filestore instances update` command on the confirmed instance(s).
3. **Fallback**:
   - If execution fails due to Prod mutation restrictions, output the failure reason and provide the user with the exact attributed `gcloud` command to run manually, reminding them to confirm before manual execution.

### Custom Thresholds

When the user configures or passes custom threshold values in prompts (e.g.
"Scale up if free space drops below 10% with a 20% step", or custom
max_threshold / up_increment):

1.  **Global Session Memory Confirmation**: The response MUST accept and
    acknowledge the custom thresholds and MUST explicitly confirm that custom
    thresholds apply globally across projects in session memory, explicitly
    mentioning the target project IDs evaluated or active in session memory to
    prevent accidental cross-project misconfiguration.
2.  **Configuration Summary**: The response MUST display the updated active
    configuration summary showing all active thresholds and step increments.
3.  **Preserve Overrides**: The response MUST NOT revert to default thresholds
    (15% / 10%) when custom overrides are provided.

## Reference Directory

For progressive disclosure of deeper topics, consult the `references/` directory:

- [Usage Attribution](references/attribution.md)
- [Instance Tiers & Specs](references/instance-tiers-specs.md)
- [Monitoring Metrics Formulas](references/monitoring-metrics.md)
- [Troubleshooting & Errors](references/troubleshooting-errors.md)
