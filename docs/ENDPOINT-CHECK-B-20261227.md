# Endpoint-check b 2026-12-27

Residual shadow/invisible/consistency shapes on the push
endpoint face; endpoint first batch (canonical identity,
bidi/secret refusal, judged keys), push/notify/vapid judged
faces not redone. Probe first (temp dir only), all confirmed.
Judgement stays in the one authority `src/common/notify_value.py`
(shadow fold delegates to `principal_names.shadow_fold_text`,
principal identity to `principal_or_none`).

## True defects fixed

1. **Canonical duplicates**: empty path vs `/` and empty
   query segments (`?y=1&`, `?&y=1`, `?y=1&&z=2`) registered
   as second subscriptions. Canonical form now collapses both.
2. **Invisible endpoint bytes**: noncharacters (U+FDD0/U+FFFE),
   braille blank / Hangul filler / object replacement, Zl/Zp
   and variation selectors rode outward; a trailing Zl was
   strip()-swallowed into the root identity. Refused on the
   raw value; legitimate non-Latin path text keeps.
3. **Split/encoded secret**: `sk-|<token>`, `s.k.-<token>` and
   percent-encoded `%73%6b-<token>` passed judgement and
   canonicalised into a plain secret endpoint. Secret shape
   is now judged per segment on reassembled/decoded spellings
   and re-judged on the canonical form itself.
4. **WNS token false refusal**: a `?token=` capability that
   was not the last query parameter was masked in place and
   still read secret-shaped, refusing a legitimate endpoint.
   The token parameter is dropped for the secret check only;
   a secret in any other parameter still refuses.
5. **Push account shadow identities**: fullwidth, `human:`-
   prefixed and NBSP/multi-space spellings were second
   accounts beside the principal; mixed-script homoglyph,
   pure-punctuation and reserved (`role:`/`global_legacy`)
   accounts registered. One canonical principal identity now;
   pure non-Latin names keep.
6. **Evil/shadow keys**: judged rows ran evil str-key eq
   hooks and accepted shadow field keys beside the exact
   field; subscription keys likewise. Exact-key view refuses
   the row; fullwidth-account rows dedupe to one.

## Verification

Guard `tests/test_endpoint_check_b_20261227.py` red 5 -> green 5.
Narrow regression endpoint/push/notify/vapid/ui2-push
45 passed / 3 red pre-existing sparse-tree environment
(missing frontend file, py_vapid/pywebpush absent; stash
baseline same red) `--noconftest` labelled, CI is final.
ruff F,E9 clean; tests zero deleted.

Stock bad rows are read-cleaned only, not rewritten or
deleted (Hughes-approved deletion needs backup + list +
CI-green round; no data deleted here). Unverified: CI final
state, full conftest suite, resident old tree, Windows real
machine, real subscription/push delivery.
