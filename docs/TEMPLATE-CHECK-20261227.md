# Template check 2026-12-27

Residual template surfaces judged fail-closed via sole authority
`src/common/template_value.py` (scalar judgement delegates to
`render_value.render_scalar`). Org/routine/solution templates
(TS judgement), Brevo templates (mail_value), WhatsApp template
messages (channel_value) and workflow/skill-prompt render
(render-check) already judged, not redone; probe first.

True defects fixed:
1. External draft template validated only at configure time via
   `str()` coercion: container/int/bool templates stored raw,
   huge format-spec width (`{name:>999999999}`) passed and
   padded the outbound draft unbounded. Only bounded real text
   with plain `{greeting}/{lines}/{name}` fields and bounded
   specs is stored; garbage rejected without echo.
2. Tampered profile draft template crashed rendering
   (container/int), leaked attribute access
   (`{name.__class__}`), raised KeyError on unknown fields, or
   padded unbounded. Rendering re-judges and falls back to the
   default draft.
3. Error message template crashed on container template and
   bad format spec, echoed container kwargs via repr (secret
   fields included), allowed attribute access, padded
   unbounded, rendered NaN. Garbage fails closed to the
   default text; judged template with missing params still
   returns as-is.
4. Goal decomposition prompt template took tampered shapes
   straight into `str.format`. Judged template/scalars with a
   bounded goal-text fallback.

Guards `tests/test_template_check_guards.py` red 10 -> green 15;
regression external-requests hardening + error-codes
comprehensive + guards 104 passed `--noconftest` (high-load
label, terminal state by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine. Stock bad rows not rewritten (deletion
needs Hughes approval).

## 续批 b（2026-12-27 routine templates）
- 范围：briefing 例行模板库 + kernel routine_templates 工具适配面；org/office/confluence/permission 模板已判定不重做。
- 真缺陷：`enabled="false"` 经 `bool()` 读 True 启用并创建例程；容器 template_id repr（含 secret）进错误；容器 owner `str()` 化送 store；非 dict 例程行崩 `list_template_states`；容器 routine_id 原样回吐；kernel 工具 `str()` 强转 action/template_id、回吐未知动作与异常原文。
- 修复：扩唯一权威 `src/common/template_value.py`（`template_key_or_empty`/`template_owner_or_empty`/`template_flag`/`template_routine_id_or_none`，委托 `principal_or_none`+`judged_flag`），briefing+kernel 委托 fail-closed，matched 索引有界。
- 验证：守卫先红 7 后绿 24 passed；回归 briefing 8 passed、2 红既有缺 croniter（stash 前后同红，`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
- 残留：存量坏行只跳过不回写（Hughes 已批删坏行，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 sidecar 判定。
