# Third-party notices — Paperclip ports

This package contains behaviour adapted (re-implemented for Jarvis, no
upstream code copied verbatim, no upstream code executed) from:

- Project: Paperclip (paperclipai/paperclip)
- Pinned upstream commit: 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
- Upstream paths: packages/shared/src/types/budget.ts,
  packages/shared/src/validators/budget.ts,
  packages/shared/src/constants.ts (budget enums);
  task_dispatch.py (tier1-C, 2026-12-22) additionally adapts
  packages/db/src/schema/agent_wakeup_requests.ts,
  packages/db/src/schema/execution_admissions.ts,
  server/src/services/heartbeat/queue.ts,
  server/src/services/heartbeat/run-admission.ts and
  server/src/services/task-admission.ts (wake queue, atomic
  execution claim, admission/settlement, watchdog behaviour;
  companyId adapted to Jarvis space_id, approval gate added)
- Upstream NOTICE: none present at repository root at the pinned commit
  (recorded as "none"; if upstream adds one, retain it verbatim here).
- Trademark: the Paperclip name is used only for source attribution,
  not as a Jarvis brand. No Paperclip Cloud hosting, paid services, or
  proprietary paths are taken.
- Sub-licenses (not assumed repo-wide): the root MIT license above
  covers only the paths registered in SBOM-paperclip.json. Upstream
  carries separate license/notice files elsewhere (e.g.
  packages/adapters/hermes/LICENSE, packages/shared/src/cliplab/LICENSE,
  teams-catalog and skills LICENSE files, font NOTICE.md files); none
  of that content is included here, and any future port from those
  paths must be license-checked per module before registration --
  root MIT must not be assumed to cover fonts or catalog/skill content.

## MIT License

Copyright (c) 2025 Paperclip AI

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Modification record

- budget_policy.py: upstream budget policy / summary / incident shapes
  and validator bounds re-implemented as pure Python dataclasses;
  scopes company/agent/project become Jarvis space/agent/department
  keyed by immutable IDs (names never relationship keys), every
  policy/evaluation/incident carries space_id (upstream companyId);
  zero new dependencies; no DB schema, server routes, UI,
  adapters/plugins, or Cloud paths taken.

## Batch 2 (feature/f-hp2-port)

- account_handle.py: behaviour adapted (TypeScript-to-Python code-level
  rewrite, not a verbatim copy, no upstream code executed) from
  packages/shared/src/account-handle.ts at the same pinned commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77; upstream tests
  packages/shared/src/account-handle.test.ts (its final case references
  the validators/secret.ts schema of another module; only the semantic
  constraint is carried, that module was not ported).
- LICENSE.txt in this package is the upstream root LICENSE copied
  verbatim (md5 31cc2759948d61013f84ef7935e74560, verified against
  `git show HEAD:LICENSE`); upstream NOTICE: none at repository root.
- Dependencies introduced: none.

## Wiring

- account_handle.py wired into Model Hub account handling
  (src/model_hub/service.py: advisory public account_handle + insert
  guard), failing open on any port error (advisory field absent /
  pre-wire creation); a definite unsafe-handle verdict still fails
  closed. Legacy unsafe ids yield handle None, never renamed or
  rejected.
- Core-fusion B (2026-12-19): both modules default ON (explicit
  env 0/false/off/no rolls back). budget_policy is the single
  soft-budget evaluator: workbench advanced_config.budget_status is
  an adapter over it and gateway config_consumption.check_budget_alert
  pushes the true soft alert and creates a real approval todo on
  over-limit/unpriced usage. Hughes boundary: no hard budget cap —
  Jarvis wiring always sets hard_stop_enabled=False, work is never
  blocked or paused, and the approval todo authorizes no sensitive
  or reserved action. The former a2a read-only budget view was
  deleted. License/NOTICE unchanged; no new dependencies.
