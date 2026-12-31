# APPROVAL-CHECK-I 2026-12-28

Scope: approval-check-h red guard takeover (shadow identity /
split secret / noncharacter / reserved / consistency) in the sole
authority `src/common/approval_value.py`. Prior batches a-g not
redone. Probe temp-only first: h guard 4 failed / 1 passed on
current integration (split-secret already judged by later
batches). Stock bad rows read-cleaned/skipped, never rewritten
or deleted (Hughes approved deletion needs backup + list +
CI-green round).

## True defects fixed
1. Shadow identities: NFD and fullwidth spellings were second
   identities beside the canonical one on identity/space/
   approval-id/token/risk/status/binding faces. Now NFKC + Zs
   folding canonicalises to one identity; targets/subject use
   NFC + Zs folding (fullwidth target path stays distinct).
2. Reserved placeholders (`principal:`/`role:`/`global_legacy`/
   `__unassigned__`/`null`/`none`/`undefined`/`n/a`, any shadow
   spelling, judgement delegated to principal_names shadow fold),
   noncharacters, and pure-mark/punctuation/joiner tokens rode
   identity/subject/space/binding/rule/decision faces. Now
   refused; café/Chinese/emoji substance preserved.
3. Decision extra_inputs reserved keys matched exact spelling
   only (`Title`/fullwidth title overrode what the human saw);
   duplicate canonical keys rode. Now canonical-key judgement
   refuses reserved and duplicate shadow keys whole.
4. Binding consumed_at after expires_at read as a live binding;
   now tampered stock (None). Rule over-cap rule_id/fingerprint
   truncated into a shorter rule that could match another;
   now refused. Rule amount_cap -0.0 normalised to +0.0;
   rule targets NFC/Zs deduped.

## Verification
- Guard `tests/test_approval_check_i_20261228.py`: red 5 ->
  green 6 passed.
- Narrow regression f+g+i+b2: 20 passed, 1 failed
  (b2 stored-rows, sparse-tree sidecar entry missing, env;
  `--noconftest` high load labelled, terminal state is CI).
  Wider approval a-i + binding sweep + reversibility:
  38 passed, 13 failed, 8 errors; spot-checked failures
  reproduce on unmodified baseline (stash) -- pre-existing,
  not this batch.
- ruff F,E9 clean. Premerge script not in sparse tree.
  Tests zero deletions.

## Residual / unverified
Stock bad rows not rewritten/deleted. Deployment: fullwidth/
NFD identities canonicalise to one; reserved/noncharacter/
pure-punctuation identities refused. Unverified: CI terminal,
full conftest, resident old tree, Windows, real account
approval.
