# Envelope check b 2026-12-28

Signal/channel envelope residual shapes; envelope first batch
(page/protocol) and protocol a-e judged faces not redone.
Probe temp-only first, all confirmed.

Defects fixed (sole authorities event_value / backoff_value /
router_value; secret shapes delegate payload_value, shadow
folding catalog_value; local signal judgement and channel
secret-marker copies deleted):
1. Signal envelope evil dict/str hooks crashed or forged
   priority; unknown top-level fields were a silent second
   payload. Now exact dict/keys, unknown fields refuse, shadow
   priority spelling reads the true word.
2. Payload plain/split secret, secret keys, bidi text, shadow
   duplicate keys and shadow attribution keys (spaceId etc.)
   rode beside the host identity onto the bus; payload aliased
   the caller. Now judged copy or refuse, -0.0 canonical.
3. Reconnect backoff giant ints crashed OverflowError and evil
   int hooks ran (backoff_value _finite_number same disease).
   Now exact bounded numbers, ceiling inside the backoff band.
4. Channel metadata secret markers were a weak local copy:
   shadow token / auth / bearer / csrf / jwt keys, secret
   values, evil mapping hooks and unbounded maps rode. Now
   router authority judged_channel_metadata refuses.
5. Delivery status evil str eq could forge confirmed; shadow
   spelling read unknown. Now exact text, shadow canonical,
   tampered ledger reads unknown / refuses.

Guard tests/test_envelope_check_b_20261228.py red 6 -> green 6;
narrow regression envelope a/b + rakazo signal + backoff +
router-b + event e/f + channels openclaw wire 50 passed
(--noconftest, high load, CI final); ruff F,E9 clean;
premerge script not in sparse tree, not run, stated honestly;
tests zero deleted. Stock bad rows not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Deploy note: unknown signal fields, secret/shadow payload and
channel metadata now refuse; shadow priority/delivery spellings
read canonical. Unverified: CI final, full conftest, resident
old tree, Windows real machine, real channel/sidecar accounts.
