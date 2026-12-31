5 experiments all failed, try a different approach entirely.
4. **Combine winners**: If experiments A and B each improved independently, try combining them.
5. **Simplification passes**: Periodically try removing code/complexity to see if the metric holds.
6. **Radical changes**: After exhausting incremental ideas, try larger architectural changes.

### Handling Constraints

- **Time budget**: If a run exceeds 2x the expected duration, kill it and treat as a crash.
- **Existing tests**: If constraints require tests to pass, run them before/after and revert if they break.
- **Memory/resources**: Monitor and revert if resource usage exceeds stated limits.

---

## Phase 4: Reporting

When the loop ends (budget reached or user interrupts):

1. **Print the full results.tsv** as a formatted table.
2. **Summarize**:
   - Total experiments run
   - Experiments kept / discarded / crashed
   - Starting metric (baseline) vs. final metric
   - Improvement percentage
   - Top 3 most impactful changes
3. **Show the cumulative git log** of kept experiments:
   `git log --oneline <start_commit>..HEAD`
4. **Recommend next steps**: Based on the results, suggest what a human researcher might try next (ideas that were too risky/complex for automated experimentation).

---

## Quick Reference

### Results TSV Format

Tab-separated, 5 columns:

```
experiment	commit	metric	status	description
0	a1b2c3d	0.997900	baseline	unmodified code
1	b2c3d4e	0.993200	keep	increase learning rate to 0.04
2	c3d4e5f	1.005000	discard	switch to GeLU activation
3	d4e5f6g	0.000000	crash	double model width (OOM)
```

### Git Workflow

- All experiments happen on the `autoresearch/<tag>` branch
- Each experiment is committed before running
- Failed experiments are reverted with `git reset --hard HEAD~1`
- Successful experiments advance the branch
- `results.tsv` and `run.log` stay untracked (added to `.git/info/exclude`)

### Key Principles

1. **Measure everything**: No experiment without a measurement.
2. **Revert failures**: The branch only advances on improvements.
3. **Stay autonomous**: Never stop to ask. Think harder if stuck.
4. **Keep it simple**: Complexity is a cost. Weigh it against gains.
5. **Log everything**: The TSV is the research journal.
