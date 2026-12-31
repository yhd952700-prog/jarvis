# EXECUTION-CHECK-C 20261228

Scope: execution residual shapes -- decomposer phantom intent
(quoted/bare file content, negation, code-directive prose),
agent-pool judgement, pinned-spec recovery shapes, snapshot /
task-inputs / checkpoint labelled riding. Execution-check
first batch + b, executor a-f, verifier a-c faces not redone.
Judgement sole authority `src/common/executor_value.py`;
kernel consumes, no second copy. 24-house mockery stays open
until they mock us as 变态真狠; this batch repays: content
conjuring the tasks it merely mentions, negated instructions
executed anyway, character/garbage agents claiming work,
recovery specs crashing or adopting the wrong completion,
labelled output riding snapshots/downstream/checkpoints.

## True defects (probe-proven in temp dir first)

1. **Quoted/bare file content conjured phantom tasks**:
   "write a file named a.txt containing 'search the web, plan
   it, remember this, calculate 2+3'" decomposed to Search +
   Plan + Memory + Compute + WriteFile + WriteChecksum.
   Content and quoted speech are literal arguments, exactly
   like the file path already masked. Now argument masking
   covers path + content + quoted spans before keyword and
   compute matching; a real instruction outside the quotes
   still fires. An anchored `python:`/`code:` directive is
   still the instruction itself.
2. **Negated intent executed**: "do not search for anything"
   conjured Search, "never write a file named x.txt" wrote
   the file, "不要搜索" searched. Now whole-word mention
   judgement in the sole authority is negation-aware (EN
   negation within three tokens, CJK negation immediately
   before; "do not forget to search" / "not only search"
   keep firing), and a negated file-write verb extracts no
   file task. "explain what python: means in a sentence" ran
   "means in a sentence" as code; the directive now anchors
   at start / sentence boundary / explicit run verb.
3. **Agent pool claimed without judgement**: a bare string
   pool iterated characters ("alice" claimed agent "a"),
   namespace/leet/wrapped/garbage pool ids were assigned
   with `agent_claimed=True` beside the bare identity
   (assignment after Task construction bypassed its shape
   judgement), duplicates claimed distinctness. Now
   `agent_pool_or_empty` judges the pool; an empty judged
   pool makes no claim and falls back to synthetic ids.
4. **Pinned recovery specs crashed / mis-adopted**: an evil
   dict spec crashed recovery through its `get` hook, a
   non-dict spec raised AttributeError, bare-string
   dependencies iterated characters (['t','a','s','k','1']),
   duplicate task names both adopted one journal completion
   so the second task never ran, namespace/leet name and
   capability spellings rode beside the bare identity, and a
   shadow `【capability_id】` was silently ignored losing
   the task. Now exact-dict specs, shadow keys are the same
   field with conflicts refusing the snapshot, dependencies
   judge as one entry, duplicate names refuse, name and
   capability judge through the authority.
5. **Labelled riding on read surfaces**: direct assignment
   after construction put a labelled error and a namespace
   `assigned_agent` into the disk snapshot; upstream output
   carried labelled/bank values downstream beside a shadow
   `Upstream` input and duplicate-dependency duplicates;
   checkpoint serialization was raw `__dict__`. Now snapshot,
   task inputs and checkpoint judge through the same
   authority (redacted error, judged agent/capability,
   cleaned output, one upstream entry per dependency,
   shadow upstream dropped).

## Verification

Guard `tests/test_execution_check_c_guards.py` (5 tests);
narrow regression and ruff recorded in the journal.
`--noconftest` under load; terminal state is CI's to say.
Tests zero deletion.

Residual: stored bad rows cleaned on read/construction, not
rewritten/deleted (Hughes approved deletion; backup + list +
CI-green round). Deployment note: negated/quoted intent no
longer conjures tasks, unjudged agent pools no longer claim,
duplicate-name pinned snapshots refuse recovery, labelled
output no longer rides snapshot/upstream/checkpoint.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
