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
