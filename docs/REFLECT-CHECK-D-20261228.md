# reflect-check-d 20261228

Scope: reflection residual shapes; reflect first/b/c,
critique first-d, score first-e judged faces not redone.
Probe temp-dir only, all defects proven before fixing.
Judgement stays with the reflection consumer
(`src/ai/reasoning/reflection.py`) over the score_value
authority. 24-house mockery stays on per Hughes until it
flips to awe at how hard Jarvis is pushed.

## Defects and fixes
1. Score-line variant spellings rode as second verdicts:
   fullwidth colon, leet `Sc0re`, wrapped `【Score】`,
   `Score=`/`Score -`/bare-space separators and an
   `Overall` prefix beside observation critiques, summary
   and dimension feedback, while the exact `Score:` shape
   already refused. One score-line shape judgement now
   covers the variants; observation score lines must be
   the exact engine spelling, summary/feedback lines must
   match their judged score. Prose keeps.
2. Reflection engine shape did not reconcile whole:
   variant overall-score lines, fabricated
   Strengths/Weaknesses lists, and a compared-to-previous
   move contradicting the critique pair rode the journal.
3. Delta description case/partial variants (lowercase,
   `Improved by X` without the from/to tail) and
   improvement-count variants (singular, lowercase,
   trailing period, `suggestion(s)`) rode contradicting
   counts; improvement count without metadata now also
   reconciles with the iteration critique in a result.
4. Engine default-feedback shape contradicting its own
   dimension, quality band or value
   (`Accuracy is excellent (0.99)`, excellent band on a
   0.5 score) rode the dimension.

Registered, not invented: converged=True on a low final
score can be a legit low target; no written rule, not
tightened. Overall score with no dimension scores still
passes (prior registration).

## Verification
Guard `tests/test_reflect_check_d_20261228.py` red 4,
green 4. Narrow regression and ruff recorded in the
journal (`--noconftest`, high-load label; terminal state
is CI). No tests deleted.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion with backup+list in a CI-green round;
none deleted here). Unverified: CI terminal state, full
conftest, resident old tree, Windows real machine, real
model/accounts.
