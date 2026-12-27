# BUILDER-CHECK 2026-12-27

Scope: PipelineBuilder residual (branch/merge/conditional/parallel/
from_config/from_yaml/from_json/build reuse). pipeline-check base/
add_stage and dataset/sample builder judged surfaces not redone.

Probe-proven defects, fixed (judgement sole authority
`src/common/pipeline_value.py`: `pipeline_items_or_none`,
`pipeline_config_or_none`; file read delegates yaml_value bounded read):
1. Container branch/merge/conditional/parallel names rode node
   ids (secret fields included); huge names crashed late. Now
   judged bounded names, neutral ValueError, no echo; failed
   merge leaves pending merges intact.
2. Branch end() twice duplicated pending merges; merge_into
   container silently ignored. Now deduped, merge_into judged.
3. Non-callable condition accepted (run failed later); bare-string
   then-stages crashed; condition returning "false" truthy-selected
   the then branch. Now callable + judged stage lists, only real
   True selects then.
4. Parallel garbage stage crashed after partial adds (stage count
   grew); bare string crashed; empty parallel accepted. Now all
   judged/atomic pre-checked, empty refused.
5. from_config non-dict / bare-string stages / non-dict rows
   crashed AttributeError; unknown stage type echoed the raw type
   (secret); unexpected param echoed the key name; 100k stages
   unbounded. Now judged config (<=1000 stages), neutral errors,
   stages created before any are added.
6. from_json/from_yaml container path TypeError, non-dict file
   crashed, unbounded read. Now judged path, 1MiB cap, neutral
   parse errors.
7. Tampered stage.name container rode node ids; build() returned
   the live pipeline so later builder adds mutated the built
   pipeline. Now stage names judged; build returns a snapshot.

Guards: tests/test_builder_check_20261227.py red 7 -> green 7.
Regression builder+pipeline-check+pipelines+deep 240 passed
(--noconftest, high load labelled; terminal state by CI).
Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
