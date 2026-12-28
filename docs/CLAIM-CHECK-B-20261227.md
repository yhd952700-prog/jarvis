# CLAIM-CHECK-B 20261227

Residual shadow/invisible/consistency shapes on the claim/evidence
surface. Judgement stays in sole authority
`src/common/evidence_value.py`; shadow folding delegates to
`principal_names.shadow_fold_text`, split-secret/shadow-field
judgement delegates to `audit_value`. Prior claim-check /
evidence-check a-c surfaces not redone. Probe temp only, fake
secrets.

Fixed (probe-proven):
1. Shadow vocab (fullwidth kind/trust_tier/stance/status) read
   garbage/default; now shadow-fold reads the true value.
2. Shadow field keys (`ｃｌａｉｍｓ`) were ignored, losing real
   claims; exact+shadow conflicts fail closed. Evil str-subclass
   keys in verdict/facts ran eq hooks; exact-str keys only.
3. Exact/space/separator/dot-split secrets, noncharacters,
   invisible fillers, pure-punctuation/combining-only text rode
   titles/excerpts; now refused (café/★/Chinese kept).
4. `-0.0` non-canonical, `1e308` rode, fullwidth digits did not
   match excerpts; now `-0.0`→`0.0`, float bound 1e15, NFKC norm.
5. Future/ancient run stamps and future published_at presented
   as fact; reserved `global_legacy`/`role:` identities stored.
   Now refused; checked earlier than created drops.
6. Garbage claim/source prefixes masked real rows past caps and
   duplicate claim ids double-counted; bounded 10000 scan past
   cheap garbage, first judged id wins, output caps unchanged.

Guard `tests/test_claim_check_b_20261227.py` red 6 -> green 6.
Narrow regression claim/evidence prior batches + guard 33 passed
(`--noconftest`, high load, CI terminal decides). Ruff F,E9 clean.
Stock bad rows read-cleaned/skipped, not rewritten/deleted
(Hughes approved deletion: backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/network.
