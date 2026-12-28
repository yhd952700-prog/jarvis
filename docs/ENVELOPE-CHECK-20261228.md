# Envelope check 2026-12-28

Page/protocol envelope residual shadow/evil shapes; page/
pagination/cursor judged faces not redone. Probe temp-only first.

Defects fixed (sole authorities page_value / protocol_value):
1. page_envelope evil dict/list/str hooks ran; shadow
   data/has_more/url read absent (second identity), exact+shadow
   conflict could fake rows/next page. Now exact types, shadow
   fields one identity via audit _shadow_fields, conflict empty.
2. Page url bidi/invisible/credential/private-IP rode; rows
   unbounded (100k). Now url clean (relative /v1/... kept,
   absolute via callback webhook judge), rows capped 1000.
3. stripe_page_params shadow cursor key refused while other
   faces accept; evil kwargs dict hooks ran. Now exact dict,
   shadow one identity, conflict refuses.
4. protocol clean_json_value evil subclass hooks ran, giant
   int crashed int-string limit, -0.0 second zero, bidi method/
   error message rode. Now exact types, int bit cap, -0.0
   normalised, Cc/Cf/Cs method and Cf/Cs error message refused.

Guard tests/test_envelope_check_20261228.py red 5 -> green 5;
narrow regression 28 passed (--noconftest, high load, CI final);
ruff F,E9 clean; tests zero deleted. Stock bad rows not
rewritten/deleted. Unverified: CI final, full conftest,
resident old tree, Windows real machine, real Stripe/ACP peer.
