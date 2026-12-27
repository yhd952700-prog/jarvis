# MONITOR-CHECK 20261226

Scope: monitor residual surfaces not covered by observability /
metrics / tracing / latency / sla checks: `src/ai/opinion_monitor.py`
+ `src/mlops/monitoring.py`. Probe first, defects reproduced
before fixing. New sole shape authority
`src/common/monitor_value.py` (text/finite/count delegate
`latency_value`, details/metadata delegate
`tracing_value.attributes`). TS opinion judgement untouched.

## True defects fixed

1. **Container space identity**: `add_rule(space_id={"token":...})`
   stored the dict repr as the Space id and listed it back.
   Only real text reaches the TS space gate now; container
   store path is a human OpinionError.
2. **Stored bad rules crashed/ride**: non-dict rule rows crashed
   list/delete with AttributeError, container name / bare-string
   keywords rode. Judged rows only on read; bad rows skipped,
   preserved untouched in the file (deletion needs Hughes).
3. **Surge/analyze garbage**: container/string/bool counts and
   NaN factor rode or crashed in the TS fact layer; container
   link/fetched_at rode into hits; surrogate sentiment text
   passed; keyword length unbounded (100k stored). All judged
   fail-closed/bounded (keyword <=200).
4. **Drift statistics garbage**: KS/Wasserstein crashed on
   string/None samples and char-split bare strings, PSI returned
   NaN on NaN/negative counts, chi-square returned NaN.
   Finite-sample judging; count inputs all-or-neutral.
5. **Baseline poisoning**: `set_baseline` stored container
   feature names, string/NaN values, char-split bare-string
   outputs, string/inf metrics; prediction drift then crashed.
   Baseline judged like record_prediction.
6. **Result/alert shapes ride**: DriftResult/MonitoringAlert
   accepted string severity "false", container feature/title
   (token fields), NaN metric, sensitive details/metadata,
   acknowledged="false". `__post_init__` judging, enum-or-value
   only, sensitive maps redacted, acknowledged only real True.
7. **Tampered monitor state crashed reads**: performance drift
   unhashable metric name, anomaly NaN value / string threshold,
   get_alerts garbage filters, ack container acknowledged_by,
   get_stats on tampered alerts/inputs. All judged fail-closed.

## Verification

Guard `tests/test_monitor_check_20261226.py` red 8 -> green 8.
Regression opinion/latency/sla 16 passed, mlops monitor subset
10 passed (`--noconftest` under load; sentiment-sweep 8 reds are
pre-existing `--noconftest` missing `solutions` path, not this
surface). CI terminal is the final word.

Residual: stored bad rows skipped not rewritten (deletion needs
Hughes approval); CI terminal / full conftest / resident old
tree / real accounts (Hughes connects after installing)
unverified.
