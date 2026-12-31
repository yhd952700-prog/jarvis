# Monitor check D (2026-12-28)

Residual shadow/invisible/evil/garbage-default shapes in the
`src/common/monitor_value.py` sole authority (monitor a-c and
patrol a-b judged surfaces not redone). Probe first in a temp
directory; guard `tests/test_monitor_check_d_20261228.py`
red 5 -> green 5.

Fixed:
- Evil str/list/dict/int subclass hooks crashed samples, goals,
  patrol state and enum judgement. Exact types only now.
- Fullwidth health name / verdict / enum spellings were a second
  identity or read garbage; NFKC one spelling. Patrol identity
  delegates to `usage_value.usage_label_or_none`: homoglyph,
  pure-punctuation, reserved and secret ids refused, café kept.
- Garbage defaults rode through threshold/timeout/history/
  limit/finite/text (inf, NaN, negative, container). Defaults
  are judged themselves, else factory fallback; limit capped.
- Patrol-state shadow-duplicate bot rows overwrote the real row;
  first judged row wins.
- Secret text rode in clean text, health message, patrol
  snapshot and tried reports; refused via audit/redaction.
- -0.0 normalized across finite/ratio/nonneg/samples/epoch.

Stock bad rows are read-cleaned only, not rewritten or deleted
(Hughes-approved deletion needs backup + list + CI-green round).
Unverified: CI terminal state, full conftest suite, resident
old tree, Windows real machine, real accounts.
