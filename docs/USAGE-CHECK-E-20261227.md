# Usage check e (2026-12-27): shadow/invisible/consistency residual

Scope: usage residual after a/b/c (ledger/BillingEngine/
usage_report refill/spend/metering, /v1/usage summary
presentation, analytics/spend-gate/llm-eval side views) and
analytics-c label delegation.  d stopped twice on execution
risk with no code.  Probe first, temp dir only, all hit.
Judgement stays in the sole authority
`src/common/usage_value.py`; analytics label now delegates
to it (duplicate judgement deleted).

## True defects fixed

1. Shadow identity split: fullwidth/NBSP/multi-space
   spellings were second model/actor/Space identities,
   fullwidth `global` a fake Space, mixed homoglyph,
   filler/noncharacter, pure-punctuation, reserved
   (`role:`/`principal:`/`human:`/`global_legacy`/
   `__unassigned__`) and separator-split-secret labels rode
   the ledger; evil str subclass strip forged a label;
   newline folded into a single-line label.  Now
   `usage_label_or_none` is the one canonical identity
   (NFKC + Zs folding + whitespace collapse, exact str,
   raw scan bounded 8192, padded legitimate labels pass,
   café/★/`__planning__`/reasoning labels keep), space
   `global` squashed-shadow reads legacy empty, id sets
   canonicalise/dedupe/drop garbage with bounded scan,
   stored text reads canonical or empty.
2. Price/aggregate shadow duplicates: canonical-duplicate
   model keys double-counted, shadow price/aggregate field
   keys were absent beside the true field, -0.0 rode.
   Now duplicates refuse, shadow fields read true with
   conflicts refusing (price entry unknown keys still
   refuse whole), -0.0 normalises.
3. Summary/page/gate/eval/report shadow fields and words:
   shadow `cost_complete`/`events`/`has_more`/state/status/
   trend/engine hid or duplicated the true field/value,
   gate limit shadow keys overwrote, duplicate canonical
   employee/metric rows rode, eval min>avg>max and -0.0
   rode.  Now shadow fields/words read true, conflicts
   refuse, canonical duplicates refuse, eval numbers are
   exact, -0.0-normalised and min<=avg<=max.
4. Numeric facts: evil int subclass `__str__` hook ran in
   the probe fact; facts are exact-type only now.

## Verification

Guard `tests/test_usage_check_e_20261227.py` red 6, green 6.
Narrow regression usage a/b/c/e + analytics a/b/c + billing
a/b/c + spend a/b: 88 passed; cost a-e + spend-gate: 41
passed (`--noconftest`, high load labelled, CI is final).
Ruff F,E9 clean.  Premerge script not in sparse tree, not
run, stated honestly.  Tests zero deleted.

Residual: stored bad rows cleaned/refused on read, never
rewritten or deleted here (Hughes approved deletion; needs
backup + list + CI-green round).  Deployment note:
fullwidth spellings canonicalise to one identity;
reserved/pure-punctuation/homoglyph model/actor/Space
spellings refuse.  Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real account.
