# Dashboard check C 2026-12-27

Scope: dashboard residual shadow/invisible/consistency
shapes. The first batch (gateway/dashboard presentation,
dual_engine/dashboard_analytics verdict refill,
`dashboard_value` sole authority) and batch b
(exact/secret/unbounded) were not redone. Probes ran in
temp dirs only and proved every defect below before the
fix. Judgement stays in `src/common/dashboard_value.py`
(shadow fold delegates to `principal_names.shadow_fold_text`,
split-secret to the audit/session authority, shadow fields
to `audit_value._shadow_fields`).

## Defects probe-proven and fixed

1. Shadow token identities: fullwidth spellings were second
   provider/principal/session/Space identities beside the
   canonical one; mixed-script homoglyph, invisible-filler,
   noncharacter and pure-punctuation spellings rode as
   tokens; reserved `role:`/`principal:`/`human:` (incl.
   fullwidth shadow) and `__unassigned__` posed as
   identities; separator-split secrets (`sk-|…`, `s.k.-…`)
   rode verbatim. Now tokens are NFKC-canonical, those
   spellings refuse, padded legitimate tokens within the
   raw bound pass, café/★/pure non-Latin names keep, and
   `global_legacy` stays only as the documented unbound
   envelope bucket.
2. Text/name shadows: fullwidth/NBSP/multi-space text was a
   second row, pure-punctuation/split-secret/noncharacter/
   filler/homoglyph text rode as model/name/error/message,
   fullwidth/homoglyph exception names echoed. Now text is
   NFKC + Zs-folded + whitespace-collapsed one identity with
   those shapes refused; class names canonicalize fullwidth
   and refuse homoglyphs.
3. Shadow vocabulary/fields hid truth: fullwidth provider
   mode read `unknown` (real provider hidden), shadow
   `simulated` key was lost, shadow scope mode read `self`
   hiding a root subtree view, shadow activity/fact/verdict/
   envelope/error field spellings were ignored, exact+shadow
   conflicts were silently one-sided. Now shadow spellings
   read true values and conflicts fail closed / refuse.
4. Activity noise and prefix masking: shadow-spelled
   `state_change` rode as a business row; 20,000 noise rows
   masked a real row behind them; 10,000 garbage session
   rows masked a real session; shadow session/owner
   duplicates double-listed one identity. Now shadow noise
   filters, scans are bounded past garbage/noise prefixes
   with output caps unchanged, canonical ids dedupe
   first-owner-wins.
5. Params/verdict consistency: shadow duplicate param keys
   (`ａ` + `a`) both crossed, `-0.0`/`1e308` rode, split
   secrets and noncharacters crossed in param strings,
   pure-punctuation param keys rode; breakdown verdicts
   carried shadow duplicate rows for one identity; fullwidth
   digit counts read garbage. Now param keys/strings are
   canonical judged text (empty string keeps), floats are
   bounded with `-0.0` normalized, duplicate breakdown rows
   refuse, fullwidth counts read the true count. The
   breakdown adapter now sends the judged key, never the
   raw shadow spelling.

## Verification

Guard `tests/test_dashboard_check_c_20261227.py` red 8 ->
green 9. Narrow regression guard + dashboard first batch +
batch b + dashboard api: 29 passed (`--noconftest`
high-load label; terminal state is CI's).
`test_dashboard_analytics.py` / `test_dashboard_roster.py`
collection fails in this sparse tree on missing conftest
registry / `error_types` path, labelled unverified here.
Ruff F,E9 clean. Tests zero deletions.

Residual: stock bad rows are cleaned on read, never
rewritten or deleted here (Hughes approved deletion; needs
backup + list + CI-green round). Deployment note:
reserved/pure-punctuation/homoglyph principal, session and
Space spellings now refuse (envelope falls back to the
`global_legacy` bucket); fullwidth spellings canonicalize
to the one identity. Unverified: CI terminal state, full
conftest suite, resident old tree, Windows real machine,
real account.
