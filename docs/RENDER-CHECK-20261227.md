# Render check 2026-12-27

Residual render surfaces judged fail-closed via sole authority
`src/common/render_value.py` (text delegates to
`show_value.display_text`). Show/open/close/quit/tray/sanitize/
text-table/status-render/eval-report/data-ops-report/intel-report/
bounded-memory/compat/patch covered surfaces not redone; probe
first.

True defects fixed:
1. Workflow template render crashed on container/int template;
   container values echoed via `str()` repr, secret fields
   included, unbounded; NaN rendered as text. Only bounded
   real template/scalars render, containers/bool/NaN/inf empty.
2. Skill-prompt render crashed on garbage budget (str/NaN) and
   non-mapping records/bindings/metadata rows; huge budget blew
   past the 8000 skill text cap (50166 chars). Budget judged
   and capped, garbage rows skipped, never crash.
3. `enabled="false"` / `default_available="false"` read enabled
   and injected; container skill name rode into the injection
   block via repr, secret included; bare-string disabled_skills
   split per character. Only real True enables, judged names,
   bare text is no disabled list.
4. Run-result render crashed on non-mapping rows and rode
   container summary/status/entrypoint/run_id into the block.
   Judged rows/text only.
5. Desktop startup/status render crashed on garbage payload;
   container stage/elapsed/status rode into labels;
   `reachable="false"` / `running="false"` read true (fake
   running with healthy payload). Judged mapping/text, only
   real True runs.

Guards `tests/test_render_check_guards.py` red 5 -> green 5;
regression skill-prompt + workflow-engine + guards 26 passed,
2 workflow reds are pre-existing AUDIT_DB_PATH environment
under `--noconftest` (green with it set; terminal state by
CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine desktop render. Stock bad rows not
rewritten (deletion needs Hughes approval).