- Core-fusion batch2 B (2026-12-19): budget_policy is now the single
  budget evaluator for all surfaces (workbench soft limits with
  blocks_work=False, employee limits, src/cost/*, a2a monthly caps);
  duplicate threshold判定 in those modules deleted, adapters only.
  Jarvis adaptations added: billed_micro_usd metric (sub-cent float
  USD), evaluate_usd_budget/evaluation_view helpers. Upstream shapes
  and validator bounds for upstream metrics unchanged. Usage ledger
  gained space_id/legacy_registered_at with migration/backup/
  reconcile/rollback and global_legacy claim window. No new
  dependencies; license/NOTICE unchanged.
- Dual-engine fifth batch (2026-12-19): budget judgement moved to the
  TypeScript sole authority sidecar/src/budget-policy.ts (upstream
  packages/shared budget types/validators/constants +
  server/src/services/budgets.ts pure judgement, same pin, MIT);
  Python budget_policy.py judgement deleted (shapes/adapter only,
  fail-closed no fallback). License/NOTICE unchanged; no new
  dependencies.

## Dual-engine eleventh batch A: workflow definition core (2026-12-19)
- sidecar/src/workflow-definition.ts: validator form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; root LICENSE
  MIT, no enterprise/ee paths, no upstream root NOTICE). IPC
  workflow.definition with Space envelope guard (unbound
  principal-scoped callers travel under global_legacy, payload /
  definition / variables cross-space claim refused); JARVIS node
  types, limits and error codes preserved.
- src/workflow/definition.py: Python judgement deleted, now
  adapter over src/dual_engine/workflow_definition.py; graph query
  helpers, runtime condition evaluation and template shape stay;
  core unavailable fails closed 503, never a fabricated definition.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine fourteenth batch A: bot patrol core (2026-12-19)
- sidecar/src/bot-patrol.ts: heartbeat watchdog decision form after
  packages/db/src/schema/heartbeat_run_watchdog_decisions.ts and
  doc/TASK-WATCHDOG.md
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/db and
  packages/shared package.json license=MIT, root LICENSE MIT, no
  enterprise/ee paths, no upstream root NOTICE). IPC bot.patrol
  with Space envelope guard (pump space_id is the envelope, unbound
  pumps travel under global_legacy, payload space_id/bot_space_id
  cross-space claim refused); JARVIS stall criteria and restart
  guardrail rules preserved verbatim.
- src/ai/bot_patrol.py: Python judgement deleted, now adapter over
  src/dual_engine/bot_patrol.py; persisted patrol state, pumps,
  audit and notifications stay Python; core unavailable fails
  closed (error entry, nothing restarted), never a fabricated
  verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine fifteenth batch A: audit reconcile core (2026-12-19)
- sidecar/src/audit-reconcile.ts: approval decision/validator form after
  packages/shared/src/validators/approval.ts and
  packages/db/src/schema/approvals.ts
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared and
  packages/db package.json license=MIT, root LICENSE MIT, no
  enterprise/ee paths, no upstream root NOTICE). IPC audit.reconcile
  with Space envelope guard (global nightly run travels under
  global_legacy, payload space_id/approval_space_id cross-space claim
  refused); JARVIS gap classification rules preserved verbatim.
- src/workflow/audit_reconciliation.py: Python judgement deleted, now
  adapter over src/dual_engine/audit_reconcile.py; store queries, event
  matching, chain verification execution and report file stay Python;
  core unavailable fails closed (nightly job raises and retries), never
  a fabricated zero-gap report.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine seventeenth batch A: knowledge abstention core (2026-12-19)
- sidecar/src/knowledge-abstention.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC knowledge.abstention with
  Space envelope guard (bound Space or global_legacy bucket,
  payload space_id/knowledge_space_id cross-space claim refused);
  JARVIS abstention rules preserved verbatim.
- src/knowledge/abstention.py: Python judgement deleted, now
  adapter over src/dual_engine/knowledge_abstention.py; env shape
  extraction, embedding, search and hit assembly stay Python;
  chunk content never crosses IPC; core unavailable fails closed
  (search raises), never a fabricated verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine eighteenth batch A: license assessment core (2026-12-19)
- sidecar/src/license-assessment.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC license.assessment with
  Space envelope guard (global_legacy bucket, payload
  space_id/license_space_id cross-space claim refused); JARVIS
  licence rules preserved verbatim.
- src/intel/licenses.py: Python judgement deleted, now adapter over
  src/dual_engine/license_assessment.py; GitHub fetching,
  candidate/proposal assembly and persistence stay Python; public
  LICENSE text crosses IPC, never user content; core unavailable
  fails closed (scan raises), never a fabricated allowed verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine nineteenth batch A: version change core (2026-12-19)
- sidecar/src/version-change.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC version.change with
  Space envelope guard (global_legacy bucket, payload
  space_id/change_space_id cross-space claim refused); JARVIS
  version-change rules preserved verbatim.
- src/intel/changes.py: Python judgement deleted, now adapter over
  src/dual_engine/version_change.py; GitHub fetching,
  snapshot/change persistence and report assembly stay Python;
  version/tag/commit public metadata crosses IPC, never user
  content; core unavailable fails closed (scan raises), never a
  fabricated change verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twentieth batch A: intel proposal core (2026-12-19)
- sidecar/src/intel-proposal.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC intel.proposal with
  Space envelope guard (global_legacy bucket, payload
  space_id/proposal_space_id cross-space claim refused); JARVIS
  intel-proposal rules preserved verbatim.
- src/intel/proposals.py: Python judgement deleted, now adapter over
  src/dual_engine/intel_proposal.py; GitHub fetching,
  gap analysis, proposal persistence and report assembly stay
  Python; candidate name/repo, licence conclusion and gap
  statuses public metadata crosses IPC, never user content; core
  unavailable fails closed (scan raises), never a fabricated
  proposal.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-first batch A: probation gate core (2026-12-19)
- sidecar/src/probation-gate.ts: approval decision/validator form after
  packages/shared/src/validators/approval.ts and
  packages/db/src/schema/approvals.ts
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared and
  packages/db package.json license=MIT, root LICENSE MIT, no
  enterprise/ee paths, no upstream root NOTICE). IPC probation.gate
  with Space envelope guard (global_legacy bucket, payload
  space_id/probation_space_id cross-space claim refused); JARVIS
  probation rules preserved verbatim.
- src/ai/probation.py: Python judgement deleted, now adapter over
  src/dual_engine/probation_gate.py; Bot record, approval workflow
  submit/decide, pending bookkeeping, history events, audit and
  persistence stay Python; state/counters/action kind-risk
  enums/pending statuses cross IPC, never bot
  key/summary/approver/reason; core unavailable fails closed
  (nothing allowed/submitted/counted).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-second batch A: intel capability core (2026-12-19)
- sidecar/src/intel-capability.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC intel.capability with Space
  envelope guard (global_legacy bucket, payload
  space_id/capability_space_id cross-space claim refused); JARVIS
  capability-gap rules preserved verbatim (4822-case differential
  parity vs deleted Python, 0 mismatches).
- src/intel/capabilities.py: Python judgement deleted, now adapter
  over src/dual_engine/intel_capability.py; capability-map file
  reading, GitHub fetching, gap persistence and report assembly
  stay Python; candidate name/description/topics/repo and in-repo
  capability map text cross IPC, never user content or
  credentials; core unavailable fails closed (scan raises, no gap
  record fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-third batch A: vendor preset core (2026-12-19)
- sidecar/src/vendor-preset.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC vendor.preset with Space
  envelope guard (global_legacy bucket, payload
  space_id/preset_space_id cross-space claim refused); JARVIS
  vendor preset rules preserved verbatim (5300-case differential
  parity vs deleted Python, 0 mismatches).
- src/ai/vendor_presets.py: Python judgement deleted, now adapter
  over src/dual_engine/vendor_preset.py; preset tables, custom
  overlay file reading/writing and gateway endpoint stay Python;
  preset ids/labels/base_urls/model names cross IPC, an api_key
  value never does (key names only); core unavailable fails
  closed (validation raises, registration refused before any
  overlay write, no problem list fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-fourth batch A: series forecast core (2026-12-19)
- sidecar/src/series-forecast.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC forecast.series with Space
  envelope guard (global_legacy bucket, payload
  space_id/forecast_space_id cross-space claim refused); JARVIS
  series forecast rules preserved verbatim (4299-case differential
  parity vs deleted Python, 0 mismatches; exact 1% trend boundary
  follows the stated rule where the deleted numpy SVD fit rounded
  either way).
- src/common/forecast.py: Python judgement deleted including numpy
  least squares, now adapter over src/dual_engine/series_forecast.py;
  series sources stay Python; only numeric samples and step count
  cross IPC, string sample content never does; core unavailable
  fails closed (forecast raises, no projection fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-fifth batch A: descriptive stats core (2026-12-19)
- sidecar/src/descriptive-stats.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC stats.descriptive with Space
  envelope guard (global_legacy bucket, payload
  space_id/stats_space_id cross-space claim refused); JARVIS
  descriptive statistics rules preserved verbatim (3132-case
  differential parity vs deleted Python, 0 mismatches, floats
  bitwise identical).
- src/common/descriptive_stats.py: Python judgement deleted
  including numpy mean/median/std, now adapter over
  src/dual_engine/descriptive_stats.py; sample sources stay
  Python; only numeric samples and threshold cross IPC, string
  sample content never does; core unavailable fails closed
  (statistics call raises, no summary fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-sixth batch A: artifact report core (2026-12-19)
- sidecar/src/artifact-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC artifacts.report with Space
  envelope guard (global_legacy bucket, payload
  space_id/artifact_space_id cross-space claim refused); JARVIS
  artifact report rules preserved verbatim (2700-case differential
  parity vs deleted Python, 0 mismatches).
- src/artifacts/report.py: Python judgement deleted, now adapter
  over src/dual_engine/artifact_report.py; artifact index,
  filesystem verification, journal reading and text assembly stay
  Python; only encoded facts (integer ids with string-sort ranks,
  versions, sizes, existence and status enums) cross IPC, never a
  file path, hash value, execution id or file content; core
  unavailable fails closed (report call raises, no usage summary
  or suggestion list fabricated); suggestions never delete
  anything.

## Dual-engine twenty-seventh batch A: rate judgement core (2026-12-19)
- sidecar/src/rate-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC rate.judgement with Space
  envelope guard (global_legacy bucket, payload
  space_id/rate_space_id cross-space claim refused); JARVIS
  success-rate rules preserved verbatim (3808-case differential
  parity vs deleted Python, 0 mismatches).
- src/common/rate_judgement.py: Python judgement deleted, now
  adapter over src/dual_engine/rate_judgement.py; count sources
  (evolution benchmarks, skill approval counts, team task
  projections, routing-quality ledger) stay Python; only the two
  counts and the baseline number cross IPC, never user content
  or a credential; core unavailable fails closed (judgement call
  raises, no verdict fabricated).
## Dual-engine twenty-eighth batch A: evaluation metrics core (2026-12-19)
- sidecar/src/evaluation-metrics.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.metrics with Space
  envelope guard (global_legacy bucket, payload
  space_id/metrics_space_id cross-space claim refused); JARVIS
  numeric evaluation-metrics rules preserved verbatim (6235-case
  differential parity vs deleted Python, 0 mismatches).
- src/evaluation/metrics.py: Python judgement deleted, now
  adapter over src/dual_engine/evaluation_metrics.py; evaluation data
  stays Python; labels/items identity-encoded to integer codes,
  only codes/counts/scores/averaging enum cross IPC, never label
  text, user content or a credential; text metrics stay Python;
  core unavailable fails closed (metrics call raises, no score
  fabricated).
## Dual-engine twenty-ninth batch A: agreement metrics core (2026-12-19)
- sidecar/src/agreement-metrics.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.agreement with Space
  envelope guard (global_legacy bucket, payload
  space_id/agreement_space_id cross-space claim refused); JARVIS
  inter-annotator agreement rules preserved verbatim (4700-case
  differential parity vs deleted Python, 0 mismatches).
- src/evaluation/human_eval.py: Python judgement deleted, now
  adapter over src/dual_engine/agreement_metrics.py; annotation data
  stays Python; labels identity-encoded to integer codes in
  first-appearance order, only codes and numeric ratings cross IPC,
  never label text, user content or a credential; mean aggregation
  stays in the descriptive-stats core; core unavailable fails closed
  (agreement call raises, no score fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirtieth batch A: ops token report core (2026-12-20)
- sidecar/src/ops-token-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.token_report with Space
  envelope guard (global_legacy bucket, payload
  space_id/ops_space_id cross-space claim refused); JARVIS
  ops token report rules preserved verbatim (1800-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/ops_token_report.py; usage rows
  stay Python; Bot/model names identity-encoded to integer codes
  and day strings to lexicographic ranks, only codes, ranks and
  numeric facts cross IPC, never a name, user content or a
  credential; core unavailable fails closed
  (report call raises, no report fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-first batch A: eval report core (2026-12-20)
- sidecar/src/evaluation-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.report with Space
  envelope guard (global_legacy bucket, payload
  space_id/eval_report_space_id cross-space claim refused); JARVIS
  evaluation report rules preserved verbatim (1500-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/eval_report.py: Python judgement deleted, now
  adapter over src/dual_engine/eval_report.py; evaluation history
  stays Python; feedback text and goal ids identity-encoded to
  integer codes and timestamps to epoch facts, only codes, epochs,
  scores and flags cross IPC, never feedback text, a goal id, user
  content or a credential; core unavailable fails closed
  (report call raises, no report fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-second batch A: fleet status core (2026-12-20)
- sidecar/src/fleet-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC fleet.status with Space
  envelope guard (global_legacy bucket, payload
  space_id/fleet_status_space_id cross-space claim refused); JARVIS
  fleet status rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/fleet_status.py: Python judgement deleted, now
  adapter over src/dual_engine/fleet_status.py; every source store
  stays Python; bot/routine/circuit identities never cross IPC,
  only probation-state and ledger-status integer codes, flags and
  typed counts, never a name, an id, user content or a
  credential; degraded section crosses as null and counts zero in
  headline; core unavailable fails closed
  (fleet call raises, no view fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-third batch A: radar assessment core (2026-12-20)
- sidecar/src/radar-assessment.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC radar.assessment with Space
  envelope guard (signal Space / global_legacy bucket, payload
  space_id/radar_assessment_space_id cross-space claim refused);
  JARVIS radar verdict rules preserved verbatim (3100-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/opportunity_radar.py: Python judgement deleted, now
  adapter over src/dual_engine/radar_assessment.py; signal ledger,
  fingerprinting, forecast/z-score cores, finding construction and
  plan text stay Python; signal labels, Space ids, goal ids and
  file paths never cross IPC, only integer codes, interval indices
  with epoch facts, flags and the confidence number, never a name,
  an id, user content or a credential; core unavailable fails
  closed (assessment raises, scan records an error finding, no
  verdict fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-fourth batch A: cost anomaly core (2026-12-20)
- sidecar/src/cost-anomaly.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC cost.anomaly with Space
  envelope guard (global_legacy bucket, payload
  space_id/cost_anomaly_space_id cross-space claim refused);
  statistics delegated inside TS to descriptive-stats core (no
  second formula); JARVIS cost-anomaly tier rules preserved
  verbatim (2000-case differential parity vs deleted Python, 0
  mismatches).
- src/ai/cost_anomaly.py: Python judgement deleted, now adapter
  over src/dual_engine/cost_anomaly.py; usage-row aggregation,
  report construction and ops single-ledger pause stay Python;
  bot identities and day strings never cross IPC, only integer
  bot indices, daily cost series and known/unknown row counts,
  never a name, an id, user content or a credential; core
  unavailable fails closed (scan raises, probe error tier,
  scan_and_pause pauses nobody, no verdict fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-fifth batch A: sizing estimate core (2026-12-20)
- sidecar/src/sizing-estimate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC sizing.estimate with Space
  envelope guard (global_legacy bucket, payload
  space_id/sizing_estimate_space_id cross-space claim refused);
  JARVIS sizing-estimate rules preserved verbatim (2001-case
  differential parity vs deleted Python, 0 mismatches).
- src/benchmarks/sizing.py: Python judgement deleted, now adapter
  over src/dual_engine/sizing_estimate.py; benchmark harness
  measurement and CLI surface stay Python; only numeric facts
  cross IPC, never a name, an id, user content or a credential;
  core unavailable fails closed (estimate raises, no projection
  fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-sixth batch A: l10k benchmark core (2026-12-20)
- sidecar/src/l10k-benchmark.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC l10k.benchmark with Space
  envelope guard (global_legacy bucket, payload
  space_id/l10k_benchmark_space_id cross-space claim refused);
  JARVIS l10k-benchmark rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/l10k.py: Python judgement deleted, now adapter
  over src/dual_engine/l10k_benchmark.py; registry state, id
  allocation and audit trail stay Python; only level codes,
  flags and numeric facts cross IPC, never a task name, an id,
  user content or a credential; core unavailable fails closed
  (call raises, no verdict fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-seventh batch A: planner contract core (2026-12-20)
- sidecar/src/planner-contract.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC planner.contract with Space
  envelope guard (global_legacy bucket, payload
  space_id/planner_contract_space_id cross-space claim refused);
  JARVIS planner-contract rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/planner_contract.py: Python judgement deleted, now adapter
  over src/dual_engine/planner_contract.py; decomposition, registry
  introspection and error surface stay Python; only capability ids,
  required-input key names and input presence flags cross IPC, never
  a task name, a goal id, an input value, user content or a
  credential; core unavailable fails closed (decompose raises, no
  passing verdict fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-eighth batch A: key limit core (2026-12-20)
- sidecar/src/key-limit.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC key.limit with Space
  envelope guard (global_legacy bucket, payload
  space_id/key_limit_space_id cross-space claim refused);
  JARVIS key-limit rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/key_limits.py: Python judgement deleted, now adapter
  over src/dual_engine/key_limit.py; limit store, spend ledger
  read, limit_exceeded status write + audit and detail wording
  stay Python; only status enum, allowed model ids, requested
  model id, cap/cost numbers and period days cross IPC, never a
  config id, never Key material, never user content; core
  unavailable fails closed (a Key with a limit row blocked
  KEY_LIMIT_EVALUATION_UNAVAILABLE, no allowed verdict
  fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-ninth batch A: governance dispatch core (2026-12-20)
- sidecar/src/governance-dispatch.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC governance.dispatch with
  Space envelope guard (global_legacy bucket, payload
  space_id/governance_dispatch_space_id cross-space claim refused);
  JARVIS governance-dispatch rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/governance_control.py: Python judgement deleted, now
  adapter over src/dual_engine/governance_dispatch.py; persisted
  governance state, audit chain and credential scrubbing stay
  Python; only the level string and the tool name cross IPC,
  never user content, never credentials, never a Bot key; core
  unavailable fails closed (classify/tool-category raise 503
  GovernanceError, whitelist default denies, no fabricated
  verdict).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine fortieth batch A: automation gate core (2026-12-20)
- sidecar/src/automation-gate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC automation.gate with
  Space envelope guard (global_legacy bucket, payload
  space_id/automation_gate_space_id cross-space claim refused);
  JARVIS automation-gate rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/automation/gate.py + src/automation/observe.py: Python
  judgement deleted, now adapters over
  src/dual_engine/automation_gate.py; config/env reading,
  identity resolution, Space membership and per-Space desktop
  switch stay Python (old short-circuit order); only env config
  values, backend names, principal presence+kind and Space
  presence+member/desktop booleans cross IPC, never a principal
  name, never a space_id; core unavailable fails closed
  (allowed=false, reason=core_unavailable, no fabricated open
  gate).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-first batch A: resource steward core (2026-12-20)
- sidecar/src/resource-steward.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC resource.steward with
  Space envelope guard (global_legacy bucket, payload
  space_id/resource_steward_space_id cross-space claim refused);
  JARVIS resource-steward rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/resource_steward.py: Python judgement deleted, now the
  adapter over src/dual_engine/resource_steward.py; psutil
  sampling, activity timestamps, sample cache and hysteresis
  state storage stay Python; only cpu/mem percentages,
  owner-signal ages, hysteresis state and task-weight kind+value
  cross IPC, never a path, never a timestamp; sampling failure
  stays conservatively normal without fabricated numbers; core
  unavailable fails closed (level=strained, throttle=defer,
  reason=core_unavailable, no fabricated calm verdict).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-second batch A: retention policy core (2026-12-20)
- sidecar/src/retention-policy.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC retention.policy with
  Space envelope guard (global_legacy bucket, payload
  space_id/retention_policy_space_id cross-space claim refused);
  JARVIS retention-policy rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/kernels/retention/policy.py: Python judgement deleted, now
  the adapter over src/dual_engine/retention_policy.py; record/hold
  registries, archival target, metrics and manager hard guard stay
  Python; only policy kind, under-hold boolean, lifecycle state,
  configured mode, record class, age in days and delete horizon
  cross IPC, never a record id, hold id, timestamp or path; core
  unavailable fails closed (keep, reason=core_unavailable, no
  fabricated archive or delete verdict).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-third batch A: retention planning core (2026-12-20)
- sidecar/src/retention-planning.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC retention.planning with
  Space envelope guard (global_legacy bucket, payload
  space_id/retention_planning_space_id cross-space claim refused);
  JARVIS retention-planning rules preserved verbatim (1272-case
  differential parity vs deleted Python, 0 mismatches).
- src/kernels/retention/config.py + capacity.py: Python judgement
  deleted, now adapters over src/dual_engine/retention_planning.py;
  environment read, record registry, CapacityReport state and
  warning accumulation stay Python; only operator config spec
  string, record count, average record bytes, storage limit,
  headroom ratio and warn ratio cross IPC, never a record id, hold
  id, timestamp, path or record content; core unavailable fails
  closed (parse NO_DELETE safe default, estimate raises,
  check_thresholds warns core_unavailable, no fabricated delete
  horizon or capacity number).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-fourth batch A: avatar presentation core (2026-12-20)
- sidecar/src/avatar-presentation.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC avatar.presentation with
  Space envelope guard (global_legacy bucket, payload
  space_id/avatar_presentation_space_id cross-space claim refused);
  JARVIS avatar-presentation rules preserved verbatim (4680-case
  differential parity vs deleted Python, 0 mismatches).
- src/avatar_state/presentation.py: Python judgement deleted, now
  adapter over src/dual_engine/avatar_presentation.py; avatar
  identity, state engine, STATE_LABELS_ZH label authority and
  detail values stay Python; only mascot index, state enum and
  collaborating boolean cross IPC (batched), never an avatar_id,
  bot id, waiting prompt, blocked reason or waiting-on name; core
  unavailable fails closed (call raises, no fabricated
  presentation).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-fifth batch A: update channel core (2026-12-20)
- sidecar/src/update-channel.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC update.channel with
  Space envelope guard (global_legacy bucket, payload
  space_id/update_channel_space_id cross-space claim refused);
  JARVIS update-channel rules preserved verbatim (4679-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/channels.py: Python judgement deleted, now
  adapter over src/dual_engine/update_channel.py; release
  manifest, signature verification, download and install stay
  Python; only channel value, version string and explicit
  manifest channel value cross IPC (batched), never a manifest
  URL, signature, file path or credential; core unavailable
  fails closed (call raises, no fabricated channel verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-sixth batch A: update policy core (2026-12-20)
- sidecar/src/update-policy.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC update.policy with
  Space envelope guard (global_legacy bucket, payload
  space_id/update_policy_space_id cross-space claim refused);
  JARVIS update-policy rules preserved verbatim (1066-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/autoupdate.py: Python judgement deleted, now
  adapter over src/dual_engine/update_policy.py; release
  manifest, signature verification, download and install stay
  Python; only operator policy value, allow-unsigned value,
  check status enum, has-release and signature-verified
  booleans cross IPC, never a version string, manifest URL,
  signature, file path or credential; core unavailable
  fails closed (call raises, no fabricated policy verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-seventh batch A: release record core (2026-12-20)
- sidecar/src/release-record.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC release.record with
  Space envelope guard (global_legacy bucket, payload
  space_id/release_record_space_id cross-space claim refused);
  JARVIS release-record rules preserved verbatim (16903-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/release_record.py: Python judgement deleted, now
  adapter over src/dual_engine/release_record.py; record,
  acceptance/eight-piece texts, strict semver parsing via
  packaging and CLI stay Python; only version strings with
  parsed triples, commit and sha256 strings, per-field empty
  booleans, change-entry count and acceptance boolean arrays
  cross IPC, never a record field value, change text, file
  path or credential; core unavailable fails closed (call
  raises, no fabricated valid record).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-eighth batch A: compat matrix core (2026-12-20)
- sidecar/src/compat-matrix.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC compat.matrix with
  Space envelope guard (global_legacy bucket, payload
  space_id/compat_matrix_space_id cross-space claim refused);
  JARVIS compat-matrix rules preserved verbatim (6147-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/compat_matrix.py: Python judgement deleted, now
  adapter over src/dual_engine/compat_matrix.py; MATRIX table
  and markdown rendering stay Python; only surface enum values
  and note/evidence empty booleans cross IPC, never a
  component/note/evidence text, file path or credential; core
  unavailable fails closed (call raises, no fabricated valid
  matrix).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-ninth batch A: support ticket core (2026-12-20)
- sidecar/src/support-ticket.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC support.ticket with
  Space envelope guard (global_legacy bucket, payload
  space_id/support_ticket_space_id cross-space claim refused);
  JARVIS support-ticket rules preserved verbatim (3121-case
  differential parity vs deleted Python, 0 mismatches).
- src/support/tickets.py: Python judgement deleted, now
  adapter over src/dual_engine/support_ticket.py; JSON store,
  ticket ids, timestamps and history assembly stay Python;
  only subject/category empty booleans, status enum values and
  created_at string-sort ranks cross IPC, never a
  subject/body/category/reporter text, ticket id, file path
  or credential; core unavailable fails closed (call raises,
  no fabricated ticket verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fiftieth batch A: plugin migration core (2026-12-20)
- sidecar/src/plugin-migration.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC plugin.migration with
  Space envelope guard (global_legacy bucket, payload
  space_id/plugin_migration_space_id cross-space claim refused);
  JARVIS plugin-migration rules preserved verbatim (4896-case
  differential parity vs deleted Python, 0 mismatches).
- src/gateway/plugin_migration.py: Python judgement deleted, now
  adapter over src/dual_engine/plugin_migration.py; AST analysis,
  inventory and conversion stay Python; only presence booleans
  cross IPC, never a plugin name, import/call/attribute name,
  source text, file path or credential; core unavailable fails
  closed (call raises, no fabricated migratability verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-first batch A: twa status core (2026-12-20)
- sidecar/src/twa-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC twa.status with
  Space envelope guard (global_legacy bucket, payload
  space_id/twa_status_space_id cross-space claim refused);
  JARVIS twa-status rules preserved verbatim (1527-case
  differential parity vs deleted Python, 0 mismatches).
- src/twa/status.py: Python judgement deleted, now
  adapter over src/dual_engine/twa_status.py; file reads,
  JSON parsing and user-facing texts stay Python; only
  presence/marker booleans and icon sizes/purpose cross IPC,
  never a host value, fingerprint value, package id, file
  path or keystore material; core unavailable fails
  closed (call raises, no fabricated readiness verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-second batch A: voice settings core (2026-12-20)
- sidecar/src/voice-settings.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC voice.settings with
  Space envelope guard (global_legacy bucket, payload
  space_id/voice_settings_space_id cross-space claim refused);
  JARVIS voice-settings rules preserved verbatim (24161-case
  differential parity vs deleted Python, 0 mismatches).
- src/voice/settings.py: Python judgement deleted, now
  adapter over src/dual_engine/voice_settings.py; file
  reads/writes, JSON parsing and user-facing error texts stay
  Python; only typed facts (value kind plus numeric value)
  and the raw environment string cross IPC, never a file
  path, audio, transcript or credential; core unavailable
  fails closed (call raises, no fabricated tuning verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-third batch A: goal notify core (2026-12-20)
- sidecar/src/goal-notify.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC goal.notify with
  Space envelope guard (global_legacy bucket, payload
  space_id/goal_notify_space_id cross-space claim refused);
  JARVIS goal-notify rules preserved verbatim (303072-case
  differential parity vs deleted Python, 0 mismatches).
- src/tasks/goal_notify.py: Python judgement deleted, now
  adapter over src/dual_engine/goal_notify.py; goal text,
  artifact paths, needs-artifact text scan, notification
  wording and delivery stay Python; only typed facts (value
  kinds, numeric values, system state/status enum strings
  and presence booleans) cross IPC, never a goal id, goal
  text, artifact path or credential; core unavailable
  fails closed (call raises, no fabricated notification
  verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-fourth batch A: push ledger core (2026-12-20)
- sidecar/src/push-ledger.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC push.ledger with
  Space envelope guard (global_legacy bucket, payload
  space_id/push_ledger_space_id cross-space claim refused);
  JARVIS push-ledger rules preserved verbatim (20863-case
  differential parity vs deleted Python, 0 mismatches).
- src/tasks/push_ledger.py: Python judgement deleted, now
  adapter over src/dual_engine/push_ledger.py; kind, item id,
  notification text, url, tag, account, sending, ledger file
  IO and entry assembly stay Python; only typed facts
  (presence booleans, value kinds, numeric values and the
  sender system reason string) cross IPC, never an item id,
  title, body, url, tag, account or credential; core
  unavailable fails closed (nothing sent, dedup slot not
  burned, no fabricated push verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-fifth batch A: backend-d status core (2026-12-20)
- sidecar/src/backend-d-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.backend_d with
  Space envelope guard (global_legacy bucket, payload
  space_id/backend_d_status_space_id cross-space claim refused);
  JARVIS backend-d-status rules preserved verbatim (91769-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/backend_d_status.py; probes,
  labels, sources and user-facing detail strings stay Python;
  only typed facts (presence/ready booleans, category day
  values, alert/anomaly/unknown counts, the cost scan system
  tier string and drill pass/total counts) cross IPC, never a
  bot name, file path or credential; core unavailable fails
  closed (call raises, no fabricated status verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-sixth batch A: ops overview core (2026-12-20)
- sidecar/src/ops-overview.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.overview with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_overview_space_id cross-space claim refused);
  JARVIS ops-overview rules preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/ops_overview.py; data sources
  and item id/title/bot id stay Python; only typed facts
  (numeric value facts, is-today booleans, system
  outcome/event-type strings, bucket counts and
  identity-encoded id codes) cross IPC, never an item id,
  title, bot id or credential; core unavailable fails
  closed (call raises, no fabricated overview verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-seventh batch A: daily summary core (2026-12-20)
- sidecar/src/daily-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.daily_summary with
  Space envelope guard (global_legacy bucket, payload
  space_id/daily_summary_space_id cross-space claim refused);
  JARVIS daily-summary rules preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).
- src/tasks/daily_summary.py: Python judgement deleted, now
  adapter over src/dual_engine/daily_summary.py; data sources,
  archive/scheduler, owner-text rendering and bot names stay
  Python; only typed facts
  (is-target-day booleans, numeric value facts,
  identity-encoded bot codes with sort ranks, system
  outcome/event-type strings) cross IPC, never a bot name,
  item id/title, audit principal or credential; core
  unavailable fails closed (call raises, no fabricated
  summary verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-eighth batch A: balance alerts core (2026-12-20)
- sidecar/src/balance-alerts.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.balance_alerts with
  Space envelope guard (global_legacy bucket, payload
  space_id/balance_alerts_space_id cross-space claim refused);
  JARVIS balance-alerts rules preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/balance_alerts.py; ops state
  store, usage rows and provider names stay Python; only
  typed facts (identity-encoded provider codes with sort
  ranks, numeric value facts for cost / spend cap / alert
  ratio, cost-complete truthiness boolean, auto-recharge
  flag) cross IPC, never a provider name or credential;
  core unavailable fails closed (call raises, no fabricated
  alert verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-ninth batch A: search fusion core (2026-12-20)
- sidecar/src/search-fusion.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC search.fusion with
  Space envelope guard (caller Space or global_legacy bucket,
  payload space_id/search_fusion_space_id cross-space claim
  refused); JARVIS search-fusion rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
- src/common/backend_suggest_a.py + src/knowledge/vector_store.py:
  Python judgements deleted, now adapters over
  src/dual_engine/search_fusion.py; chunk ids and document
  text stay Python; only typed facts (identity-encoded chunk
  codes with sort ranks, numeric value facts for rrf_k and
  lexical weights) cross IPC, never a chunk id, document
  text or credential; core unavailable fails closed (call
  raises, no fabricated fusion ordering).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine sixtieth batch A: evidence chain core (2026-12-20)
- sidecar/src/evidence-chain.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evidence.chain with
  Space envelope guard (caller Space or global_legacy bucket,
  payload space_id/evidence_chain_space_id cross-space claim
  refused); JARVIS evidence-chain rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
- src/ai/evidence_chain.py: Python judgement deleted, now an
  adapter over src/dual_engine/evidence_chain.py; claim text,
  excerpts, values, topics, URLs and ids stay Python; only
  typed facts (hostname without path/query/credential,
  provider name, per-source valid/stance/excerpt-contains-
  value booleans, identity-encoded topic/value codes with
  value sort ranks) cross IPC, never claim or excerpt text
  or a credential; core unavailable fails closed (call
  raises, no fabricated evidence verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine sixty-first batch A: dashboard analytics core (2026-12-20)
- sidecar/src/dashboard-analytics.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC dashboard.analytics with
  Space envelope guard (global_legacy bucket,
  payload space_id/dashboard_analytics_space_id cross-space claim
  refused); JARVIS dashboard-analytics rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
- src/gateway/dashboard.py: Python judgement deleted, now an
  adapter over src/dual_engine/dashboard_analytics.py; audit
  rows, dates and principals stay Python; only typed facts
  (bucket index per event, system event_type/outcome strings,
  breakdown key strings and numeric value facts) cross IPC,
  never an audit payload, principal id or credential; core
  unavailable fails closed (call raises, no fabricated chart
  aggregation).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine sixty-second batch A: usage grouping core (2026-12-20)
- sidecar/src/usage-grouping.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC usage.grouping with
  Space envelope guard (explicit endpoint Space or
  global_legacy bucket, payload
  space_id/usage_grouping_space_id cross-space claim
  refused); JARVIS usage-grouping rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-third batch A: ledger drilldown core (2026-12-20)
- sidecar/src/ledger-drilldown.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.drilldown with
  Space envelope guard (global_legacy bucket, payload
  space_id/ledger_drilldown_space_id cross-space claim
  refused); JARVIS ledger-drilldown rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-fourth batch A: ops activity core (2026-12-20)
- sidecar/src/ops-activity.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.activity with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_activity_space_id cross-space claim
  refused); JARVIS ops-activity rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-fifth batch A: ops guard core (2026-12-20)
- sidecar/src/ops-guard.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.guard with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_guard_space_id cross-space claim
  refused); JARVIS ops-guard rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-sixth batch A: ops fleet core (2026-12-20)
- sidecar/src/ops-fleet.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.fleet with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_fleet_space_id cross-space claim
  refused); JARVIS ops-fleet rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-seventh batch A: rss status core (2026-12-20)
- sidecar/src/rss-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC rss.status with
  Space envelope guard (caller's real Space, payload
  space_id/rss_status_space_id cross-space claim
  refused); JARVIS rss-status rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-eighth batch A: connectivity status core (2026-12-20)
- sidecar/src/connectivity-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC connectivity.status with
  Space envelope guard (global_legacy bucket, payload
  space_id/connectivity_status_space_id cross-space claim
  refused); JARVIS connectivity-status rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-ninth batch A: reasoning params core (2026-12-20)
- sidecar/src/reasoning-params.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC reasoning.params with
  Space envelope guard (global_legacy bucket, payload
  space_id/reasoning_params_space_id cross-space claim
  refused); JARVIS reasoning-params rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventieth batch A: model pick core (2026-12-20)
- sidecar/src/model-pick.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC model.pick with
  Space envelope guard (global_legacy bucket, payload
  space_id/model_pick_space_id cross-space claim
  refused); JARVIS model-pick rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-first batch A: routing quality core (2026-12-20)
- sidecar/src/routing-quality.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC routing.quality with
  Space envelope guard (global_legacy bucket, payload
  space_id/routing_quality_space_id cross-space claim
  refused); JARVIS routing-quality rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-second batch A: verification verdict core (2026-12-20)
- sidecar/src/verification-verdict.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC verification.verdict with
  Space envelope guard (global_legacy bucket, payload
  space_id/verification_verdict_space_id cross-space claim
  refused); JARVIS verification verdict rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-third batch A: roster payload core (2026-12-20)
- sidecar/src/roster-payload.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC roster.payload with
  Space envelope guard (global_legacy bucket, payload
  space_id/roster_payload_space_id cross-space claim
  refused); JARVIS roster payload rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-fourth batch A: local model core (2026-12-20)
- sidecar/src/local-model.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC local.model with
  Space envelope guard (global_legacy bucket, payload
  space_id/local_model_space_id cross-space claim
  refused); JARVIS local model rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-fifth batch A: status render core (2026-12-20)
- sidecar/src/status-render.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC status.render with
  Space envelope guard (global_legacy bucket, payload
  space_id/status_render_space_id cross-space claim
  refused); JARVIS status render rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-sixth batch A: health judgement core (2026-12-20)
- sidecar/src/health-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC health.judgement with
  Space envelope guard (global_legacy bucket, payload
  space_id/health_judgement_space_id cross-space claim
  refused); JARVIS health judgement rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-seventh batch A: benchmark judgement core (2026-12-20)
- sidecar/src/benchmark-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC benchmark.judgement with
  Space envelope guard (global_legacy bucket, payload
  space_id/benchmark_judgement_space_id cross-space claim
  refused); JARVIS benchmark judgement rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-ninth batch A: knowledge gate core (2026-12-20)
- sidecar/src/knowledge-gate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC knowledge.gate with
  Space envelope guard (global_legacy bucket, payload
  space_id/knowledge_gate_space_id cross-space claim
  refused); JARVIS knowledge gate rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine eightieth batch A: verification checklist core (2026-12-20)
- sidecar/src/verification-checklist.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC verification.checklist with
  Space envelope guard (global_legacy bucket, payload
  space_id/verification_checklist_space_id cross-space claim
  refused); JARVIS verification checklist rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine eighty-second batch A: golden gate core (2026-12-20)
- sidecar/src/golden-gate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC golden.gate with
  Space envelope guard (global_legacy bucket, payload
  space_id/golden_gate_space_id cross-space claim
  refused); JARVIS golden gate rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
  （Python 适配 src/dual_engine/golden_gate.py，
  黄金账本、状态提供方、形状抽取、detail/reason 文案与
  context 留 Python，
  仅 typed facts 进 IPC，detail 自由文本、分数、时间戳、
  考题名、凭证不进；
  global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（门禁 unknown/blocked）
  不编造 passed/no_baseline 判定
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-third batch A: alert rule core (2026-12-20)
- sidecar/src/alert-rule.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC alert.rule with
  Space envelope guard (global_legacy bucket, payload
  space_id/alert_rule_space_id cross-space claim
  refused); JARVIS alert rule criteria preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
+ Paperclip dual-engine alert rule — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/alert-rule.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  指标告警规则判定（阈值算子真值表、未知算子不触发、
  enabled 门、批量转移：缺指标跳过不恢复、新触发派发入
  历史、持续触发只刷新、恢复/禁用/未知算子自动恢复）
  自 Python observability/alerts/models.py 移入本核
  （Python 适配 src/dual_engine/alert_rule.py，
  规则注册表、告警构造文案、store 与通知派发留 Python，
  仅 typed facts 进 IPC，规则 id/名称/指标名/文案/tags/
  receiver/凭证不进；global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（不编造告警、
  不编造恢复、firing 状态不动）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-fourth batch A: deletion proof core (2026-12-20)
- sidecar/src/deletion-proof.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC deletion.proof with
  Space envelope guard (global_legacy bucket, payload
  space_id/deletion_proof_space_id cross-space claim
  refused); JARVIS deletion proof criteria preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
+ Paperclip dual-engine deletion proof — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/deletion-proof.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  删除回执判定（残留分档：残留图缺失或任一类未测为
  unknown、任一实测类为正为 present、否则 zero，
  不可恢复宣称只许 residual_zero；验证原因按固定序
  汇总：schema、摘要、Space 绑定、主体绑定、审计
  事件在位/回查/摘要/proof-id/hash；状态计数：
  回执过滤、分档计数、最近分档）
  自 Python reliability/deletion_proof.py 移入本核
  （Python 适配 src/dual_engine/deletion_proof.py，
  回执构造、规范化摘要、审计账本写/查与返回形状留
  Python，仅 typed facts 进 IPC，proof id/摘要/审计
  事件 id/hash/Space id/主体/actor/source 文本/计数/
  保留说明不进；global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（不签发回执、
  验证 not-ok、状态上抛）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-fifth batch A: breach window core (2026-12-20)
- sidecar/src/breach-window.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC breach.window with
  Space envelope guard (global_legacy bucket, payload
  space_id/breach_window_space_id cross-space claim
  refused); JARVIS breach window criteria preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
+ Paperclip dual-engine breach window — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/breach-window.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  breach 通知判定（期限推导：未设期限 0.0 哨兵含
  False/-0.0 按 detected_at + 法规窗口计算，GDPR
  72 小时 / HIPAA 60 天，显式期限原样保留；窗口
  成员：未知 breach 在窗外、已知 breach 仅当
  now < notification_deadline 严格小于才在窗内）
  自 Python compliance/breach.py 移入本核
  （Python 适配 src/dual_engine/breach_window.py，
  breach 记录与 manager 表留 Python，仅 typed facts
  进 IPC，breach id/描述/数据与 PHI 类别/主体数/
  官员文本不进；global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（记录构造与
  窗口查询上抛）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-sixth batch A: selfupgrade state core (2026-12-20)
- sidecar/src/selfupgrade-state.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC selfupgrade.state with
  Space envelope guard (global_legacy bucket, payload
  space_id/selfupgrade_state_space_id cross-space claim
  refused); JARVIS self-upgrade state-machine criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine selfupgrade state — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/selfupgrade-state.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  自升级状态机判定（十二合法状态/六瞬态、崩溃恢复
  瞬态计一次失败、失败计数+1 达上限 LOCKED 否则
  FAILED 且 journal 事件随判定、成功 DONE 清零、
  解锁须理由回 IDLE 清零、enter 未知状态拒绝）
  自 Python selfupgrade/state.py 移入本核
  （Python 适配 src/dual_engine/selfupgrade_state.py，
  快照落盘/历史/journal/known-good 留 Python，仅
  typed facts 进 IPC，attempt_id/last_error/detail/
  reason 文本/历史/路径不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（状态
  转移与崩溃恢复上抛）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-seventh batch A: backup retention core (2026-12-20)
- sidecar/src/backup-retention.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC backup.retention with
  Space envelope guard (global_legacy bucket, payload
  space_id/backup_retention_space_id cross-space claim
  refused); JARVIS backup retention criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine backup retention — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/backup-retention.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  备份留存判定（只判 completed/verified、按时间戳
  CPython timsort 排序含 nan、条数上限删最旧超出份、
  天数上限删严格过期份、both 取并集、未知策略不删、
  always_keep_full 保最新全量）
  自 Python backup/backup_manager.py 移入本核
  （Python 适配 src/dual_engine/backup_retention.py，
  备份注册表/元数据/文件/删除留 Python，仅
  typed facts 进 IPC，backup_id/路径/checksum/
  描述/父 id 不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（清理
  上抛、一份不删）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-eighth batch A: decision twin core (2026-12-20)
- sidecar/src/decision-twin.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC decision.twin with
  Space envelope guard (real Space or global_legacy bucket,
  payload space_id/decision_twin_space_id cross-space claim
  refused); JARVIS decision-twin criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine decision twin — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/decision-twin.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  决策孪生条目判定（add 同意门 consent is True→类别
  合法集→非空→500字上限顺序、delete 按 id 匹配删与
  删空清键、clear 计数、summary 三类计数未知类只入
  total、不可哈希存储类拒绝）
  自 Python ai/decision_twin.py 移入本核
  （Python 适配 src/dual_engine/decision_twin.py，
  记忆账本行留 Python，仅 typed facts 进 IPC，
  条目文本/id/关系内容不进；真实 Space 或
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（记录/
  删除/汇总上抛、不编造）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-ninth batch A: working memory core (2026-12-20)
- sidecar/src/working-memory.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC working.memory with
  global_legacy envelope guard (payload
  space_id/working_memory_space_id cross-space claim
  refused); JARVIS working-memory criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine working memory — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/working-memory.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  工作记忆判定（优先级权重/初始激活/衰减率三表、
  容量淘汰序、衰减与 critical 保底、active 过滤
  排序与 limit 切片、激活增减封顶、promote 只升
  不降、maintenance 选择、stats 分布与取整）
  自 Python ai/memory/working_memory.py 移入本核
  （Python 适配 src/dual_engine/working_memory.py，
  条目留 Python，仅 typed facts 进 IPC，
  内容/id/标签/类型名/来源不进；global_legacy
  信封），
  Python 判定已删、核心不可用 fail-closed（判定
  操作上抛、不添加不淘汰不编造）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninetieth batch A: golden regression core (2026-12-20)
- sidecar/src/golden-regression.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC golden.regression with
  global_legacy envelope guard (payload
  space_id/golden_regression_space_id cross-space claim
  refused); JARVIS golden-regression criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine golden regression — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/golden-regression.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  黄金回归判定（考题集校验顺序、status 基线类型与
  blocked/reasons 重算、run 缺输出/评分失败/无效分/
  加权分/must-pass/回落容差/no-baseline/blocked/
  eligible、生成失败、设基线资格、provider 缺失/
  mock/空答拒绝）
  自 Python evaluation/golden_regression.py 移入本核
  （Python 适配 src/dual_engine/golden_regression.py，
  考题集/输出/评分器/账本留 Python，仅 typed facts
  进 IPC，prompt/reference/regex/输出/模型名/账本
  原文不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（构造/
  status/run/设基线上抛、不编分不编通过不编基线）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-first batch A: model discovery core (2026-12-20)
- sidecar/src/model-discovery.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC model.discovery with
  global_legacy envelope guard (payload
  space_id/model_discovery_space_id cross-space claim
  refused); JARVIS model-discovery criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine model discovery — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/model-discovery.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  模型列表发现判定（请求目标路径选择、鉴权头名选择、
  超时钳制、失败 reason/detail 选择含拒绝 B 类特例、
  HTTP 状态分类、响应形状与条目解析 google methods
  过滤/models/ 前缀/ollama name|model/通用 id、去重
  保序、空列表 ollama local_model_missing 分流）
  自 Python ai/model_discovery.py 移入本核
  （Python 适配 src/dual_engine/model_discovery.py，
  base_url/Key/HTTP/目标校验/归一/分类器/文案留
  Python，仅 typed facts 进 IPC，base_url/模型名/
  Key/响应原文不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（不发
  请求、返回 manual 手填失败、不编模型列表）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-second batch A: separation audit core (2026-12-21)
- sidecar/src/separation-audit.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC upgrade.separation with
  global_legacy envelope guard (payload
  space_id/separation_audit_space_id cross-space claim
  refused); JARVIS separation-audit criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine separation audit — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/separation-audit.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  程序/数据分离判定（数据目录与程序目录相同/包含程序
  目录不合格、数据在程序目录内仅 protected 覆盖才便携
  合格、数据在外 separated、状态/备份在程序目录内同须
  protected 覆盖、layout 只由数据项定、ok 须全项过）
  自 Python upgrade/separation.py 移入本核
  （Python 适配 src/dual_engine/separation_audit.py，
  路径解析/相对路径/protected glob 事实与文案留
  Python，仅 typed facts 进 IPC，路径/相对路径/
  protected 模式不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（ok=False/
  layout=invalid，升级 apply 门拒绝，不编造 separated）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-third batch A: console contract core (2026-12-21)
- sidecar/src/console-contract.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC upgrade.console_contract with
  global_legacy envelope guard (payload
  space_id/console_contract_space_id cross-space claim
  refused); JARVIS console-contract criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine console contract — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/console-contract.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  前后端契约签章判定（build_stamp 双面 present-only、
  verify 判定序、health 运行契约、installed 适用性、
  条目选择）自 Python upgrade/console_contract.py 移入本核
  （Python 适配 src/dual_engine/console_contract.py，
  文件/ZIP IO、指纹、ast 提取、签章解析与文案留
  Python，仅 typed facts 进 IPC，路径/指纹/契约版本/
  发布版本/签章原文不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （FrontendContractError，升级/自检拒绝，不编造一致）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-fourth batch A: selfmod evidence core (2026-12-21)
- sidecar/src/selfmod-evidence.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC selfmod.evidence with
  global_legacy envelope guard (payload
  space_id/selfmod_evidence_space_id cross-space claim
  refused); JARVIS selfmod-evidence criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine selfmod evidence — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/selfmod-evidence.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  自进化证据件校验判定（必填字段、schema/result/stage 枚举、
  edits、G0–G14 十五门顺序与 status/reason、test exit_code、
  test/promote 审批、rollback_command、diff/content 哈希，
  问题顺序与 checked_fields 逐字保留，畸形 approvals 崩溃点
  以回码复现）自 Python selfmod/evidence.py 移入本核
  （Python 适配 src/dual_engine/selfmod_evidence.py，
  哈希计算、build/write/read 与文案留
  Python，仅 typed facts 进 IPC，diff 原文/proposal_id/
  approver/reason/路径/时间戳不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，G10/finalize 拒绝，不编造通过）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-fifth batch A: subtitle segments core (2026-12-21)
- sidecar/src/subtitle-segments.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC voice.subtitle_segments with
  global_legacy envelope guard (payload
  space_id/subtitle_segments_space_id cross-space claim
  refused); JARVIS subtitle-segments criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine subtitle segments — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/subtitle-segments.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  字幕段清洗判定（空文本段先跳过不验时间、字段转换错误序、
  0 <= start < end、(start, end) 稳定排序含 Python 元组/NaN 序、
  说话人标签号、毫秒 round 半偶含 NaN/inf 失败形）
  自 Python voice/subtitles.py 移入本核
  （Python 适配 src/dual_engine/subtitle_segments.py，
  段提取、字幕文本、pysubs2 序列化与文案留
  Python，仅 typed facts 进 IPC，字幕文本不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，字幕导出拒绝，不编造字幕）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-sixth batch A: safe name core (2026-12-21)
- sidecar/src/safe-name.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC export.safe_name with
  global_legacy envelope guard (payload
  space_id/safe_name_space_id cross-space claim
  refused); JARVIS safe-name criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine safe name — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/safe-name.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  导出文件名安全化判定（首尾 Python 空白剥离、非允许字符
  run 折叠单连字符、首尾 .- 剥离、120 码点截断、空回
  fallback、Windows 保留名首段 guard）
  自 Python common/safe_name.py 移入本核
  （Python 适配 src/dual_engine/safe_name.py，
  文件名本身、fallback 与导出打包留
  Python，仅 typed facts 进 IPC，文件名与 fallback 不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，导出拒绝，不编造文件名）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-seventh batch A: notify shorten core (2026-12-21)
- sidecar/src/notify-shorten.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC notify.shorten with
  global_legacy envelope guard (payload
  space_id/notify_shorten_space_id cross-space claim
  refused); JARVIS notify-shorten criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine notify shorten — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/notify-shorten.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  通知文案截断判定（Python 空白 split 折叠单空格、
  len<=limit 直回、value[:limit-1].rstrip() 加省略号、
  负/零 limit 切片怪癖、float/str limit 旧 TypeError 序）
  自 Python tasks/notify_text.py 移入本核
  （Python 适配 src/dual_engine/notify_shorten.py，
  通知原文与推送投递留
  Python，仅 typed facts 进 IPC，原文不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，通知拒绝，不编造文案）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-eighth batch A: briefing speech core (2026-12-21)
- sidecar/src/briefing-speech.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC briefing.speech with
  global_legacy envelope guard (payload
  space_id/briefing_speech_space_id cross-space claim
  refused); JARVIS briefing-speech criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine briefing speech — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/briefing-speech.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  简报朗读清洗/切段判定（MD 链接只留文案、URL 删除、
  行首列表标记删除、MD 标记删除、空白折叠 strip、
  句末标点切句、max_chars 硬切/装箱、
  float/str max 旧 TypeError 序，max<1 旧无限循环守卫）
  自 Python tasks/briefing_speech.py 移入本核
  （Python 适配 src/dual_engine/briefing_speech.py，
  简报原文、TTS 合成与播报状态留
  Python，仅 typed facts 进 IPC，原文不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，不编造播报文本）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。

## Dual-engine hundredth batch A: assignment select core (2026-12-21)
- sidecar/src/assignment-select.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC assignment.select with
  global_legacy envelope guard (payload
  space_id/assignment_select_space_id cross-space claim
  refused); JARVIS assignment-select criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine assignment select — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/assignment-select.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  成员派活选择判定（hidden 池过滤、预绑定保留/
  预绑定不在池拒绝不改派、required_skill 直配、
  task_type 岗位关键词直配、唯一命中直派、
  Lead chooser 阶段、信誉-负载打分与 order/id 平局序、
  本轮负载累计、失败换人判定、理由码、旧怪类型错误序）
  自 Python ai/orchestration.py 移入本核
  （Python 适配 src/dual_engine/assignment_select.py，
  任务/成员记录、Lead chooser 回调与 metadata 写回留
  Python，仅 typed facts 进 IPC，bot id 不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，不编造派活）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。

## Dual-engine 101st batch A: aggregate result core (2026-12-21)
- sidecar/src/aggregate-result.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC orchestration.aggregate with
  global_legacy envelope guard (payload
  space_id/aggregate_result_space_id cross-space claim
  refused); JARVIS aggregate-result criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 102nd batch A: skill usage core (2026-12-21)
- sidecar/src/skill-usage.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC skill.usage with
  global_legacy envelope guard (payload
  space_id/skill_usage_space_id cross-space claim
  refused); JARVIS skill-usage criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 103rd batch A: skill manifest core (2026-12-21)
- sidecar/src/skill-manifest.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC skill.manifest with
  global_legacy envelope guard (payload
  space_id/skill_manifest_space_id cross-space claim
  refused); JARVIS skill-manifest criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 104th batch A: economy billing core (2026-12-21)
- sidecar/src/economy-billing.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC economy.billing with
  global_legacy envelope guard (payload
  space_id/economy_billing_space_id cross-space claim
  refused); JARVIS economy-billing criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 105th batch A: usage report core (2026-12-21)
- sidecar/src/usage-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC usage.report with
  global_legacy envelope guard (payload
  space_id/usage_report_space_id cross-space claim
  refused); JARVIS usage-report criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 106th batch A: forecast presentation core (2026-12-21)
- sidecar/src/forecast-presentation.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC forecast.presentation with
  global_legacy envelope guard (payload
  space_id/forecast_presentation_space_id cross-space claim
  refused); JARVIS forecast-presentation criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 107th batch A: scenario defaults core (2026-12-21)
- sidecar/src/scenario-defaults.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.scenario_defaults
  with global_legacy envelope guard (payload
  space_id/scenario_defaults_space_id cross-space claim
  refused); JARVIS scenario-defaults criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 108th batch A: anomaly thresholds core (2026-12-21)
- sidecar/src/anomaly-thresholds.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.anomaly_thresholds
  with global_legacy envelope guard (payload
  space_id/anomaly_thresholds_space_id cross-space claim
  refused); JARVIS anomaly-thresholds criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 109th batch A: task dimensions core (2026-12-21)
- sidecar/src/task-dimensions.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.task_dimensions
  with global_legacy envelope guard (payload
  space_id/task_dimensions_space_id cross-space claim
  refused); JARVIS task-dimensions criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 110th batch A: usage spend core (2026-12-21)
- sidecar/src/usage-spend.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.usage_spend
  with global_legacy envelope guard (payload
  space_id/usage_spend_space_id cross-space claim
  refused); JARVIS usage-spend criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 111th batch A: evaluation aggregate core (2026-12-21)
- sidecar/src/evaluation-aggregate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.aggregate
  with global_legacy envelope guard (payload
  space_id/evaluation_aggregate_space_id cross-space claim
  refused); JARVIS evaluation-aggregate criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches beyond 19 cases within 4 ulp from C pow vs
  correctly rounded JS power, registered deviation).

## Dual-engine 112th batch A: memory sleep core (2026-12-21)
- sidecar/src/memory-sleep.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC memory.sleep
  with global_legacy envelope guard (payload
  space_id/memory_sleep_space_id cross-space claim
  refused); JARVIS memory-sleep criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 113th batch A: death diagnosis core (2026-12-21)
- sidecar/src/death-diagnosis.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC death.diagnosis
  with global_legacy envelope guard (payload
  space_id/death_diagnosis_space_id cross-space claim
  refused); JARVIS death-diagnosis criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 114th batch A: teach draft core (2026-12-21)
- sidecar/src/teach-draft.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC teach.draft
  with global_legacy envelope guard (payload
  space_id/teach_draft_space_id cross-space claim
  refused); JARVIS teach-draft criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 115th batch A: log cluster core (2026-12-21)
- sidecar/src/log-cluster.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC log.cluster
  with real Space envelope guard (payload
  space_id/log_cluster_space_id cross-space claim
  refused); JARVIS log-cluster criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 116th batch A: contract expiry core (2026-12-21)
- sidecar/src/contract-expiry.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC contract.expiry
  with real Space envelope guard for ledger ops and
  global_legacy envelope for the cross-Space patrol poll
  (payload space_id/contract_expiry_space_id cross-space claim
  refused); JARVIS contract-expiry criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 117th batch A: inbox triage core (2026-12-21)
- sidecar/src/inbox-triage.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC inbox.triage
  under the global_legacy envelope (payload
  space_id/inbox_triage_space_id cross-space claim
  refused); JARVIS inbox-triage criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 118th batch A: ledger judgement core (2026-12-21)
- sidecar/src/ledger-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ledger.judgement
  under the global_legacy envelope (payload
  space_id/ledger_judgement_space_id cross-space claim
  refused); JARVIS ledger-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 119th batch A: document limits core (2026-12-21)
- sidecar/src/document-limits.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC documents.limits
  under the global_legacy envelope (payload
  space_id/document_limits_space_id cross-space claim
  refused); JARVIS document-limits criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 120th batch A: MCP preset core (2026-12-21)
- sidecar/src/mcp-preset.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC mcp.presets
  under the global_legacy envelope (payload
  space_id/mcp_preset_space_id cross-space claim
  refused); JARVIS mcp-preset criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/offline-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC offline.status
  under the global_legacy envelope (payload
  space_id/offline_status_space_id cross-space claim
  refused); JARVIS offline-status criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/chat-nav.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC chat.nav
  under the global_legacy envelope (payload
  space_id/chat_nav_space_id cross-space claim
  refused); JARVIS chat-nav criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/owner-entries.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC owner.entries
  under the global_legacy envelope (payload
  space_id/owner_entries_space_id cross-space claim
  refused); JARVIS owner-entries criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/plugin-list.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC plugins.list
  under the global_legacy envelope (payload
  space_id/plugin_list_space_id cross-space claim
  refused); JARVIS plugin-list criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/meeting-link.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC meetings.link
  under the global_legacy envelope (payload
  space_id/meeting_link_space_id cross-space claim
  refused); JARVIS meeting-link criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/project-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC projects.summary
  under the global_legacy envelope (payload
  space_id/project_summary_space_id cross-space claim
  refused); JARVIS project-summary criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/connect-apps-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC connectapps.summary
  under the global_legacy envelope (payload
  space_id/connect_apps_space_id cross-space claim
  refused); JARVIS connect-apps-summary criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/employee-quality.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC employees.quality
  under the global_legacy envelope (payload
  space_id/employee_quality_space_id cross-space claim
  refused); JARVIS employee-quality criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/team-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC team.summary
  under the global_legacy envelope (payload
  space_id/team_summary_space_id cross-space claim
  refused); JARVIS team-summary criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/upstream-error.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC upstream.error
  under the global_legacy envelope (payload
  space_id/upstream_error_space_id cross-space claim
  refused); JARVIS upstream-error criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/file-classify.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC file.classify
  under the global_legacy envelope (payload
  space_id/file_classify_space_id cross-space claim
  refused); JARVIS file-classify criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/model-failure-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC model.failure
  under the global_legacy envelope (payload
  space_id/model_failure_space_id cross-space claim
  refused); JARVIS model-failure-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/difficulty-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC difficulty.classify
  under the global_legacy envelope (payload
  space_id/difficulty_space_id cross-space claim
  refused); JARVIS difficulty-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/perception-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC perception.judgement
  under the global_legacy envelope (payload
  space_id/perception_space_id cross-space claim
  refused); JARVIS perception-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/rebuttal-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC rebuttal.judgement
  under the global_legacy envelope (payload
  space_id/rebuttal_space_id cross-space claim
  refused); JARVIS rebuttal-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/routine-config-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC routine.config
  under the global_legacy envelope (payload
  space_id/routine_config_space_id cross-space claim
  refused); JARVIS routine-config-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/office-layout-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC office.layout
  under the global_legacy envelope (payload
  space_id/office_layout_space_id cross-space claim
  refused); JARVIS office-layout-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/registry-field-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC registry.fields
  under the global_legacy envelope (payload
  space_id/registry_fields_space_id cross-space claim
  refused); JARVIS registry-field-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/scenario-validation-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC scenario.validation
  under the global_legacy envelope (payload
  space_id/scenario_validation_space_id cross-space claim
  refused); JARVIS scenario-validation-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/org-snapshot-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC org.snapshot
  under the global_legacy envelope (payload
  space_id/org_snapshot_space_id cross-space claim
  refused); JARVIS org-snapshot-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/seo-structure-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC seo.structure
  under the global_legacy envelope (payload
  space_id/seo_space_id cross-space claim
  refused); JARVIS seo-structure-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/org-template-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC org.template
  under the global_legacy envelope (payload
  space_id/org_template_space_id cross-space claim
  refused); JARVIS org-template-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-dependency-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.dependency
  under the global_legacy envelope (payload
  space_id/skill_dependency_space_id cross-space claim
  refused); JARVIS skill-dependency-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-record-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.record
  under the global_legacy envelope (payload
  space_id/skill_record_space_id cross-space claim
  refused); JARVIS skill-record-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-draft-review-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.draft_review
  under the global_legacy envelope (payload
  space_id/skill_draft_review_space_id cross-space claim
  refused); JARVIS skill-draft-review-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/knowledge-chunk-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC knowledge.chunk
  under the global_legacy envelope (payload
  space_id/knowledge_chunk_space_id cross-space claim
  refused); JARVIS knowledge-chunk-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/upgrade-file-manifest-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC upgrade.file_manifest
  under the global_legacy envelope (payload
  space_id/upgrade_file_manifest_space_id cross-space claim
  refused); JARVIS upgrade-file-manifest-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/markdown-structure-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC markdown.structure
  under the global_legacy envelope (payload
  space_id/markdown_structure_space_id cross-space claim
  refused); JARVIS markdown-structure-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/deep-research-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC research.deep
  under the global_legacy envelope (payload
  space_id/deep_research_space_id cross-space claim
  refused); JARVIS deep-research-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/cost-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.cli
  under the global_legacy envelope (payload
  space_id/cost_cli_space_id cross-space claim
  refused); JARVIS cost-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/solution-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC solution.cli
  under the global_legacy envelope (payload
  space_id/solution_cli_space_id cross-space claim
  refused); JARVIS solution-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/reminders-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reminders.cli
  under the global_legacy envelope (payload
  space_id/reminders_cli_space_id cross-space claim
  refused); JARVIS reminders-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/plan-steps-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC plan.steps
  under the global_legacy envelope (payload
  space_id/plan_steps_space_id cross-space claim
  refused); JARVIS plan-steps-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/radar-ingest-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC radar.ingest
  under the own-space envelope (empty space under global_legacy) (payload
  space_id/radar_ingest_space_id cross-space claim
  refused); JARVIS radar-ingest-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/org-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC org.cli
  under the global_legacy envelope (payload
  space_id/org_cli_space_id cross-space claim
  refused); JARVIS org-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/content-patrol-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC content.patrol
  under the global_legacy envelope (payload
  space_id/content_patrol_space_id cross-space claim
  refused); JARVIS content-patrol-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/llm-evaluation-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC evaluation.llm_eval
  under the record own-space envelope (empty space and bare score
  under global_legacy) (payload
  space_id/llm_eval_space_id cross-space claim
  refused); JARVIS llm-evaluation-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/code-graph-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC code.graph
  under the call own-space envelope (empty space
  under global_legacy) (payload
  space_id/code_graph_space_id cross-space claim
  refused); JARVIS code-graph-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/morning-briefing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC briefing.morning
  under the global_legacy envelope (payload
  space_id/morning_briefing_space_id cross-space claim
  refused); JARVIS morning-briefing-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/daily-brief-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC brief.daily
  under the global_legacy envelope (payload
  space_id/daily_brief_space_id cross-space claim
  refused); JARVIS daily-brief-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/chaos-drill-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC chaos.drill
  under the global_legacy envelope (payload
  space_id/chaos_drill_space_id cross-space claim
  refused); JARVIS chaos-drill-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/cost-metering-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.metering
  under the global_legacy envelope (payload
  space_id/cost_metering_space_id cross-space claim
  refused); JARVIS cost-metering-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/suggest-c-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC suggest.c
  under the global_legacy envelope (payload
  space_id/suggest_c_space_id cross-space claim
  refused); JARVIS suggest-c-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/github-digest-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC github.digest
  under the global_legacy envelope (payload
  space_id/github_digest_space_id cross-space claim
  refused); JARVIS github-digest-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/shell-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC shell.cli
  under the global_legacy envelope (payload
  space_id/shell_cli_space_id cross-space claim
  refused); JARVIS shell-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/media-image-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.image
  under the global_legacy envelope (payload
  space_id/media_image_space_id cross-space claim
  refused); JARVIS media-image-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/media-video-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.video
  under the global_legacy envelope (payload
  space_id/media_video_space_id cross-space claim
  refused); JARVIS media-video-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/pdf-render-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pdf.render
  under the global_legacy envelope (payload
  space_id/pdf_render_space_id cross-space claim
  refused); JARVIS pdf-render-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/llm-json-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC llm.json
  under the global_legacy envelope (payload
  space_id/llm_json_space_id cross-space claim
  refused); JARVIS llm-json-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/barcode-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC barcode.decode
  under the global_legacy envelope (payload
  space_id/barcode_space_id cross-space claim
  refused); JARVIS barcode-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/intel-budget-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.budget
  under the global_legacy envelope (payload
  space_id/intel_budget_space_id cross-space claim
  refused); JARVIS intel-budget-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/system-jobs-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC system.jobs
  under the global_legacy envelope (payload
  space_id/system_jobs_space_id cross-space claim
  refused); JARVIS system-jobs-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/intel-weekly-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.weekly
  under the global_legacy envelope (payload
  space_id/intel_weekly_space_id cross-space claim
  refused); JARVIS intel-weekly-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/cost-anomaly-job-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.anomaly_job
  under the global_legacy envelope (payload
  space_id/cost_anomaly_job_space_id cross-space claim
  refused); JARVIS cost-anomaly-job-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/tick-trigger-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC scheduler.tick_trigger
  under the global_legacy envelope (payload
  space_id/tick_trigger_space_id cross-space claim
  refused); JARVIS tick-trigger-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/task-priority-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC task.priority
  under the global_legacy envelope (payload
  space_id/task_priority_space_id cross-space claim
  refused); JARVIS task-priority-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/ocr-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ocr.judgement
  under the global_legacy envelope (payload
  space_id/ocr_space_id cross-space claim
  refused); JARVIS ocr-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/diarization-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.diarization
  under the global_legacy envelope (payload
  space_id/diarization_space_id cross-space claim
  refused); JARVIS diarization-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/audio-decode-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.audio_decode
  under the global_legacy envelope (payload
  space_id/audio_decode_space_id cross-space claim
  refused); JARVIS audio-decode-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/tts-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.tts
  under the global_legacy envelope (payload
  space_id/tts_space_id cross-space claim
  refused); JARVIS tts-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/session-lifecycle-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC session.lifecycle
  under the global_legacy envelope (payload
  space_id/session_lifecycle_space_id cross-space claim
  refused); JARVIS session-lifecycle-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/brand-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC brand.judgement
  under the global_legacy envelope (payload
  space_id/brand_space_id cross-space claim
  refused); JARVIS brand-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-frontmatter-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.frontmatter
  under the global_legacy envelope (payload
  space_id/skill_frontmatter_space_id cross-space claim
  refused); JARVIS skill-frontmatter-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/name-clean-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC name.clean
  under the global_legacy envelope (payload
  space_id/name_clean_space_id cross-space claim
  refused); JARVIS name-clean-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/datetime-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC datetime.tool
  under the global_legacy envelope (payload
  space_id/datetime_tool_space_id cross-space claim
  refused); JARVIS datetime-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/knowledge-filetype-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC knowledge.filetype
  under the global_legacy envelope (payload
  space_id/knowledge_filetype_space_id cross-space claim
  refused); JARVIS knowledge-filetype-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/memory-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC memory.tool
  under the global_legacy envelope (payload
  space_id/memory_tool_space_id cross-space claim
  refused); JARVIS memory-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/file-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC file.tool
  under the global_legacy envelope (payload
  space_id/file_tool_space_id cross-space claim
  refused); JARVIS file-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/code-runner-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC code.runner
  under the global_legacy envelope (payload
  space_id/code_runner_space_id cross-space claim
  refused); JARVIS code-runner-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/research-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC research.tool
  under the global_legacy envelope (payload
  space_id/research_tool_space_id cross-space claim
  refused); JARVIS research-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/builtin-wrapper-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC builtin.wrapper
  under the global_legacy envelope (payload
  space_id/builtin_wrapper_space_id cross-space claim
  refused); JARVIS builtin-wrapper-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/byte-format-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC byte.format
  under the global_legacy envelope (payload
  space_id/byte_format_space_id cross-space claim
  refused); JARVIS byte-format-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/csv-guard-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC csv.guard
  under the global_legacy envelope (payload
  space_id/csv_guard_space_id cross-space claim
  refused); JARVIS csv-guard-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/pkce-verifier-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pkce.verifier
  under the global_legacy envelope (payload
  space_id/pkce_verifier_space_id cross-space claim
  refused); JARVIS pkce-verifier-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/multipart-form-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC multipart.form
  under the global_legacy envelope (payload
  space_id/multipart_form_space_id cross-space claim
  refused); JARVIS multipart-form-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/canary-gate-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC canary.gate
  under the global_legacy envelope (payload
  space_id/canary_gate_space_id cross-space claim
  refused); JARVIS canary-gate-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/capacity-budget-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC capacity.budget
  under the global_legacy envelope (payload
  space_id/capacity_budget_space_id cross-space claim
  refused); JARVIS capacity-budget-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/disk-full-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC disk.full
  under the global_legacy envelope (payload
  space_id/disk_full_space_id cross-space claim
  refused); JARVIS disk-full-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/semver-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC semver.judgement
  under the global_legacy envelope (payload
  space_id/semver_space_id cross-space claim
  refused); JARVIS semver-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/dr-readiness-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC dr.readiness
  under the global_legacy envelope (payload
  space_id/dr_readiness_space_id cross-space claim
  refused); JARVIS dr-readiness-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/causal-world-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC causal.world
  under the caller's real Space envelope (payload
  space_id/causal_world_space_id cross-space claim
  refused); JARVIS causal-world-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/office-scheduling-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.scheduling
  under the caller's real Space envelope (payload
  space_id/office_scheduling_space_id cross-space claim
  refused); JARVIS office-scheduling-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/office-meeting-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.meeting
  under the caller's real Space envelope (payload
  space_id/office_meeting_space_id cross-space claim
  refused); JARVIS office-meeting-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/office-doc-comments-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.doc_comments
  under the caller's real Space envelope (payload
  space_id/office_doc_comments_space_id cross-space claim
  refused); JARVIS office-doc-comments-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/life-study-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.study
  under the caller's real Space envelope (payload
  space_id/life_study_space_id cross-space claim
  refused); JARVIS life-study-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/data-anomaly-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.anomaly
  under the caller's real Space envelope (payload
  space_id/data_anomaly_space_id cross-space claim
  refused); JARVIS data-anomaly-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/data-report-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.report
  under the caller's real Space envelope (payload
  space_id/data_report_space_id cross-space claim
  refused); JARVIS data-report-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/topo-sort-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC topo.sort
  under the global_legacy envelope (payload
  space_id/topo_sort_space_id cross-space claim
  refused); JARVIS topo-sort-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/edge-readiness-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC edge.readiness
  under the global_legacy envelope (payload
  space_id/edge_readiness_space_id cross-space claim
  refused); JARVIS edge-readiness-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/collab-edit-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC collab.edit
  under the global_legacy/Space envelope (payload
  space_id/collab_space_id cross-space claim
  refused); JARVIS collab-edit-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/adapter-catalog-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC adapter.catalog
  under the global_legacy envelope (payload
  space_id/adapter_catalog_space_id cross-space claim
  refused); JARVIS adapter-catalog-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/date-shape-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC date.shape
  under the global_legacy envelope (payload
  space_id/date_shape_space_id cross-space claim
  refused); JARVIS date-shape-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/deep-research-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC deep_research.tool
  under the global_legacy envelope (payload
  space_id/deep_research_tool_space_id cross-space claim
  refused); JARVIS deep-research-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/plugin-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC plugin.tool
  under the global_legacy envelope (payload
  space_id/plugin_tool_space_id cross-space claim
  refused); JARVIS plugin-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/media-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.tool
  under the global_legacy envelope (payload
  space_id/media_tool_space_id cross-space claim
  refused); JARVIS media-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/vad-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.vad
  under the global_legacy envelope (payload
  space_id/vad_space_id cross-space claim
  refused); JARVIS vad-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/stt-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.stt
  under the global_legacy envelope (payload
  space_id/stt_space_id cross-space claim
  refused); JARVIS stt-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/voice-translate-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.translate
  under the global_legacy envelope (payload
  space_id/voice_translate_space_id cross-space claim
  refused); JARVIS voice-translate-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/reminder-settings-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reminder.settings
  under the global_legacy envelope (payload
  space_id/reminder_settings_space_id cross-space claim
  refused); JARVIS reminder-settings-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/daily-run-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC scheduler.daily_run
  under the global_legacy envelope (payload
  space_id/daily_run_space_id cross-space claim
  refused); JARVIS daily-run-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/interval-chain-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC scheduler.interval_chain
  under the global_legacy envelope (payload
  space_id/interval_chain_space_id cross-space claim
  refused); JARVIS interval-chain-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/team-reconcile-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC team.reconcile
  under the global_legacy envelope (payload
  space_id/team_reconcile_space_id cross-space claim
  refused); JARVIS team-reconcile-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/connections-status-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC connections.status
  under the global_legacy envelope (payload
  space_id/connections_status_space_id cross-space claim
  refused); JARVIS connections-status-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-library-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.library
  under the global_legacy envelope (payload
  space_id/skill_library_space_id cross-space claim
  refused); JARVIS skill-library-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/market-intel-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.market_intel
  under the caller true Space envelope, blank claim global_legacy
  (payload space_id/market_intel_space_id cross-space claim
  refused); JARVIS market-intel-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/graph-summary-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.graph_summary
  under the caller true Space envelope, invalid claim global_legacy
  (payload space_id/graph_summary_space_id cross-space claim
  refused); JARVIS graph-summary-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/image-batch-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.image_batch
  under the caller true Space envelope, blank claim global_legacy
  (payload space_id/image_batch_space_id cross-space claim
  refused); JARVIS image-batch-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/resumable-upload-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC upload.resumable
  under the caller true Space envelope, blank/non-text claim
  global_legacy (payload space_id/resumable_upload_space_id
  cross-space claim refused); JARVIS resumable-upload-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/text-table-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC text.table
  under the global_legacy envelope, no Space claimed
  (payload space_id/text_table_space_id cross-space claim
  refused); JARVIS text-table-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/support-draft-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC support.draft
  under the draft Space envelope (global_legacy only for the
  empty-Space refusal and ledger-shape phase; (payload space_id/
  support_draft_space_id cross-space claim
  refused); JARVIS support-draft-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/email-rules-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC email.rules
  under the global_legacy envelope (payload space_id/
  email_rules_space_id cross-space claim
  refused); JARVIS email-rules-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/opinion-monitor-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC opinion.monitor
  under the real Space envelope for space-bound calls and
  global_legacy for sentiment/analyze/surge (payload space_id/
  opinion_monitor_space_id cross-space claim
  refused); JARVIS opinion-monitor-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/contract-review-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC contract.review
  under the global_legacy envelope (payload space_id/
  contract_review_space_id cross-space claim
  refused); JARVIS contract-review-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/simultaneous-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.simultaneous
  under the global_legacy envelope (payload space_id/
  simultaneous_space_id cross-space claim
  refused); JARVIS simultaneous-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/social-queue-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC social.queue
  under the draft Space envelope (global_legacy only for the
  empty-Space refusal and ledger-shape phase; (payload space_id/
  social_queue_space_id cross-space claim
  refused); JARVIS social-queue-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/music-playlists-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC music.playlists
  under the Space envelope (global_legacy only for the empty-Space
  refusal; (payload space_id/
  music_playlists_space_id cross-space claim
  refused); JARVIS music-playlists-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/agent-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC agent.cli
  under the global_legacy envelope (payload space_id/
  agent_cli_space_id cross-space claim
  refused); JARVIS agent-cli-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/memory-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC memory.cli
  under the global_legacy envelope (payload space_id/
  memory_cli_space_id cross-space claim
  refused); JARVIS memory-cli-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/path-rewrite-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC backup.path_rewrite
  under the global_legacy envelope (payload space_id/
  path_rewrite_space_id cross-space claim
  refused); JARVIS path-rewrite-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/skill-binding-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.binding
  under the global_legacy envelope (payload space_id/
  skill_binding_space_id cross-space claim
  refused); JARVIS skill-binding-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/rss-subscription-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC rss.subscription
  under the real Space envelope (blank Space under
  global_legacy; payload space_id/
  rss_subscription_space_id cross-space claim
  refused); JARVIS rss-subscription-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/correction-rules-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC correction.rules
  under the global_legacy envelope (no Space binding;
  payload space_id/
  correction_rules_space_id cross-space claim
  refused); JARVIS correction-rules-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/life-health-remind-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC health.remind
  under the real Space envelope (blank Space under
  global_legacy; payload space_id/
  health_remind_space_id cross-space claim
  refused); JARVIS life-health-remind-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/supplier-compare-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC supplier.compare
  under the real Space envelope (blank Space under
  global_legacy; payload space_id/
  supplier_compare_space_id cross-space claim
  refused); JARVIS supplier-compare-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/intel-report-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.report
  under the global_legacy envelope (payload space_id/
  intel_report_space_id cross-space claim
  refused); JARVIS intel-report-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/model-registry-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC model.registry
  under the global_legacy envelope (payload space_id/
  model_registry_space_id cross-space claim
  refused); JARVIS model-registry-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/ai-distill-retrieval-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ai.distill_retrieval
  under the global_legacy envelope (payload space_id/
  distill_space_id cross-space claim
  refused); JARVIS ai-distill-retrieval-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/reasoning-chain-of-thought-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reasoning.chain_of_thought
  under the global_legacy envelope (payload space_id/
  reasoning_space_id cross-space claim
  refused); JARVIS reasoning-chain-of-thought-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/reasoning-deductive-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reasoning.deductive
  under the global_legacy envelope (payload space_id/
  reasoning_space_id cross-space claim
  refused); JARVIS reasoning-deductive-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/image-format-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.image_format
  under the global_legacy envelope (payload space_id/
  image_space_id cross-space claim
  refused); JARVIS image-format-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/desktop-firewall-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC desktop.firewall
  under the global_legacy envelope (payload space_id/
  firewall_space_id cross-space claim
  refused); JARVIS desktop-firewall-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/desktop-about-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC desktop.about
  under the global_legacy envelope (payload space_id/
  about_space_id cross-space claim
  refused); JARVIS desktop-about-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/audio-metadata-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC music.metadata
  under the global_legacy envelope (payload space_id/
  metadata_space_id cross-space claim
  refused); JARVIS audio-metadata-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/midi-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC music.midi
  under the global_legacy envelope (payload space_id/
  midi_space_id cross-space claim
  refused); JARVIS midi-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/ingest-job-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.ingest_job
  under the global_legacy envelope (payload space_id/
  ingest_job_space_id cross-space claim
  refused); JARVIS ingest-job-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/event-json-safe-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.event_json_safe
  under the global_legacy envelope (payload space_id/
  event_json_safe_space_id cross-space claim
  refused); JARVIS event-json-safe-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/signal-coalesce-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.signal_coalesce
  under the global_legacy envelope (payload space_id/
  signal_coalesce_space_id cross-space claim
  refused); JARVIS signal-coalesce-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-registry-lookup-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_registry_lookup
  under the global_legacy envelope (payload space_id/
  kernels_registry_lookup_space_id cross-space claim
  refused); JARVIS kernels-registry-lookup-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-init-shutdown-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_init_shutdown
  under the global_legacy envelope (payload space_id/
  kernels_init_shutdown_space_id cross-space claim
  refused); JARVIS kernels-init-shutdown-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-transition-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_transition
  under the global_legacy envelope (payload space_id/
  kernels_transition_space_id cross-space claim
  refused); JARVIS kernels-transition-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-drive-all-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_drive_all
  under the global_legacy envelope (payload space_id/
  kernels_drive_all_space_id cross-space claim
  refused); JARVIS kernels-drive-all-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-snapshot-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_snapshot
  under the global_legacy envelope (payload space_id/
  kernels_snapshot_space_id cross-space claim
  refused); JARVIS kernels-snapshot-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-lifecycle-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_lifecycle
  under the global_legacy envelope (payload space_id/
  kernels_lifecycle_space_id cross-space claim
  refused); JARVIS kernels-lifecycle-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/alerts-list-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.alerts_list
  under the global_legacy envelope (payload space_id/
  alerts_list_space_id cross-space claim
  refused); JARVIS alerts-list-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/owner-summary-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.owner_summary
  under the global_legacy envelope (payload space_id/
  owner_summary_space_id cross-space claim
  refused); JARVIS owner-summary-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/competitor-watch-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.competitor_watch
  under the real Space envelope (global_legacy only for an
  invalid Space claim or the Space-free URL gate; payload
  space_id/competitor_watch_space_id cross-space claim
  refused); JARVIS competitor-watch-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/invoice-fields-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.invoice_fields
  under the global_legacy envelope (payload space_id/
  invoice_fields_space_id cross-space claim
  refused); JARVIS invoice-fields-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/intel-recommend-intent-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.recommend_intent
  under the real Space envelope (global_legacy only for an
  invalid Space claim; payload space_id/
  intel_recommend_intent_space_id cross-space claim
  refused); JARVIS intel-recommend-intent-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/intel-evaluate-plan-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.evaluate_plan
  under the real Space envelope (global_legacy only for an
  invalid Space claim; payload space_id/
  intel_evaluate_plan_space_id cross-space claim
  refused); JARVIS intel-evaluate-plan-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/phishing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.phishing
  under the global_legacy envelope, no Space claimed
  (payload space_id/phishing_space_id cross-space claim
  refused); JARVIS phishing-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/context-budget-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC context.budget
  under the global_legacy envelope, no Space claimed
  (payload space_id/context_budget_space_id cross-space claim
  refused); JARVIS context-budget-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/intel-decision-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.decision
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/intel_decision_space_id cross-space claim
  refused); JARVIS intel-decision-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/duration-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC duration.value
  under the global_legacy envelope (payload
  space_id/duration_value_space_id cross-space claim
  refused); JARVIS duration-value-judgement
  criteria preserved (2178-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/timbre-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC timbre.value
  under the global_legacy envelope (payload
  space_id/timbre_value_space_id cross-space claim
  refused); JARVIS timbre-value-judgement
  criteria preserved (907-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/rate-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC rate.value
  under the global_legacy envelope (payload
  space_id/rate_value_space_id cross-space claim
  refused); JARVIS rate-value-judgement
  criteria preserved (1258-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/delivery-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC delivery.value
  under the global_legacy envelope (payload
  space_id/delivery_value_space_id cross-space claim
  refused); JARVIS delivery-value-judgement
  criteria preserved (1621-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/price-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC price.value
  under the global_legacy envelope (payload
  space_id/price_value_space_id cross-space claim
  refused); JARVIS price-value-judgement
  criteria preserved (2256-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/speech-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC speech.value
  under the global_legacy envelope (payload
  space_id/speech_value_space_id cross-space claim
  refused); JARVIS speech-value-judgement
  criteria preserved (31458-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/checkpoint-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC checkpoint.value
  under the global_legacy envelope (payload
  space_id/checkpoint_value_space_id cross-space claim
  refused); JARVIS checkpoint-value-judgement
  criteria preserved (5337-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/usage-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC usage.value
  under the global_legacy envelope (payload
  space_id/usage_value_space_id cross-space claim
  refused); JARVIS usage-value-judgement
  criteria preserved (4729-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/remote-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC remote.value
  under the global_legacy envelope (payload
  space_id/remote_value_space_id cross-space claim
  refused); JARVIS remote-value-judgement
  criteria preserved (4303-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/circuit-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC circuit.value
  under the global_legacy envelope (payload
  space_id/circuit_value_space_id cross-space claim
  refused); JARVIS circuit-value-judgement
  criteria preserved (5610-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/cost-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.value
  under the global_legacy envelope (payload
  space_id/cost_value_space_id cross-space claim
  refused); JARVIS cost-value-judgement
  criteria preserved (6408-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/budget-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC budget.value
  under the global_legacy envelope (payload
  space_id/budget_value_space_id cross-space claim
  refused); JARVIS budget-value-judgement
  criteria preserved (2209-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/voice-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.value
  under the global_legacy envelope (payload
  space_id/voice_value_space_id cross-space claim
  refused); JARVIS voice-value-judgement
  criteria preserved (5608-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/callback-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC callback.value
  under the global_legacy envelope (payload
  space_id/callback_value_space_id cross-space claim
  refused); JARVIS callback-value-judgement
  criteria preserved (2459-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/warning-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC warning.value
  under the global_legacy envelope (payload
  space_id/warning_value_space_id cross-space claim
  refused); JARVIS warning-value-judgement
  criteria preserved (6887-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/pitch-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pitch.value
  under the global_legacy envelope (payload
  space_id/pitch_value_space_id cross-space claim
  refused); JARVIS pitch-value-judgement
  criteria preserved (2336-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/volume-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC volume.value
  under the global_legacy envelope (payload
  space_id/volume_value_space_id cross-space claim
  refused); JARVIS volume-value-judgement
  criteria preserved (2232-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/bool-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC bool.value
  under the global_legacy envelope (payload
  space_id/bool_value_space_id cross-space claim
  refused); JARVIS bool-value-judgement
  criteria preserved (1041-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/count-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC count.value
  under the global_legacy envelope (payload
  space_id/count_value_space_id cross-space claim
  refused); JARVIS count-value-judgement
  criteria preserved (472-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/size-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC size.value
  under the global_legacy envelope (payload
  space_id/size_value_space_id cross-space claim
  refused); JARVIS size-value-judgement
  criteria preserved (9828-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/ratio-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ratio.value
  under the global_legacy envelope (payload
  space_id/ratio_value_space_id cross-space claim
  refused); JARVIS ratio-value-judgement
  criteria preserved (1848-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/money-amount-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC money.amount
  under the global_legacy envelope (payload
  space_id/money_amount_space_id cross-space claim
  refused); JARVIS money-amount-judgement
  criteria preserved (1874-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/pagination-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC list.pagination
  under the global_legacy envelope (payload
  space_id/pagination_space_id cross-space claim
  refused); JARVIS pagination-judgement
  criteria preserved (4680-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/expiry-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.expiry
  under the global_legacy envelope (payload
  space_id/expiry_space_id cross-space claim
  refused); JARVIS expiry-judgement
  criteria preserved (459-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/pool-bounds-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pool.bounds
  under the global_legacy envelope (payload
  space_id/pool_bounds_space_id cross-space claim
  refused); JARVIS pool-bounds-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/error-detail-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC error.detail
  under the global_legacy envelope (payload
  space_id/error_detail_space_id cross-space claim
  refused); JARVIS error-detail-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/acl-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.acl
  under the global_legacy envelope (payload
  space_id/acl_space_id cross-space claim
  refused); JARVIS acl-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/totp-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.totp
  under the global_legacy envelope (payload
  space_id/totp_space_id cross-space claim
  refused); JARVIS totp-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/tech-api-debug-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC tech.api_debug
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/api_debug_space_id cross-space claim
  refused); JARVIS tech-api-debug-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/tech-db-guard-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC tech.db_guard
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/db_guard_space_id cross-space claim
  refused); JARVIS tech-db-guard-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/money-time-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC money.time
  under the global_legacy envelope (payload
  space_id/money_time_space_id cross-space claim
  refused); JARVIS money-time-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/global-legacy-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC space.legacy_claim
  under the global_legacy envelope (payload
  space_id/global_legacy_space_id cross-space claim
  refused); JARVIS global-legacy-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/upload-scan-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.upload_scan
  under the global_legacy envelope (payload
  space_id/upload_scan_space_id cross-space claim
  refused); JARVIS upload-scan-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/calendar-store-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC calendar.store
  under the caller account envelope (empty account
  under global_legacy; payload
  space_id/calendar_store_space_id cross-space claim
  refused); JARVIS calendar-store-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/office-esign-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.esign
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/office_esign_space_id cross-space claim
  refused); JARVIS office-esign-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/life-household-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.household
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/life_household_space_id cross-space claim
  refused); JARVIS life-household-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/life-shopping-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.shopping
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/life_shopping_space_id cross-space claim
  refused); JARVIS life-shopping-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/life-trips-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.trips
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/life_trips_space_id cross-space claim
  refused); JARVIS life-trips-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/cost-routing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost_routing.grade
  under the global_legacy envelope (payload
  space_id/cost_routing_space_id cross-space claim
  refused); JARVIS cost-routing-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/avatar-id-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC avatar_id.validate
  under the global_legacy envelope (payload
  space_id/avatar_id_space_id cross-space claim
  refused); JARVIS avatar-id-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/no-window-flags-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC desktop.no_window_flags
  under the global_legacy envelope (payload
  space_id/no_window_flags_space_id cross-space claim
  refused); JARVIS no-window-flags-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/listener-remove-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC listeners.remove
  under the global_legacy envelope (payload
  space_id/listener_remove_space_id cross-space claim
  refused); JARVIS listener-remove-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/alert-sinks-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC alerts.sinks
  under the global_legacy envelope (payload
  space_id/alert_sinks_space_id cross-space claim
  refused); JARVIS alert-sinks-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/stop-log-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC gateway.stop_log
  under the global_legacy envelope (payload
  space_id/stop_log_space_id cross-space claim
  refused); JARVIS stop-log-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/window-icon-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC window.icon
  under the global_legacy envelope (payload
  space_id/window_icon_space_id cross-space claim
  refused); JARVIS window-icon-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/tray-icons-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC tray.icons
  under the global_legacy envelope (payload
  space_id/tray_icons_space_id cross-space claim
  refused); JARVIS tray-icons-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/upgrade-version-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC upgrade.version
  under the global_legacy envelope (payload
  space_id/upgrade_version_space_id cross-space claim
  refused); JARVIS upgrade-version-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/html-text-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC html.text
  under the global_legacy envelope (payload
  space_id/html_text_space_id cross-space claim
  refused); JARVIS html-text-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/link-header-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC link.header
  under the global_legacy envelope (payload
  space_id/link_header_space_id cross-space claim
  refused); JARVIS link-header-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/web-extract-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC web.extract
  under the global_legacy envelope (payload
  space_id/web_extract_space_id cross-space claim
  refused); JARVIS web-extract-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/center-status-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC center.status
  under the real Space envelope when space_id is given, else the
  global_legacy envelope (payload
  space_id/center_status_space_id cross-space claim
  refused); JARVIS center-status-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/iso-time-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC iso.time
  under the global_legacy envelope (legacy API carries no
  Space claim; payload
  space_id/iso_time_space_id cross-space claim
  refused); JARVIS iso-time-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/artifacts-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC artifacts.cli
  under the global_legacy envelope (legacy API carries no
  Space claim; payload
  space_id/artifacts_cli_space_id cross-space claim
  refused); JARVIS artifacts-cli-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/search-tokens-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC search.tokens
  under the global_legacy envelope (legacy API carries no
  Space claim; payload
  space_id/search_tokens_space_id cross-space claim
  refused); JARVIS search-tokens-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/correction-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.correction
  under the caller real Space envelope (invalid Space claim
  under global_legacy; payload
  space_id/correction_space_id cross-space claim
  refused); JARVIS correction-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/build-info-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC build.info
  under the global_legacy envelope
  (payload space_id/build_info_space_id cross-space claim
  refused); JARVIS build-info-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/dependency-probe-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC dependency.probe
  under the global_legacy envelope
  (payload space_id/dependency_probe_space_id cross-space claim
  refused); JARVIS dependency-probe-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/sqlite-no-mmap-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC sqlite.no_mmap
  under the global_legacy envelope
  (payload space_id/sqlite_no_mmap_space_id cross-space claim
  refused); JARVIS sqlite-no-mmap-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/pid-probe-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC process.pid_probe
  under the global_legacy envelope
  (payload space_id/pid_probe_space_id cross-space claim
  refused); JARVIS pid-probe-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/system-metrics-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC system.metrics
  under the global_legacy envelope
  (payload space_id/system_metrics_space_id cross-space claim
  refused); JARVIS system-metrics-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/dead-letter-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC hooks.dead_letter
  under the global_legacy envelope
  (payload space_id/dead_letter_space_id cross-space claim
  refused); JARVIS dead-letter-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/percentile-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC stats.percentile
  under the global_legacy envelope
  (payload space_id/percentile_space_id cross-space claim
  refused); JARVIS percentile-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/chunking-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC batch.chunked
  under the global_legacy envelope
  (payload space_id/chunking_space_id cross-space claim
  refused); JARVIS chunking-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/windowing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC window.sliding
  under the global_legacy envelope
  (payload space_id/windowing_space_id cross-space claim
  refused); JARVIS windowing-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/dated-archive-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC archive.dated
  under the global_legacy envelope
  (payload space_id/dated_archive_space_id cross-space claim
  refused); JARVIS dated-archive-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/text-decode-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC text.decode
  under the global_legacy envelope
  (payload space_id/text_decode_space_id cross-space claim
  refused); JARVIS text-decode-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/life-care-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.care
  under the caller real Space envelope, invalid Space claim under
  global_legacy
  (payload space_id/life_care_space_id cross-space claim
  refused); JARVIS life-care-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/voice-turns-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.turns
  under the global_legacy envelope, no Space claimed
  (payload space_id/voice_turns_space_id cross-space claim
  refused); JARVIS voice-turns-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/business-card-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.business_card
  under the global_legacy envelope, no Space claimed
  (payload space_id/business_card_space_id cross-space claim
  refused); JARVIS business-card-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/survey-analysis-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC survey.analysis
  under the stripped caller Space envelope, blank Space via
  global_legacy
  (payload space_id/survey_analysis_space_id cross-space claim
  refused); JARVIS survey-analysis-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/feature-flags-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC feature.flags
  under the caller true Space envelope on evaluate, blank/non-text
  Space and define via global_legacy
  (payload space_id/feature_flags_space_id cross-space claim
  refused); JARVIS feature-flags-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
