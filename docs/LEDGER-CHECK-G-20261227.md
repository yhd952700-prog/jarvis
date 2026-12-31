# Ledger check G (2026-12-27)
Residual shadow/invisible/consistency shapes; a-e judged, f stopped no code.
Authority remains src/common/ledger_value.py; identity delegates
usage_value.usage_label_or_none, split-secret delegates audit_value,
filler delegates path_value, path segments delegate alias judgement.
- Fullwidth/NBSP/multi-space were second account/space/id/model identities;
  now NFKC+Zs folding+whitespace collapse one identity. Homoglyph, filler,
  noncharacter, pure-punctuation, reserved (role:/global_legacy/
  __unassigned__) and separator-split-secret spellings refuse.
  café/Chinese/★ keep.
- Shadow account-type/date/pricing-status/money spellings read true value;
  -0.0 normalizes in money/detail/drill fields.
- Detail shadow sensitive keys and normalized duplicate keys refuse;
  keys canonicalize; filler/split-secret values refuse.
- Export/drill text canonicalize; ledger path Windows alias segments
  (fullwidth CON/ADS/trailing) refuse.
Guard tests/test_ledger_check_g_20261227.py red 4 -> green 4.
Narrow regression ledger a-e+g+economy-b: 92 passed, 2 red in
test_ledger_check_b upgrade detail-list cases, baseline same red
(_detail_json drops unjudgeable detail to {} since ci31; test expects
raise) --noconftest labelled, CI terminal unverified.
Stored bad rows not rewritten/deleted. Unverified: CI, full conftest,
resident old tree, Windows, true account ledger.
