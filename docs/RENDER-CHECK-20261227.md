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

## 续批 b (render-check-b)

范围: PDF 页图渲染双引擎适配 `pdf_render_judgement`
envelope/build/unwrap/client/sidecar/judge + `pdf_render`
verdict 回填; 首批 workflow/skill-prompt/desktop、
report_render、status-render 已判定不重做, 探针只临时目录.
判定扩唯一权威 `src/common/render_value.py`
(`judged_pdf_space/method/params`、`pdf_error_parts` 委托
`failure_value`, `pdf_verdict_or_none` 只认 TS 核真发形状).

真缺陷与修复:
1. 容器 space `str()` repr (secret) 进 IPC 信封、十万字
   space 照收. 现有界单 token, 垃圾信封读 `global_legacy`,
   垃圾 build Space 仍 `MissingSpaceError`.
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求. 现全判定 fail-closed
   中性报错, secret 键丢弃.
3. 非映射 response/error 崩 unwrap, 容器 error name/message
   repr 回吐. 现中性判定, 真 TS 拒绝仍 typed 带 reason,
   params 清洗.
4. transport/sidecar 异常原文 (secret) 回吐、垃圾信封触达
   sidecar、非映射 outcome 崩. 现只留类型名, 垃圾零触达
   sidecar, malformed fail-closed.
5. 篡改 verdict 原样回填: 非映射/无 action/容器 action 崩
   或跌穿 (document None), status 容器 engine、
   `enabled="false"`、垃圾 max 原样回吐. 现只认 TS 核每
   method 真发形状 (action/键集/source/常量, page_count 与
   探针事实一致, indices 精确), 垃圾中性 contract 拒绝.

守卫 `tests/test_render_check_b_guards.py` 先红 5 后绿 5;
回归见 journal (`--noconftest` 高载标注, 终态以 CI 为准);
ruff F,E9 净. 存量坏行不回写不删 (Hughes 已批删, 须备份+
清单+CI 绿轮). 未验: CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 pypdfium2 渲染.
