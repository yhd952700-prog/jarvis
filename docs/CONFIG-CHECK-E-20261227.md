# CONFIG-CHECK-E 20261227

Scope: config residual exact/secret/unbounded shapes in the sole
authority `src/common/config_value.py`. Config-check-b/c/d and
yaml-check judged faces not redone. Probe first (temp dir only),
defects evidenced.

Defects fixed:
1. Text/key: garbage/evil/astronomical caps crashed or widened
   bounds; giant whitespace padding was strip-scanned unbounded;
   secret-shaped labels read empty instead of garbage; key
   judgement accepted evil str subclasses and secret/unsafe
   (bidi/surrogate/control) keys. Now exact types, judged caps,
   raw-length first, secret/unsafe keys rejected (secret shape
   delegates `session_value.secret_shaped_text`).
2. Entries: evil list `__iter__` fabricated `["admin"]` into a
   saved list; garbage/huge limits widened the bound. Now exact
   list, judged limit/cap, set dedup. Stored entries exact too.
3. Copy: evil dict/list/str/int hooks fabricated or rode through
   the judged copy; a shared DAG expanded exponentially and many
   large strings totalled unbounded (10M chars in probe). Now
   exact plain types only, one shared node/char budget for the
   whole tree, garbage depth rejected. Secret-shaped VALUES stay
   (provider keys are legitimate config); secret/unsafe-shaped
   KEYS drop.
4. Env: evil str text/values and evil dict entries rode through;
   secret/unsafe env keys accepted; NUL/surrogate text accepted.
   Now exact types and key judgement; secret env values preserved.
5. JSON config: evil str content accepted; NaN/Infinity silently
   dropped to a smaller config. Now exact content and non-finite
   constants rejected whole.

Guards: tests/test_config_check_e_20261227.py red 5 -> green 5.
Narrow regression config-e/c/d + yaml + dotenv-equivalence +
settings-e 69 passed / 1 red (`--noconftest`, high load; red is
sparse tree missing oss-registry.yaml, terminal state CI).
Ruff F,E9 clean. Premerge script not in sparse tree, not run.
Stock bad rows read-cleaned only, not rewritten/deleted (Hughes
approved deletion: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/provider.
