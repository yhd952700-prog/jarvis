# STAGE-CHECK 20261228
Scope: stage lifecycle / transform-stage residual new shapes
(pipeline a-e, transform a/b judged, not redone). Probe first
(temp only), all proven. Sole authorities
src/common/pipeline_value.py + src/common/transform_value.py;
base/transforms delegate. 24 opponents mockery on until 变态真狠.
Fixes:
1. Generator stage in Pipeline.run read COMPLETED/success
   before its stream was consumed; the stream error surfaced
   later outside the result. Now run() consumes stage streams
   bounded (cap 1e6) inside the result; abandoned generator
   reads FAILED with teardown; non-iterable stream refused.
2. Same stage instance could be added twice sharing
   status/stats. Now refused. Tampered hooks crashed run()
   leaving status RUNNING; tampered status crashed repr and
   rode as fake state. Now hooks re-judged, status reads IDLE.
3. Join: equal left/right labels overwrote left values, >2
   input datasets silently dropped, same-key join exploded
   unbounded (200x200=40000 proven). Now labels must differ,
   exactly two inputs, result capped 1e6, config re-judged.
4. Reduce: aggregation output could overwrite count/group
   fields (count=999 proven) and callable results rode
   inf/secret/container shapes. Now overwrite refused at
   construction, results judged scalar (garbage reads None).
5. Rename mapping target collisions silently overwrote a
   field; split target==source was written then deleted with
   the source; normalize dict-fields+min_max silently ignored
   min_max. All refused now.
6. Tampered transform config: reverse/keep_original/strict/
   keep_source "false" read on, tampered split delimiter
   crashed the stage, tampered rename mapping/dedup keep rode.
   Now flags read only real True and config re-judged at run.
Guard tests/test_stage_check_20261228.py red 7 -> green 7.
Regression pipeline a-e + transform a/b 48, test_pipelines
121, test_pipelines_deep 104 (--noconftest, high load; CI is
terminal). Ruff F,E9 clean. Premerge script not in sparse
tree, not run (honest). Tests zero deleted.
Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Deployment: generator stage output in Pipeline.run is now a
materialised list; same stage instance cannot repeat in one
pipeline; join needs exactly two inputs and differing labels;
reduce agg out-field cannot be count/group; rename targets
must be unique; split target cannot equal source.
Unverified: CI terminal, full conftest, resident, Windows,
real accounts.
