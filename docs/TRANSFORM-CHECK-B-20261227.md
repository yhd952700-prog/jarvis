# Transform check b (2026-12-27)

Residual shadow/invisible/consistency shapes; first batch judged
surface not redone. Sole authority `src/common/transform_value.py`,
shadow fold delegated to `principal_names.shadow_fold_text`.

Fixes: mixed-script homoglyph and pure-punctuation field names
reject (café/★ keep, fullwidth canonicalizes); fullwidth enum/
bool/number spellings read the true value; -0.0 normalizes;
giant int number/scalar-text no longer crash; shadow-duplicate
mapping/aggregation keys reject instead of silently overwriting;
evil int/str/dict subclass hooks never run (exact types only).

Guard `tests/test_transform_check_b_20261227.py` red 5 -> green 5.
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine.
