# Overflow (continued from SKILL.md)

## Five whys: <incident / problem>

**Impact.** <who, when in UTC, how badly, measured how>

**1. Why <question in the reader's words>?**
<answer> <evidence citations inline>

**2. Why ...?**
...

**Root causes (<N>, compounding):**
1. ...

**Open inferences:** <each labelled inference and the observation that would
settle it — omit the section only if there are none>
```

Root causes are often plural: a slow-building fuel, an acute spark, and
missing firebreaks (no alerting, blind automation) frequently compound.
Naming all of them beats forcing one "true" root cause.

If a prose-humanizing skill is available, run the final document through it
before delivery — but a rewrite that touches a claim, a citation, or an
epistemic label puts the document back into an unverified state. Diff the
humanized text against the verified chain and confirm every number,
citation, and Measured/Derived/Inferred label survived intact. Anything that
moved goes back through its fact-checker before the document ships.

## Writing rules

- Each why is a question a teammate outside the owning team would ask,
  answered so that same teammate can follow it.
- Short sentences. Spell out jargon at first use. Precise numbers over
  adjectives ("42 of 49 slots at 38% CPU", not "mostly idle").
- State uncertainty honestly and exactly once per claim — the epistemic label
  does the work; no hedging padding.

## How many whys

Five is a guideline. The real stop rule: stop when the answer names something
you can change that would have prevented the incident. Deeper than that lands
on "because humans make mistakes", which is true and useless. Fewer than
three usually means you stopped at a symptom. More than about seven usually
means the steps are too small — merge them. Branching (3a/3b) is fine when
two independent causes compound; carry each branch to its own root.
