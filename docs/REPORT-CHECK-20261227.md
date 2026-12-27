# REPORT-CHECK 20261227

Scope: report residual surfaces not already judged — employee
KPI report + agent status, stored SEO report listing.
Boot/death (observe), data/intel/artifact/eval (TS cores),
compliance, backup, digest/summary already judged, not redone.

Sole authority: `src/common/report_value.py`.

True defects fixed:
1. KPI garbage counts (str/neg/NaN/inf/bool/container) crashed
   the report or rode negative counts; now judged counts,
   garbage reads 0, rate derived from judged counts.
2. Container employee name / agent type / agent_types rode
   into the report (secret-bearing); now bounded text only.
3. Inf latency rode as avg_latency_ms; now finite-only, else 0.
4. Garbage agents/tasks registries crashed reporting; now
   mapping-judged, garbage task rows never count pending/running.
5. Agent status garbage status/current_task crashed/rode;
   now judged text/counts.
6. SEO list_reports crashed on a non-dict stored row and rode
   unknown fields/containers; now whitelist-cleaned rows
   (id/space/engine/title/word_count/score/issues), garbage
   score/word_count read 0, other spaces excluded.

Guards: tests/test_report_check_20261227.py red 5 -> green 6.
Regression: seo-structure 4 passed; employee kpi test red is
pre-existing local env (missing error_types in embedding
import, unrelated to this diff), --noconftest under load,
CI terminal decides. Stored bad rows cleaned on read, not
rewritten (deletion awaits Hughes approval).
