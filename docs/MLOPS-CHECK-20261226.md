# MLOPS-CHECK 20261226

Scope: mlops residual surfaces not covered by eval-check
(experiment identity) or latency-check (monitoring latency/SLA):
`src/mlops/experiment_tracker.py`, `feature_store.py`,
`model_registry_mlops.py`, and the lightweight
`experiment.py` / `trainer.py` / `model_registry.py`. Probe first,
defects reproduced before fixing (including a parent-cycle hang).
New sole shape authority `src/common/mlops_value.py` (identity
delegates `quality_value.identity_text`).

## True defects fixed

1. **Tracker identity/tags/lookups**: container experiment name
   stored, bare-string tags widened to single-character tag-index
   entries, unhashable ids crashed get/delete, container
   tracking_dir crashed raw. Names now judged (raise), bare tag is
   one tag, garbage lookups read missing, run name/parent judged.
2. **Params/metrics/artifacts**: list params silently dict-updated,
   container param keys and NaN values stored and echoed in
   compare/reproduction (sensitive keys riding), NaN/string/bool
   metrics and container metric names crashed or poisoned
   compare/best, garbage artifact type/path/metadata stored.
   Params/metadata are bounded judged copies with sensitive keys
   dropped; metrics fail-closed atomically; tampered stored
   metric/status rows read finite/whitelisted, never crash.
3. **Run status/hierarchy**: garbage end status stored then
   crashed `.value` in stats/compare; a parent cycle hung
   `get_run_hierarchy` forever and child cycles recursed without
   bound. Status judged (member or value string, else raise),
   hierarchy walks are cycle-bounded.
4. **Feature definition/validation**: container feature name,
   string type, reversed/garbage valid_range, string ttl and
   bare-string tags/owners stored raw; numeric validation
   accepted NaN (range check vacuously true), bool and numeric
   strings; categorical errors repr-rode container values.
   Definition fields judged in `__post_init__`; numeric values
   must be finite real numbers; errors never echo containers.
5. **Feature store shapes**: garbage definition/computer crashed
   AttributeError, container feature/entity crashed lookups,
   bare-string feature/entity lists widened to characters,
   offline write stored NaN values and crashed on list input,
   garbage cached expiry crashed serving, string cache cap
   crashed eviction. All judged fail-closed; invalid offline
   values are not written; garbage cache entries drop and
   recompute.
6. **Model registry**: container model name crashed registration,
   NaN/string metrics and bare-string artifacts stored, garbage
   stage string stored then crashed `.value` in
   stats/compare/lineage, list metrics dict-updated, container
   approver/comments rode approval records. Identity/metrics/
   artifacts judged, stage judged (member or value string, else
   raise), tampered stored stage reads whitelisted, approval
   text judged.
7. **Lightweight faces**: container experiment id/name/version
   rode training results, garbage experiment crashed
   TrainingJob/Trainer raw, container feedback version crashed
   registration and NaN metrics rode repr. Judged fail-closed.

## Verification

Guard `tests/test_mlops_check_20261226.py` red 7 -> green 7.
Regression: latency+eval guards, `test_mlops_deep.py`,
`tests/mlops/test_phase4_mlops.py`,
`tests/feedback/test_phase4_feedback.py`, and the
tracker/registry/monitoring/feature classes of
`test_model_mlops.py` (see journal; `--noconftest` under load,
CI terminal is the final word). The remaining
`test_model_mlops.py` failures are pre-existing environment gaps
(pybreaker/evaluation sidecar unavailable locally), not this
batch's surfaces.

Residual: stored bad rows are skipped/judged on read, not
rewritten (deletion needs Hughes approval); deterministic
mlops metrics remain the existing design contract, not true
measurement; CI terminal / full conftest / resident old tree /
real accounts (Hughes connects after installing) unverified.
