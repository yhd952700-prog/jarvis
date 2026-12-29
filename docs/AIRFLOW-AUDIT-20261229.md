# Airflow audit 2026-12-29

Object: apache/airflow, queue 64 ~48k stars, HEAD
e983318. LICENSE original verified Apache License
2.0; direct code use allowed with attribution, this
batch learned design only, no code copied. Static
audit of public LICENSE/README via temporary sparse
clone (cleaned), no install, no run, no real
account/server. Trade is only one job Jarvis does;
this audit is against the general scheduling core.

It is: DAG scheduling/orchestration. Scheduler
creates runs per data interval; catchup creates
every missed interval, max_active_runs caps
concurrency, depends_on_past chains runs,
trigger_rule decides downstream firing, backfill
replays bounded ranges, pools cap task slots.

## Three piles
- Already stronger: approval gate/hard floor always
  on, Space isolation, no default model, spend caps,
  dispatch anti-collision claim, durable-resume
  judgement (Conductor batch), telemetry default
  off, rejection never reads success.
- Missing, learned (landed): DAG schedule judgement.
  Jarvis had no catchup authority -- re-enabling a
  schedule after weeks could flood hundreds of runs,
  or overlap runs past a cap, or run on a failed
  previous interval. `workflow_value.
  judged_dag_schedule/dag_may_schedule` sole
  authority: no catchup = latest interval only;
  catchup bounded cap 31 else
  refuse_catchup_unbounded (explicit bounded
  backfill instead); full max_active_runs holds;
  depends_on_past holds until previous success
  (first run passes); garbage reads None, never
  schedules.
- Not learning: whole scheduler/executor/metadata DB
  as second scheduling authority, provider/operator
  catalogue wholesale, XCom as data plane default,
  catchup-by-default footgun, managed-cloud default
  face.
- Registered triggers: trigger_rule downstream
  judgement, pool slot judgement, backfill range
  approval judgement, sensor poke/reschedule
  judgement -- pending real scheduler wiring.

## Mockery repayment (60 methods)
- They truly schedule and run DAGs; Jarvis schedule
  judgement landed this batch, real scheduler wiring
  still owed. Repayment standard: pause a real
  schedule weeks, re-enable, bounded catchup runs
  for real in front of Hughes.
- ~48k stars, installable, real releases vs CI red,
  real backend not connected, Windows unverified,
  formal package none, Release zero -- all owed.
- Owner wants say-it-once done across restarts;
  fake-running still watched by humans -- owed.

## Verification
Guard red ImportError then green 4 passed; narrow
regression airflow+conductor 8 passed
(--noconftest labelled, terminal state by CI);
ruff F,E9 clean. Unverified: CI terminal, full
conftest, real scheduler, Windows real machine,
their runtime, Hughes visual check.
