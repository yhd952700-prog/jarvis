# Analytics check c (2026-12-27)

Residual shadow/invisible/consistency shapes on the duckdb
usage-analytics faces. First batch (analytics_query input/
status), b (exact/secret/unbounded/verdict reconcile), usage
presentation, hubspot CRM and dashboard TS faces were already
judged and were not redone. Probes ran in a temp directory
only and all hit before the fix.

## True defects fixed

1. Shadow identity split: fullwidth/NBSP/multi-space model,
   actor and Space spellings were second identities; fullwidth
   `global` was a fake Space beside the legacy bucket. Labels
   are now NFKC + Zs folding + whitespace collapse, one
   identity (`analytics_value.analytics_label_or_none`, the
   analytics label authority; the usage analytics view
   delegates to it). Pure non-Latin, café and ★ keep.
2. Homoglyph/filler/noncharacter/pure-punctuation/reserved
   (`role:`/`principal:`/`human:`/`global_legacy`/
   `__unassigned__`, shadow spellings included) and
   separator-split-secret (`sk-|…`, `s.k.-…`, `sk_-…`) labels
   rode. They now clean empty/refuse. Shadow folding delegates
   to `principal_names.shadow_fold_text`; unsafe/split-secret
   judgement delegates to `audit_value`.
3. Shadow field keys hid or duplicated row/view/daily fields;
   evil str keys ran eq hooks. Known fields now read by exact
   or shadow spelling via `audit_value._shadow_fields`;
   exact+shadow conflict makes the row garbage (skipped) or
   refuses the view.
4. Fullwidth-digit, future and garbage-time `created_at`
   grouped as shadow/fake-fresh buckets. Dates are ASCII,
   real, not future (one day timezone slack); a time part
   must parse. Result/view daily dates judge the same.
5. `-0.0` cost/p95/money rode non-canonical; now `0.0`.
   Version text is a canonical label (fullwidth `１.０` reads
   `1.0`; pure-punctuation/filler/split-secret read empty);
   fullwidth exception names canonicalise, homoglyph refuse.
   Summary text also refuses noncharacter/filler/CGJ/
   variation-selector and split-secret spellings.

## Verification

Guard `tests/test_analytics_check_c_20261227.py` red 7 ->
green 7. Narrow regression analytics a/b/c + usage a/b/c
53 passed (`--noconftest`, high load labelled; terminal
state is CI). Ruff F,E9 clean. Premerge script not in the
sparse tree, not run honestly. Tests zero deleted.

Stock bad rows are cleaned on read, never rewritten or
deleted (Hughes approved deletion; needs backup + list +
CI-green round, not done here). Unverified: CI terminal,
full conftest, resident old tree, Windows real machine,
real duckdb extra/account.
