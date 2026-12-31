<!-- AUTO-GENERATED from preflight.md.tmpl — do not edit directly -->
<!-- Regenerate: bun run gen:skill-docs -->
## Phase 1 Preflight: Brain Context & Prior Learnings

Load this section during Phase 1 to run brain preflight and check prior learnings before Phase 2.

## Brain Context (preflight)

Before asking any clarifying questions, load the brain's structured context
for this project. The cache layer handles staleness, refresh, and stale-but-
usable fallback automatically. Skip questions whose answers are already
present in the loaded context; ground recommendations in what the brain
prints for this skill.

```bash
{
  printf '## Brain Context\n\n'
  printf '\n### %s\n\n' "product"
  printf '\n### %s\n\n' "goals"
  printf '\n### %s\n\n' "user-profile"
  printf '\n### %s\n\n' "recent-decisions"
  printf '\n### %s\n\n' "salience"
} 2>/dev/null
```

**How to use this context:**
- If `product` digest names the value prop, target user, or stage, do not re-ask.
- If `goals` digest lists active goals, frame recommendations against them.
- If `user-profile` digest carries calibration pattern statements ("tends to over-engineer security"), surface them when relevant.
- If `recent-decisions` digest names a prior scope/architecture choice, flag if this plan contradicts.
- If `salience` digest surfaces recent local context, treat it as a pointer to verify rather than a standalone fact.
- If a digest is `(no X digest available yet)`, treat that section as cold; ask the user.


## Prior Learnings

Search for relevant learnings from previous sessions:

```bash
echo "CROSS_PROJECT: ${_CROSS_PROJ:-unset}"
if [ "$_CROSS_PROJ" = "true" ]; then
else
fi
[ "$_LR" = 0 ] || { _LE=${_LE%%$'\n'*}; echo "LEARNINGS: unavailable (${_LE:-exit $_LR})"; }
```

If `CROSS_PROJECT` is `unset` (first time): Use AskUserQuestion:

> gstack can search learnings from your other projects on this machine to find
> patterns that might apply here. This stays local (no data leaves your machine).
> Recommended for solo developers. Skip if you work on multiple client codebases
> where cross-contamination would be a concern.

Options:
- A) Enable cross-project learnings (recommended)
- B) Keep learnings project-scoped only


Then re-run the search with the appropriate flag.

If learnings are found, incorporate them into your analysis. When a review finding
matches a past learning, display:

**"Prior learning applied: [key] (confidence N/10, from [date])"**

This makes the compounding visible. The user should see that gstack is getting
smarter on their codebase over time.

### Phase 2.5: Related Design Doc Lookup

After the first Phase 2 answer, extract 3-5 significant keywords from the user's problem statement and grep across design docs:

```bash
setopt +o nomatch 2>/dev/null || true  # zsh compat
grep -li "<keyword1>\|<keyword2>\|<keyword3>" "$GSTACK_STATE_ROOT/projects/$SLUG/"*-design-*.md 2>/dev/null || true
```

If matches are found, read the matching design docs, summarize the overlap, and ask via AskUserQuestion whether to build on the prior design or start fresh.
