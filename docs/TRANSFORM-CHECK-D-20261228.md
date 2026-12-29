# Transform check d (2026-12-28)

Residual computed/key/collision shapes; transform a/b/c,
stage-check and aggregate-check judged surfaces not redone.
Sole authority `src/common/transform_value.py`; transform
bodies re-judge tampered config at run. 24-house mockery
stays on until it flips to awe at how hard Jarvis is checked.

Probe-proven fixes:
- Computed containers rode nested secret/inf/evil/cycle values
  under a judged outer length; computed values are now
  deep-judged under a node budget (map value_func and callable
  type-cast alike).
- Deep tuple keys crashed sort/join with RecursionError and a
  huge flat tuple rode whole; keys are depth/node bounded.
- A callable group_by aggregation named group_key overwrote
  the group identity (only count/str group fields were
  compared); init and tampered config both reject.
- Normalize fields x+x_norm overwrote the x_norm input with
  the _norm output; ranges for unlisted fields were silently
  ignored. Both reject; refreshing an existing _norm column
  stays legitimate.
- Split duplicate targets silently shrank the field list,
  evil str/int subclasses rode delimiter/maxsplit, and split
  materialized every part of a huge source for two targets;
  exact types, duplicate rejection, bounded split with exact
  segment boundaries.
- Join prefixed fields overwrote existing fields
  (left_x beside x); collisions now PipelineError. Outer-fill
  field unions were recomputed per unmatched record
  (quadratic); precomputed once.
- Rename keep_original chain/swap overwrote the originals it
  promised to keep; rejected at init and on tamper.
- Int casts fabricated imprecise integers from exponent text
  (1e30) and accepted underscore grouping; only exact int,
  safe integral float, or canonical integer text casts.
  Underscore numeric text no longer reads as a number.

Guard red 6 -> green 6; regression transform a/b/c/d +
stage 36, pipelines + deep 225 (--noconftest, high load
labelled, terminal state is CI); ruff F,E9 clean; premerge
script not in sparse tree, not run, stated honestly; tests
zero deleted. Stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
